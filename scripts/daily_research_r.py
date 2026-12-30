"""Read-only Phase R report. SEC evidence, no provider operands or order decisions."""
from datetime import date, datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import math
import os
from pathlib import Path
import re

from scripts.score_ledger import read_batches, stamp
from scripts.rotating_preliminary_v3 import frozen_members, REASONS, PRELIMINARY_MODEL_VERSION, SYMBOL
from equity_research.transport import HttpTransport, RateLimiter, strict_json
from equity_research.providers import ProviderFailure

COVERAGE=60
LIMIT=20
SEC_SCAN_LIMIT=60
REPO="fatalvayn-dot/us-equity-research"
CONF=("Düşük","Orta","Yüksek")
NO_BUY="AL YOK: tam puan ve ayrıntılı katılım teyidi yok"
FLAG="SEC_MATERIAL_WEAKNESS_ACTIVE"
FORMS={"8-K":"Özel durum bildirimi","8-K/A":"Özel durum bildirimi düzeltmesi",
       "10-Q":"Üç aylık finansal rapor","10-Q/A":"Üç aylık rapor düzeltmesi",
       "10-K":"Yıllık finansal rapor","10-K/A":"Yıllık rapor düzeltmesi",
       "6-K":"Yabancı şirket bildirimi","20-F":"Yıllık yabancı şirket raporu",
       "NT 10-Q":"Üç aylık rapor gecikme bildirimi","NT 10-K":"Yıllık rapor gecikme bildirimi"}
ITEMS={"1.01":"Önemli sözleşme","1.02":"Sözleşmenin sona ermesi","1.03":"İflas veya kayyım",
       "2.01":"Satın alma veya satış","2.02":"Faaliyet sonuçları","2.03":"Borç yükümlülüğü",
       "2.04":"Borç sözleşmesi olayı","2.05":"Yeniden yapılandırma","2.06":"Değer düşüklüğü",
       "3.01":"Borsa kotasyon bildirimi","3.02":"Kayıtsız menkul kıymet satışı",
       "4.01":"Denetçi değişikliği","4.02":"Önceki finansal rapora güven sorunu",
       "5.02":"Yönetim değişikliği","5.03":"Esas sözleşme değişikliği","5.07":"Ortaklar kurulu oylaması",
       "7.01":"Regulation FD açıklaması","8.01":"Diğer olaylar","9.01":"Finansal tablo ve ekler"}
PERIODIC={"10-Q","10-Q/A","10-K","10-K/A"}
STATUS={"confirmed","dated_confirmed","no_confirmed_match","unknown"}
DOC=re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,180}\.html?",re.I)
ACC=re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")
NVDA_RECEIPT={"accession":"0001045810-26-000101","filed":"2026-12-09","form":"10-Q",
              "url":"https://www.sec.gov/Archives/edgar/data/1045810/000104581026000101/nvda-20261025.htm",
              "section":"Item 4","proof":"reviewed_sec","document_sha256":None}
RECEIPT_KEYS=set(NVDA_RECEIPT)
FILING_KEYS={"form","filed","accession","url","items"}
ROW_KEYS={"symbol","issuer_id","score","confidence","original_confidence","coverage_pct","component_count",
          "reasons","run_started_at","session","risks","risk_evidence","risk_status","filings","distance_pct","al"}

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:raise ValueError("date")
    return date.fromisoformat(s)

def latest(batches):
    rows={}
    for b in batches:
        for r in b["rows"]:
            prior=rows.get(r["issuer_id"])
            if prior is None or (stamp(r["run_started_at"]),r["run_id"])>(stamp(prior["run_started_at"]),prior["run_id"]):
                rows[r["issuer_id"]]=r
    return rows

def url_for(cik,accession,doc):
    if not isinstance(cik,str) or not re.fullmatch(r"[0-9]{10}",cik) or not isinstance(accession,str) or not ACC.fullmatch(accession) or not isinstance(doc,str) or not DOC.fullmatch(doc) or ".." in doc:
        raise ValueError("filing locator")
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-','')}/{doc}"

def validate_locator(r,cik):
    if not isinstance(r["url"],str) or r["url"]!=url_for(cik,r["accession"],r["url"].rsplit("/",1)[-1]):
        raise ValueError("SEC URL")
    day(r["filed"])

def validate_filing(r,cik):
    if not isinstance(r,dict) or set(r)!=FILING_KEYS or r["form"] not in FORMS:
        raise ValueError("filing schema")
    validate_locator(r,cik)
    if not isinstance(r["items"],list) or len(r["items"])>len(ITEMS) or any(i not in ITEMS for i in r["items"]):
        raise ValueError("SEC item")

def validate_receipt(r,cik):
    if not isinstance(r,dict) or set(r)!=RECEIPT_KEYS or r["form"] not in PERIODIC:
        raise ValueError("risk receipt")
    validate_locator(r,cik)
    if r["section"]!=("Item 4" if r["form"].startswith("10-Q") else "Item 9A"):
        raise ValueError("risk section")
    if r["proof"]=="reviewed_sec":
        if cik!="0001045810" or r!=NVDA_RECEIPT:raise ValueError("reviewed receipt")
    elif r["proof"]!="automated_sec" or not isinstance(r["document_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",r["document_sha256"]):
        raise ValueError("risk digest")

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","ix:hidden"):self.hidden+=1
        elif tag in ("div","p","br","tr","td","li","h1","h2","h3","h4"):self.parts.append(" ")
    def handle_endtag(self,tag):
        if tag in ("script","style","ix:hidden"):self.hidden=max(0,self.hidden-1)
        else:self.parts.append(" ")
    def handle_data(self,data):
        if not self.hidden:self.parts.append(data)

def active_weakness(html,form):
    # Conservative same-sentence causal evidence, only within controls section.
    p=Text();p.feed(html);p.close()
    text=re.sub(r"\s+"," ","".join(p.parts)).lower().replace("’","'")
    if form.startswith("10-Q"):
        start=r"\bitem\s*4\s*[.:-]?\s*controls\s+and\s+procedures\b"
        stop=r"\b(?:part\s+ii\s*[.:-]?\s*other\s+information|item\s*5\s*[.:-]?\s*other\s+information|item\s*1\s*[.:-]?\s*legal\s+proceedings)\b"
    elif form.startswith("10-K"):
        start=r"\bitem\s*9a\s*[.:-]?\s*controls\s+and\s+procedures\b"
        stop=r"\bitem\s*(?:9b|9c|10)\s*[.:-]?\s*(?:other\s+information|disclosure|directors)\b"
    else:return False
    for marker in reversed(list(re.finditer(start,text))):
        remaining=text[marker.end():]
        end=re.search(stop,remaining)
        if not end:continue
        section=remaining[:end.start()]
        if len(section)>120000:continue
        # A keyword, generic definition, historical discussion or clean opinion
        # is not enough. Explicit active/ineffective causal claim only.
        if re.search(r"(?<!not )(?<!not yet )\b(?:has|have|were|was)\s+(?:been\s+)?fully\s+remediated\b",section):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+",section):
            if not re.search(r"\bmaterial weakness(?:es)?\b",sentence):continue
            if re.search(r"\b(?:no|any|potential|possible|future)\s+material weakness(?:es)?\b|\b(?:may|might|could)\s+identify\b",sentence):continue
            weak=r"\bmaterial weakness(?:es)?\b"
            ineffective=r"\b(?:not effective|ineffective)\b"
            if (re.search(ineffective+r".{0,1000}\b(?:due to|as a result of|because of)\b.{0,180}"+weak,sentence)
                or re.search(r"\b(?:due to|as a result of|because of)\b.{0,120}"+weak+r".{0,1000}"+ineffective,sentence)
                or re.search(weak+r".{0,180}\b(?:remains? unremediated|(?:has|have) not been fully remediated|(?:is|are) not fully remediated)\b",sentence)):
                return True
    return False

class SecReader:
    def __init__(self,agent,now):
        self.now=now;self.transport={};self.calls=0;self.disabled=not bool(agent)
        if agent:
            limiter=RateLimiter(0.25)
            for accept in ("application/json","text/html"):
                self.transport[accept]=HttpTransport(user_agent=agent,allowed_hosts={"data.sec.gov","www.sec.gov"},
                    timeout=8,budget=8,max_attempts=1,max_bytes=16_000_000,limiter=limiter,accept=accept)
    def get(self,url,accept):
        if self.disabled or self.calls>=2*(SEC_SCAN_LIMIT+1):raise ValueError("SEC budget")
        self.calls+=1
        try:return self.transport[accept].get(url)
        except ProviderFailure as e:
            if getattr(e,"http_status",None) in (401,403,429):self.disabled=True
            raise
    def review(self,cik):
        filings=[];periodic=None
        try:
            response=self.get(f"https://data.sec.gov/submissions/CIK{cik}.json","application/json")
            obj=strict_json(response.body)
            if str(obj["cik"]).zfill(10)!=cik:raise ValueError("SEC identity")
            recent=obj["filings"]["recent"];n=len(recent["form"])
            for key in ("accessionNumber","filingDate","primaryDocument","items"):
                if len(recent[key])!=n:raise ValueError("filing columns")
            for i in range(n):
                form=recent["form"][i];filed=recent["filingDate"][i]
                if form not in FORMS or day(filed)>self.now.date():continue
                acc=recent["accessionNumber"][i]
                try:url=url_for(cik,acc,recent["primaryDocument"][i])
                except ValueError:continue
                codes=recent["items"][i]
                codes=sorted(set(re.findall(r"(?<!\d)\d\.\d{2}(?!\d)",codes))) if isinstance(codes,str) else []
                filing={"form":form,"filed":filed,"accession":acc,"url":url,"items":[x for x in codes if x in ITEMS]}
                validate_filing(filing,cik);filings.append(filing)
            filings.sort(key=lambda x:(x["filed"],x["accession"]),reverse=True)
            periodic=next((f for f in filings if f["form"] in PERIODIC),None)
            if periodic:
                doc=self.get(periodic["url"],"text/html")
                html=doc.body.decode("utf-8",errors="replace")
                if active_weakness(html,periodic["form"]):
                    receipt={k:periodic[k] for k in ("form","filed","accession","url")}
                    receipt.update(section="Item 4" if periodic["form"].startswith("10-Q") else "Item 9A",
                                   proof="automated_sec",document_sha256=sha256(doc.body).hexdigest())
                    validate_receipt(receipt,cik)
                    return filings[:3],receipt,"confirmed"
                if cik=="0001045810" and periodic["accession"]==NVDA_RECEIPT["accession"]:
                    return filings[:3],dict(NVDA_RECEIPT),"confirmed"
                return filings[:3],None,"no_confirmed_match"
        except (ProviderFailure,ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError):
            pass
        if cik=="0001045810" and self.now.date()>=day(NVDA_RECEIPT["filed"]) and (periodic is None or periodic["accession"]==NVDA_RECEIPT["accession"]):
            return filings[:3],dict(NVDA_RECEIPT),"dated_confirmed"
        return filings[:3],None,"unknown"

def project(r,filings,receipt,status):
    conf=r["confidence"]
    if receipt:conf=CONF[max(0,CONF.index(conf)-1)]
    p={k:r[k] for k in ("symbol","issuer_id","score","coverage_pct","component_count","reasons","run_started_at","session")}
    p.update(confidence=conf,original_confidence=r["confidence"],risks=[FLAG] if receipt else [],
             risk_evidence=receipt,risk_status=status,filings=filings,distance_pct=None,al=NO_BUY)
    validate_candidate(p)
    return p

def percent(x):
    return type(x) in (int,float) and math.isfinite(x) and 0<=x<=100

def validate_candidate(r):
    if not isinstance(r,dict) or set(r)!=ROW_KEYS or not isinstance(r["symbol"],str) or not SYMBOL.fullmatch(r["symbol"]) or not re.fullmatch(r"[0-9]{10}",r["issuer_id"]):
        raise ValueError("report row schema")
    stamp(r["run_started_at"]);day(r["session"])
    if r["original_confidence"] not in CONF or r["confidence"] not in CONF or not percent(r["coverage_pct"]) or type(r["component_count"]) is not int or not 0<=r["component_count"]<=6:
        raise ValueError("score type")
    if (r["score"] is not None and not percent(r["score"])) or (r["score"] is None and r["component_count"]!=0):
        raise ValueError("score value")
    if not isinstance(r["reasons"],list) or not r["reasons"] or any(k not in REASONS for k in r["reasons"]):
        raise ValueError("reason schema")
    if r["distance_pct"] is not None or r["al"]!=NO_BUY or r["risk_status"] not in STATUS:
        raise ValueError("gate or distance")
    if r["risk_evidence"] is not None:
        validate_receipt(r["risk_evidence"],r["issuer_id"])
        if r["risks"]!=[FLAG] or r["confidence"]!=CONF[max(0,CONF.index(r["original_confidence"])-1)] or r["risk_status"] not in ("confirmed","dated_confirmed"):
            raise ValueError("risk binding")
    elif r["risks"]!=[] or r["confidence"]!=r["original_confidence"] or r["risk_status"] in ("confirmed","dated_confirmed"):
        raise ValueError("risk binding")
    if not isinstance(r["filings"],list) or len(r["filings"])>3:raise ValueError("filing count")
    for f in r["filings"]:validate_filing(f,r["issuer_id"])

def eligible(r):
    return r["score"] is not None and r["confidence"] in ("Orta","Yüksek") and r["coverage_pct"]>=COVERAGE and r["component_count"]>=2

def build(rows,review,now,universe_count=666):
    raw=sorted(rows.values(),key=lambda r:(-(r["score"] if r["score"] is not None else -1),r["symbol"]))
    candidates=[];waiting=[];scanned=0
    # Review possible leaders in rank order; downgrade before selection. Bound
    # requests and explicitly mark unreviewed candidates rather than invent flags.
    for r in raw:
        preliminary=project(r,[],None,"unknown")
        if eligible(preliminary) and len(candidates)<LIMIT and scanned<SEC_SCAN_LIMIT:
            filings,receipt,status=review(r);scanned+=1
            p=project(r,filings,receipt,status)
            if eligible(p):candidates.append(p);continue
        else:p=preliminary
        waiting.append(p)
    return {"generated_at":now.isoformat(),"observed":len(rows),"unobserved":universe_count-len(rows),
            "universe_count":universe_count,"candidates":candidates,"waiting":waiting}

def render(report,nvda=None):
    if set(report)!={"generated_at","observed","unobserved","universe_count","candidates","waiting"}:
        raise ValueError("report schema")
    stamp(report["generated_at"])
    for key in ("observed","unobserved","universe_count"):
        if type(report[key]) is not int or report[key]<0:raise ValueError("count")
    if report["observed"]+report["unobserved"]!=report["universe_count"] or report["universe_count"]!=666:
        raise ValueError("universe census")
    rows=report["candidates"]+report["waiting"]
    if len(rows)!=report["observed"] or len({r["issuer_id"] for r in rows})!=len(rows) or len(report["candidates"])>LIMIT:
        raise ValueError("report census")
    for r in rows:validate_candidate(r)
    if any(not eligible(r) for r in report["candidates"]):raise ValueError("ranking gate")
    dates=[r["run_started_at"] for r in rows]
    lines=["# ABD günlük araştırma raporu — Faz R","","Araştırma varsayımı v1, kalibre edilmemiş: büyüme dikkate alınmıyor; döngüsel şirketlerde medyan FCF yanıltıcı olabilir. Karar girdisi değildir.","",
           f"Rapor UTC: {report['generated_at']}. Model: {PRELIMINARY_MODEL_VERSION}.",
           f"Gözlenen şirket: {report['observed']}/666; henüz puan kaydı olmayan: {report['unobserved']}.",
           f"Puan kayıt aralığı UTC: {min(dates) if dates else 'yok'} — {max(dates) if dates else 'yok'}.",
           "Seçim: en güncel deneme (puan yoksa eski puanla doldurulmaz), güven en az Orta, veri tamlığı en az %60, en az iki bileşen.",
           "%60 eşiği, eksik veri ağırlığını sınırlamak için araştırma filtresidir; model ve katılım eşiği değildir.",
           "SEC kontrolü: en fazla 60 sıralama adayı. Eşleşme bulunmaması, zayıflık yokluğu kanıtı değildir.",
           "Bileşen alt puanları ledger'da bulunmaz; yalnız gözlenen bileşen sayısı ve kayıtlı eksikler gösterilir.",
           "Normalize FCF getirisi ve büyümesiz tutucu alt sınır farkı: ayrı araştırma bölümünde (mevcutsa). Yatırım emri veya AL onayı üretilmez.","",
           "## İlk 20 araştırma adayı","","| Şirket | Ön puan | Güven (kaynak → rapor) | Tamlık | Kayıt UTC | AL durumu |",
           "|---|---:|---|---:|---|---|"]
    for r in report["candidates"]:
        lines.append(f"| {r['symbol']} | {r['score']:.2f} | {r['original_confidence']} → {r['confidence']} | %{r['coverage_pct']:.2f} | {r['run_started_at']} | {NO_BUY} |")
    labels={"confirmed":"kanıtlı eşleşme","dated_confirmed":"tarihli kanıt; güncellik teyitsiz",
            "no_confirmed_match":"kanıtlı eşleşme bulunmadı","unknown":"kontrol belirsiz"}
    for r in report["candidates"]:
        lines+=["",f"### {r['symbol']}",f"Bileşen: {r['component_count']}/6. Kayıtlı gerekçeler: {', '.join(r['reasons'])}.",
                f"Risk: {', '.join(r['risks']) if r['risks'] else 'kanıtlı bayrak yok'}; SEC: {labels[r['risk_status']]}.",
                "Normalize FCF getirisi hesaplanmadıysa aşağıdaki araştırma bölümüne bakınız."]
        if (e:=r["risk_evidence"]):
            lines.append(f"İç kontrol: [{e['form']} {e['section']}, {e['filed']}, {e['accession']}]({e['url']}).")
        if not r["filings"]:lines.append("SEC başlıkları: doğrulanamadı.")
        for f in r["filings"]:
            items="; ".join(ITEMS[i] for i in f["items"])
            lines.append(f"- [{f['filed']} {f['form']} — {FORMS[f['form']]}]({f['url']})"+(f": {items}" if items else ""))
    if nvda is not None:
        receipt,status=nvda
        if status not in STATUS:raise ValueError("NVDA status")
        lines+=["","## NVIDIA özel kontrol notu",labels[status]+"."]
        if receipt:
            validate_receipt(receipt,"0001045810")
            lines.append(f"{FLAG}: [{receipt['form']} {receipt['section']}, {receipt['filed']}, {receipt['accession']}]({receipt['url']}). Güven yalnız raporda bir kademe düşer; bayrak tek başına AL engeli değildir.")
    lines+=["","## Bekleme listesi","","| Şirket | Ön puan | Güven | Tamlık | Son kayıt UTC | Neden |","|---|---:|---|---:|---|---|"]
    for r in report["waiting"]:
        reason="puan yok" if r["score"] is None else "güven veya kapsam eşiği" if not eligible(r) else "ilk 20 dışı / SEC inceleme sınırı"
        score="yok" if r["score"] is None else f"{r['score']:.2f}"
        risk=("; "+FLAG if r["risk_evidence"] else "")
        lines.append(f"| {r['symbol']} | {score} | {r['confidence']} | %{r['coverage_pct']:.2f} | {r['run_started_at']} | {reason}; {', '.join(r['reasons'])}{risk}; AL YOK |")
        if (e:=r["risk_evidence"]):
            lines.append(f"| {r['symbol']} | — | — | — | — | [{e['filed']} {e['accession']}]({e['url']}) |")
    return "\n".join(lines)+"\n"

def atlas_section(data,members,now,screening):
    # A supplementary view cannot change the selection, prevent the daily report,
    # or expose an exception originating from optional data.
    try:
        from scripts import atlas_research
        return atlas_research.render(atlas_research.build(data,members,now,screening))
    except Exception:
        return "\n## ATLAS araştırma durumu\n\nEk rapor üretilemedi. Ön puanlar ayrı gösterildi.\n"


def main():
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main":
        print("Faz R: workflow sınırı");return 1
    try:
        now=datetime.now(timezone.utc);members=frozen_members(now)
        batches=read_batches(Path("_score_ledger"),members)
        if not batches:raise ValueError("empty ledger")
        data=latest(batches)
        sec=SecReader(os.getenv("SEC_USER_AGENT"),now)
        cache={}
        def review(r):
            cik=r["issuer_id"]
            if cik not in cache:cache[cik]=sec.review(cik)
            return cache[cik]
        report=build(data,review,now)
        _,receipt,status=review({"issuer_id":"0001045810"})
        from scripts import research_distance
        distances,ranks,cohort_day,n,applicable,scope=research_distance.evaluate_report(report["candidates"],data,now,{x["issuer_id"] for b in batches for x in b["rows"] if x["score"] is not None})
        md=render(report,(receipt,status))+research_distance.render(distances,ranks,cohort_day=cohort_day,cohort_count=n,applicable_count=applicable,scope=scope)
        from scripts import estimated_shariah
        from scripts import p9_report_reference
        from scripts.rotating_preliminary_v3 import completed_session
        from datetime import timedelta
        infos=estimated_shariah.infos_for(report,members)
        reference,_=completed_session(now-timedelta(minutes=16))
        measured=p9_report_reference.measurement_for_report(report,members,reference.isoformat())
        screening,screen_session,screen_months,screen_calls=(measured if measured is not None else estimated_shariah.evaluate(infos,now))
        md+=p9_report_reference.render_reference(measured is not None)
        estimated_shariah.publish(screening,screen_session,screen_months,screen_calls,report,
                                 Path(os.environ["RUNNER_TEMP"])/"p7-participation.json")
        md+=estimated_shariah.render([x for x in screening if "top20" in x["cohorts"]],report)
        md+=atlas_section(data,members,now,screening)
        from scripts.research_candidate_ledger import write_snapshot
        write_snapshot(report,data,ranks,scope,[{"issuer_id":x["issuer_id"],"status":"UYGUNSUZ" if x["status"]=="UYGUNSUZ" else "BELİRSİZ"} for x in screening],md,now,members)
        path=Path(os.environ["RUNNER_TEMP"])/"daily-research-r.md"
        with path.open("x",encoding="utf-8") as f:f.write(md)
        print(f"Faz R: {report['observed']} gözlenen; {len(report['candidates'])} aday; {len(report['waiting'])} bekleme; SEC GET {sec.calls}; AL 0")
        return 0
    except Exception:
        print("Faz R: ledger, SEC veya yayım doğrulaması başarısız");return 1

if __name__=="__main__":raise SystemExit(main())
