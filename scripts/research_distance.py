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
         "calculation_invalid":"hesap doğrulanamadı"}
FIELDS={"symbol","model","session","annual_count","reason","percentages"}
PCTS={"low_pct","base_pct","high_pct"}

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
    if not p["low_pct"]<=p["base_pct"]<=p["high_pct"]:raise ValueError("sensitivity ordering")

def evaluate_candidates(candidates,now):
    session,_=r.completed_session(now-timedelta(minutes=16))
    if not candidates:return []
    deadline=monotonic()+900
    symbols=sorted({x["symbol"] for x in candidates}|{"SPY"})
    if len(symbols)>21:raise ValueError("top20 only")
    credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
    market_deadline=min(deadline-60,monotonic()+240)
    raw,_,_=r.rotation_market_pages(symbols,session,"raw",credentials,market_deadline)
    split,_,_=r.rotation_market_pages(symbols,session,"split",credentials,market_deadline)
    ref=raw.get("SPY",{})
    if not ref or session.isoformat()!=max(ref) or set(ref)!=set(split.get("SPY",{})):ref={}
    sec=r.SecBudget(os.getenv("SEC_USER_AGENT"),deadline)
    rows=[]
    for x in candidates:
        cik,symbol=x["issuer_id"],x["symbol"];n=0
        def fail(reason):
            return result(symbol,session,n,reason)
        try:
            metadata,err=sec.get(r.submissions_url(cik))
            if err or not metadata:rows.append(fail("sec_unavailable"));continue
            obj=r.strict_json(metadata.body)
            sic=str(obj.get("sic") or "")
            if str(obj.get("cik")).zfill(10)!=cik or not re.fullmatch(r"[0-9]{4}",sic):
                rows.append(fail("sic_unknown"));continue
            if excluded_sic(sic):rows.append(fail("sector_excluded"));continue
            response,err=sec.get(r.companyfacts_url(cik))
            if err or not response:rows.append(fail("sec_unavailable"));continue
            _,payload=r.SecCompanyFacts._parse(response,cik)
            values,_=annual_fcf(payload,datetime.now(timezone.utc));n=len(values)
            if n<3:rows.append(fail("annual_insufficient"));continue
            if median(values)<=0:rows.append(fail("nonpositive_fcf"));continue
            target=session.isoformat()
            if not ref or target not in raw.get(symbol,{}) or target not in split.get(symbol,{}):
                rows.append(fail("market_unavailable"));continue
            val,_=r.valuation_operand(sec,response,cik,symbol,session,raw.get(symbol,{}),split.get(symbol,{}),ref)
            if not val:rows.append(fail("shares_unverified"));continue
            p=calculate(values,val["disclosed_shares"]["value"],val["price"]["value"])
            rows.append(result(symbol,session,n,None,p))
        except Exception:
            rows.append(fail("calculation_invalid"))
    if len(rows)!=len(candidates):raise ValueError("distance census")
    for row in rows:validate_result(row)
    return rows

def render(rows):
    from collections import Counter
    seen=set()
    lines=["","## Hedefe uzaklık — araştırma varsayımı v1, kalibre edilmemiş",
           "Yalnız araştırma duyarlılığı. Son 3–5 ardışık yıllık FCF medyanı, SEC doğrulanmış pay adedi ve Alpaca kapanışı kullanılır.",
           "Uzaklık = (araştırma varsayımı / gözlenen kapanış − 1) × 100; düşük/baz/yüksek senaryolar gerekli getiri %10/%8/%6.",
           "Kalibre edilmemiştir; AL için tek başına yeterli değildir, sıralama ve karar girdisi değildir.","",
           "| Şirket | Seans | Yıl | Düşük | Baz | Yüksek | Durum |","|---|---|---:|---:|---:|---:|---|"]
    for row in rows:
        validate_result(row)
        if row["symbol"] in seen:raise ValueError("duplicate distance")
        seen.add(row["symbol"]);p=row["percentages"]
        cells=[f"%{p[k]:+.2f}" for k in ("low_pct","base_pct","high_pct")] if p is not None else ["—"]*3
        status=REASONS[row["reason"]] if p is not None else "model uygulanamaz: "+REASONS[row["reason"]]
        lines.append("| "+" | ".join([row["symbol"],row["session"],str(row["annual_count"]),*cells,status])+" |")
    lines.append(f"Uygulanabilir: {sum(x['reason']=='ok' for x in rows)}/{len(rows)}.")
    return "\n".join(lines)+"\n"

def main():
    from scripts.score_ledger import read_batches
    from scripts.daily_research_r import latest,build,SecReader
    from collections import Counter
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/n2-research-distance"):
        return 1
    try:
        now=datetime.now(timezone.utc)
        batches=read_batches(Path("_score_ledger"),r.frozen_members(now))
        if not batches:raise ValueError("empty ledger")
        reader=SecReader(os.getenv("SEC_USER_AGENT"),now)
        report=build(latest(batches),lambda row:reader.review(row["issuer_id"]),now)
        rows=evaluate_candidates(report["candidates"],now)
        md=render(rows)
        path=Path(os.environ["RUNNER_TEMP"])/"n2-research-distance.md"
        with path.open("x",encoding="utf-8") as f:f.write(md)
        print(json.dumps({"candidates":len(rows),"applicable":sum(x["reason"]=="ok" for x in rows),
                          "reasons":dict(Counter(x["reason"] for x in rows))},ensure_ascii=False))
        return 0
    except Exception:
        print("N2: source or publication validation blocked");return 1

if __name__=="__main__":raise SystemExit(main())
