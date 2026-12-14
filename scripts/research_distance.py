"""N2 research sensitivity, uncalibrated. No valuation operands cross publication."""
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,localcontext
from statistics import median
from time import monotonic
import json,math,os,re
from pathlib import Path
from scripts import annual_input_map as m
from scripts import rotating_preliminary_v3 as r

MODEL="research-assumption-v1-uncalibrated"
REASONS={"ok":"uygulanabilir","sector_excluded":"finans/sigorta SIC 60–67",
         "sic_unknown":"SEC SIC doğrulanamadı","annual_insufficient":"son 3 ardışık yıllık FCF verisi doğrulanamadı",
         "nonpositive_fcf":"normalize FCF pozitif değil","shares_unverified":"SEC pay adedi/sınıfı veya bölünme bazı doğrulanamadı",
         "market_unavailable":"Alpaca kapanışı doğrulanamadı","sec_unavailable":"SEC kaynağı erişilemedi",
         "calculation_invalid":"hesap doğrulanamadı","source_budget":"kaynak bütçesi veya erişim sınırı"}
FIELDS={"symbol","model","session","annual_count","reason","percentages"}
PCTS={"low_pct","base_pct","high_pct","fcf_yield_pct"}
WARNING="hedef veya beklenen getiri DEĞİLDİR"
MODEL_NOTE="Araştırma varsayımı v1, kalibre edilmemiş: büyüme dikkate alınmıyor; döngüsel şirketlerde medyan FCF yanıltıcı olabilir. Sıralama ve AL karar girdisi değildir."

def excluded_sic(sic):
    return isinstance(sic,str) and bool(re.fullmatch(r"[0-9]{4}",sic)) and 60<=int(sic[:2])<=67

def annual_fcf(payload,now):
    # Use up to five most recent consecutive annual periods. Stop at the
    # first missing or ambiguous pair; do not cherry-pick distant fiscal years.
    ocf=m.MAP["operating_cash_flow"][0]
    periods={(x[0],x[1]) for row in m.candidates(payload,ocf) if (x:=m.available_annual(row,now))}
    by_end={}
    for start,end in periods:by_end.setdefault(end,set()).add(start)
    values=[];ends=[];previous_start=None
    for end in sorted(by_end,reverse=True)[:5]:
        starts=by_end[end]
        if len(starts)!=1:break
        start=next(iter(starts))
        if previous_start is None and not 0<=(now.date()-end).days<=460:break
        if previous_start is not None and not 1<=(previous_start-end).days<=15:break
        a=m.mapped_annual(payload,"operating_cash_flow",start,end,now)
        b=m.mapped_annual(payload,"capital_expenditure",start,end,now)
        if not a or not b or b[1][4]<0:break
        values.append(a[1][4]-b[1][4]);ends.append(end.isoformat());previous_start=start
    return values,ends

def calculate(fcf,shares,observed):
    if not 3<=len(fcf)<=5:raise ValueError("annual census")
    with localcontext() as ctx:
        ctx.prec=60
        f=[Decimal(v) for v in fcf];shares=Decimal(shares);observed=Decimal(observed)
        if any(not v.is_finite() for v in [*f,shares,observed]) or shares<=0 or observed<=0:raise ValueError("operands")
        normalized=median(f)
        if normalized<=0:raise ValueError("nonpositive")
        # Ratios directly, no absolute fair value object ever leaves the function.
        return {k:float(((normalized/(shares*observed*y)-1)*100).quantize(Decimal(".01")))
                for k,y in (("low_pct",Decimal(".10")),("base_pct",Decimal(".08")),("high_pct",Decimal(".06")))}

def calculate_indicators(fcf,shares,observed):
    p=calculate(fcf,shares,observed)
    with localcontext() as ctx:
        ctx.prec=60
        y=median([Decimal(v) for v in fcf])/(Decimal(shares)*Decimal(observed))*100
        p["fcf_yield_pct"]=float(y.quantize(Decimal(".000001")))
    return p

def daily_cohort(data,now):
    # Current UTC scoring day only; a missed day does not relabel stale rows.
    today=now.astimezone(timezone.utc).date().isoformat()
    rows=[r for r in data.values() if r["score"] is not None and r["run_started_at"][:10]==today]
    return today,sorted(rows,key=lambda r:r["symbol"])

def comparison_cohort(data,now,ever_scored):
    day,rows=daily_cohort(data,now)
    if len(ever_scored)==666 and set(data)==set(ever_scored):
        return day,sorted((x for x in data.values() if x["score"] is not None),key=lambda x:x["symbol"]),"full"
    return day,rows,"daily"

class FullReportBudget(r.SecBudget):
    # Report-only budget, same 5/s limiter, one metadata/facts/filing per issuer.
    # No changes to the rotating score pipeline.
    def get(self,url,accept="application/json"):
        if self.stop:return None,self.stop
        if self.count>=1998 or monotonic()+7>=self.deadline:return None,"sec_budget"
        self.count+=1
        try:return self.transports[accept].get(url),None
        except r.ProviderFailure as error:
            code=getattr(error,"http_status",None)
            if code in (401,403,429):
                self.stop="sec_rate_limited" if code==429 else "sec_access_denied"
                return None,self.stop
            return None,"sec_unavailable"
        except (ValueError,OSError,TypeError):return None,"sec_invalid"

def percentiles(rows,members):
    valid=[r for r in rows if r["symbol"] in members and r["reason"]=="ok"]
    for r in valid:validate_result(r)
    if len({r["symbol"] for r in valid})!=len(valid):raise ValueError("duplicate cohort")
    if not valid:return {}
    values=[r["percentages"]["fcf_yield_pct"] for r in valid]
    return {r["symbol"]:round(100*(sum(v<r["percentages"]["fcf_yield_pct"] for v in values)
                             +.5*sum(v==r["percentages"]["fcf_yield_pct"] for v in values))/len(values),2)
            for r in valid}

def result(symbol,session,n,reason,percentages=None):
    row={"symbol":symbol,"model":MODEL,"session":session.isoformat(),"annual_count":n,
         "reason":reason or "ok","percentages":percentages}
    validate_result(row);return row

def validate_result(row):
    if not isinstance(row,dict) or set(row)!=FIELDS or not isinstance(row["symbol"],str) or not r.SYMBOL.fullmatch(row["symbol"]) or row["model"]!=MODEL:
        raise ValueError("distance schema")
    if not isinstance(row["session"],str) or date.fromisoformat(row["session"]).isoformat()!=row["session"] or type(row["annual_count"]) is not int or not 0<=row["annual_count"]<=5 or row["reason"] not in REASONS:
        raise ValueError("distance types")
    p=row["percentages"]
    if row["reason"]!="ok":
        if p is not None:raise ValueError("unavailable distance")
        return
    if row["annual_count"]<3 or not isinstance(p,dict) or set(p)!=PCTS or any(type(v) not in (int,float) or not math.isfinite(v) or not -100<=v<=100000000 for v in p.values()):
        raise ValueError("percent schema")
    if not 0<=p["fcf_yield_pct"]<=100000000 or not p["low_pct"]<=p["base_pct"]<=p["high_pct"]:raise ValueError("sensitivity ordering")
    for key,rate in (("low_pct",.10),("base_pct",.08),("high_pct",.06)):
        if abs(p[key]-(p["fcf_yield_pct"]/rate-100))>.011:raise ValueError("inconsistent derived ratios")

def evaluate_candidates(candidates,now,full=False):
    session,_=r.completed_session(now-timedelta(minutes=16))
    if not candidates:return []
    deadline=monotonic()+(3900 if full else 2100)
    symbols=sorted({x["symbol"] for x in candidates})
    if len(symbols)!=len(candidates) or len(symbols)>666:raise ValueError("cohort census")
    credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
    market_deadline=min(deadline-60,monotonic()+(900 if full else 480))
    raw={};split={};references={};budget_symbols=set()
    for i in range(0,len(symbols),134):
        group=symbols[i:i+134];query=sorted(set(group)|{"SPY"})
        a,ae,_=r.rotation_market_pages(query,session,"raw",credentials,market_deadline)
        b,be,_=r.rotation_market_pages(query,session,"split",credentials,market_deadline)
        budget_symbols.update(s for errors in (ae,be) for s,v in errors.items() if v=="runtime_budget")
        if "SPY" in budget_symbols:budget_symbols.update(group)
        ref=a.get("SPY",{})
        if not ref or session.isoformat()!=max(ref) or set(ref)!=set(b.get("SPY",{})):ref={}
        for sym in group:
            references[sym]=ref
            if sym in a:raw[sym]=a[sym]
            if sym in b:split[sym]=b[sym]
    sec=(FullReportBudget if full else r.SecBudget)(os.getenv("SEC_USER_AGENT"),deadline)
    def bounded(err):return err in ("sec_budget","sec_rate_limited","sec_access_denied","sec_missing_agent")
    rows=[]
    for x in candidates:
        cik,symbol=x["issuer_id"],x["symbol"];n=0
        def fail(reason):
            return result(symbol,session,n,reason)
        try:
            metadata,err=sec.get(r.submissions_url(cik))
            if err or not metadata:rows.append(fail("source_budget" if bounded(err) else "sec_unavailable"));continue
            obj=r.strict_json(metadata.body)
            sic=str(obj.get("sic") or "")
            if str(obj.get("cik")).zfill(10)!=cik or not re.fullmatch(r"[0-9]{4}",sic):
                rows.append(fail("sic_unknown"));continue
            if excluded_sic(sic):rows.append(fail("sector_excluded"));continue
            response,err=sec.get(r.companyfacts_url(cik))
            if err or not response:rows.append(fail("source_budget" if bounded(err) else "sec_unavailable"));continue
            _,payload=r.SecCompanyFacts._parse(response,cik)
            values,_=annual_fcf(payload,datetime.now(timezone.utc));n=len(values)
            if n<3:rows.append(fail("annual_insufficient"));continue
            if median(values)<=0:rows.append(fail("nonpositive_fcf"));continue
            target=session.isoformat()
            ref=references.get(symbol,{})
            if not ref or target not in raw.get(symbol,{}) or target not in split.get(symbol,{}):
                rows.append(fail("source_budget" if symbol in budget_symbols else "market_unavailable"));continue
            class CachedMetadata:
                def get(self,url,accept="application/json"):
                    if url==r.submissions_url(cik) and accept=="application/json":return metadata,None
                    return sec.get(url,accept)
            val,err=r.valuation_operand(CachedMetadata(),response,cik,symbol,session,raw.get(symbol,{}),split.get(symbol,{}),ref)
            if not val:rows.append(fail("source_budget" if bounded(err) else "shares_unverified"));continue
            p=calculate_indicators(values,val["disclosed_shares"]["value"],val["price"]["value"])
            rows.append(result(symbol,session,n,None,p))
        except Exception:
            rows.append(fail("calculation_invalid"))
    if len(rows)!=len(candidates):raise ValueError("distance census")
    for row in rows:validate_result(row)
    return rows

def render(rows,ranks=None,*,cohort_day=None,cohort_count=0,applicable_count=0,scope="daily"):
    if scope not in ("daily","full","daily_incomplete","full_incomplete"):raise ValueError("cohort scope")
    label="tüm evrenin en güncel puanlı şirketleri" if scope.startswith("full") else "günün karşılaştırma grubu"
    ranks={} if ranks is None else ranks
    if type(cohort_count) is not int or type(applicable_count) is not int or not 0<=applicable_count<=cohort_count<=666:
        raise ValueError("cohort counts")
    if cohort_day is not None and date.fromisoformat(cohort_day).isoformat()!=cohort_day:raise ValueError("cohort day")
    if any(not isinstance(k,str) or not r.SYMBOL.fullmatch(k) or type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=100 for k,v in ranks.items()):
        raise ValueError("percentile schema")
    if len(ranks)!=applicable_count:raise ValueError("percentile census")
    seen=set()
    lines=["","## Normalize FCF getirisi ve Büyümesiz tutucu alt sınır farkı (%)",MODEL_NOTE,
           f"UTC puanlama günü: {cohort_day or 'yok'}; puanlı şirket: {cohort_count}; uygulanabilir karşılaştırma: {applicable_count}.",
           f"Yüzdelik dilim kapsamı: {label}; yalnız modeli uygulanabilir şirketler; eşitliklerde orta sıra. Günlük kapsamda eski puanlı adayın dilimi hesaplanmaz.",
           "Kaynak bütçesi veya erişim sınırı nedeniyle karşılaştırma tamamlanamadı; dilim yayımlanmadı." if scope.endswith("incomplete") else "Karşılaştırma kapsamı yukarıdaki payda ile sınırlıdır.",
           "Alt sınır farkı %10 gerekli getiri varsayımıdır; %8 ve %6 ikincil duyarlılık senaryolarıdır. Matematiksel garanti değildir.","",
           "| Şirket | Seans | Yıl | Normalize FCF getirisi (%) | Yüzdelik dilim | Büyümesiz tutucu alt sınır farkı (%) (%10) | %8 senaryo farkı | %6 senaryo farkı | Durum | Uyarı |",
           "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for row in rows:
        validate_result(row)
        sym=row["symbol"]
        if sym in seen:raise ValueError("duplicate distance")
        seen.add(sym);p=row["percentages"]
        cells=[f"%{p[k]:+.2f}" for k in ("low_pct","base_pct","high_pct")] if p is not None else ["—"]*3
        y=f"%{p['fcf_yield_pct']:.2f}" if p else "—"
        rank=f"%{ranks[sym]:.2f}" if sym in ranks and p else "—"
        status=REASONS[row["reason"]] if p is not None else "model uygulanamaz: "+REASONS[row["reason"]]
        lines.append("| "+" | ".join([sym,row["session"],str(row["annual_count"]),y,rank,*cells,status,WARNING])+" |")
    lines.append(f"Adaylarda uygulanabilir: {sum(x['reason']=='ok' for x in rows)}/{len(rows)}.")
    return "\n".join(lines)+"\n"

def evaluate_report(candidates,data,now,ever_scored=None):
    cohort_day,cohort,scope=comparison_cohort(data,now,ever_scored or set())
    ids={x["symbol"] for x in cohort}
    # Evaluate the complete scored daily group; add stale leaders for yield only.
    combined={x["symbol"]:x for x in cohort}
    combined.update({x["symbol"]:x for x in candidates})
    rows=evaluate_candidates(list(combined.values()),now,full=scope=="full")
    by_symbol={x["symbol"]:x for x in rows}
    ranks=percentiles(rows,ids)
    if any(x["symbol"] in ids and x["reason"]=="source_budget" for x in rows):
        ranks={};scope+="_incomplete"
    selected=[by_symbol[x["symbol"]] for x in candidates]
    return selected,ranks,cohort_day,len(cohort),len(ranks),scope

def main():
    from scripts.score_ledger import read_batches
    from scripts.daily_research_r import latest,build,SecReader
    from collections import Counter
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/n2-distance-report","refs/heads/radar/p1-fcf-percentile"):
        return 1
    try:
        now=datetime.now(timezone.utc)
        batches=read_batches(Path("_score_ledger"),r.frozen_members(now))
        if not batches:raise ValueError("empty ledger")
        reader=SecReader(os.getenv("SEC_USER_AGENT"),now)
        data=latest(batches)
        report=build(data,lambda row:reader.review(row["issuer_id"]),now)
        rows,ranks,cohort_day,n,applicable,scope=evaluate_report(report["candidates"],data,now,{x["issuer_id"] for b in batches for x in b["rows"] if x["score"] is not None})
        md=render(rows,ranks,cohort_day=cohort_day,cohort_count=n,applicable_count=applicable,scope=scope)
        path=Path(os.environ["RUNNER_TEMP"])/"n2-research-distance.md"
        with path.open("x",encoding="utf-8") as f:f.write(md)
        print(json.dumps({"candidates":len(rows),"applicable":sum(x["reason"]=="ok" for x in rows),
                          "cohort_day":cohort_day,"cohort_count":n,"cohort_applicable":applicable,"reasons":dict(Counter(x["reason"] for x in rows))},ensure_ascii=False))
        return 0
    except Exception:
        print("N2: source or publication validation blocked");return 1

if __name__=="__main__":raise SystemExit(main())
