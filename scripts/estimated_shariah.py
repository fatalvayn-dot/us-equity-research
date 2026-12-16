"""P9: local, uncalibrated point estimates. No market operands or share counts leave RAM."""
from collections import Counter
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,localcontext
from hashlib import sha256
from pathlib import Path
from time import monotonic
import json,math,os,re
from scripts import preliminary_shariah as q
from scripts import sp_shariah_screen as p
from scripts import rotating_preliminary_v3 as r
from scripts import participation_measure_r as old
from scripts.daily_research_r import Text,url_for
from scripts.score_ledger import read_batches

VERSION="sp-estimated-ratios-v1"
LABEL="TAHMİNİ UYGUN (doğrulanmadı, nokta tahmin; nihai karar kullanıcıya aittir)"
STATUSES={"UYGUNSUZ","TAHMİNİ UYGUN","BELİRSİZ"}
BASE_TOP=("0000006281","0000006951","0000089439","0000315852","0000723125","0000769397","0000772406","0000820313","0000840489","0000872589","0000879169","0000891103","0000895126","0000896878","0000914475","0000939767","0001000694","0001023024","0001034842","0001035267")
WORDS={
 "advertising":r"\b(?:advertising agency|advertising services|advertising network|advertising platform|digital advertising|advertising space|advertising inventory|advertising revenue)\b",
 "entertainment":r"\b(?:music streaming|music publishing|recorded music|music production|adult entertainment|pornograph\w*|nightclubs?|cinema operations|movie theaters?|film production|motion picture production)\b",
 "alcohol":r"\b(?:alcoholic beverages?|beer|wine|distilled spirits|liquor|spirits|brewery|breweries|distillery|distilleries)\b",
 "conventional_finance":r"\b(?:insurance underwriting|insurance products?|insurance services|insurance brokerage|insurance policies|commercial banking|investment banking|retail banking|banking services|consumer lending|mortgage lending|payday loans|interest-bearing loans|financial leasing|interest income from loans)\b",
 "gambling":r"\b(?:casino gaming|casinos?|sports betting|online betting|betting services|wagering|gambling services|lottery games|lottery tickets|online gambling)\b",
 "pork":r"\b(?:pork products?|pork|swine production|pig farming|ham|bacon)\b",
 "tobacco":r"\b(?:tobacco products?|cigars?|cigarettes?|vaping products?|e-cigarettes?|nicotine products?)\b",
 "cannabis":r"\b(?:recreational cannabis|recreational marijuana|adult-use cannabis|recreational drugs)\b",
 "deferred_gold_silver":r"\b(?:gold|silver)\b.{0,45}\b(?:deferred payment|forward contracts?|futures contracts?|credit sales)\b",
}
# A phrase must be linked to an affirmative own-business commercial activity.
COMMERCIAL=re.compile(r"\b(?:we|our|the company|the business|our subsidiaries|our segment)\b.{0,140}\b(?:sell|sells|selling|sale|sales|distribute|distributes|distribution|manufacture|manufactures|manufacturing|produce|produces|production|market|markets|marketing|provide|provides|providing|offer|offers|offering|operate|operates|operating|own|owns|derive|generates?|earn|revenues?|specializ\w*|business includes|business consists|engag\w*)\b",re.I)
# Generic insurance expense, employee benefits, risk, financing and customer
# mentions do not assert that the issuer sells the service.
GENERIC=re.compile(r"\b(?:insurance coverage|insurance premiums|insurance expenses|insurance costs|insurance against|health insurance|employee benefits|interest expense|interest payments|interest on|advertising expenses|advertising costs|advertising spend|our customers include|customers in the|customers that|suppliers|risk of|not engage|do not|does not|not sell|not provide)\b",re.I)
DIRECT=re.compile(r"\b(?:we|our|the company)\b.{0,55}\b(?:sell|sells|selling|produce|produces|manufacture|manufactures|provide|provides|offer|offers|operate|operates|derive)\b.{0,60}$",re.I)
# Conservative SIC signals remain review-only except the original exclusion policy.
SIC_PREFIX=("60","61","62","63","64","67","21")
SIC_CODES=q.SIC_CODES|{"7993","7999"}
EXTRA_TAGS={"CashCashEquivalentsAndShortTermInvestments","CashAndShortTermInvestments","CashAndCashEquivalentsAndShortTermInvestments","LongTermDebtAndFinanceLeaseObligations","FinanceLeaseLiabilityCurrent","FinanceLeaseLiabilityNoncurrent","DebtNoncurrent","DebtAndFinanceLeaseObligations","ShortTermDebtCurrent"}
TAGS=q.TAGS|EXTRA_TAGS
DEBT_METHODS={"total_debt","current_noncurrent","maturity_plus_short","liabilities_proxy","missing"}
CASH_METHODS={"combined_plus_long","cash_short_long","assets_proxy","missing"}
HEX=q.HEX

STRONG_CATEGORIES=frozenset(("pork","alcohol","tobacco","gambling"))
NEGATION=re.compile(r"\b(?:do not|does not|not sell|not provide)\b",re.I)
ITEM_ONE=re.compile(r"\bitems?\s*1(?![a-z0-9])",re.I)
SECTION_LIMIT=200000
START=re.compile(r"\bitems?\s*1\b[\s.\-:|–—/]*(?:(?P<combined>and\s+(?:item\s*)?2\b)[\s.\-:|–—/]*)?(?:description\s+of\s+(?:the\s+)?business|business(?:\s+(?:overview|and\s+properties))?)\b",re.I)
END=re.compile(r"\bitems?\s*(?:1\s*a|1\s*b|2|3)(?![a-z0-9])(?:[\s.\-:|–—/]+)(?:risk\s+factors|unresolved\s+staff\s+comments|properties|legal\s+proceedings|[.\-:|–—])?",re.I)
COMBINED_END=re.compile(r"\bitems?\s*(?:1\s*a|3)(?![a-z0-9])(?:[\s.\-:|–—/]+)(?:risk\s+factors|legal\s+proceedings|[.\-:|–—])?",re.I)

def filing_text(html):
    parser=Text();parser.feed(html);parser.close()
    return re.sub(r"\s+"," ","".join(parser.parts))

class SectionAnchors(Text):
    """Preserve inline text and resolve real document targets, not contents entries."""
    BLOCKS=frozenset(("div","p","br","tr","td","th","li","h1","h2","h3","h4","h5","h6","section","article","hr","table"))
    HIDDEN=frozenset(("script","style","ix:hidden"))
    def __init__(self):
        super().__init__()
        self.text_offset=0
        self.targets={}
        self.links=[]
        self.link=None
    def append(self,data):
        self.parts.append(data)
        self.text_offset+=len(data)
    def handle_starttag(self,tag,attrs):
        if tag in self.HIDDEN:
            self.hidden+=1
            return
        if self.hidden:return
        if tag in self.BLOCKS:self.append("\n")
        attrs=dict(attrs)
        for key in ("id","name"):
            if attrs.get(key):
                self.targets.setdefault(attrs[key],set()).add(self.text_offset)
        if tag=="a":
            href=attrs.get("href") or ""
            self.link=[href[1:],self.text_offset,[]] if href.startswith("#") and len(href)>1 else None
    def handle_data(self,data):
        if self.hidden:return
        self.append(data)
        if self.link is not None:self.link[2].append(data)
    def handle_endtag(self,tag):
        if tag in self.HIDDEN:
            self.hidden=max(0,self.hidden-1)
            return
        if self.hidden:return
        if tag=="a" and self.link is not None:
            target,offset,parts=self.link
            self.links.append((target,offset,"".join(parts)))
            self.link=None
        if tag in self.BLOCKS:self.append("\n")

def heading_key(value):
    return re.sub(r"[\s.\-:|–—/]+","",value).lower()

def start_heading(key):
    return bool(re.fullmatch(r"(?:(?:items?)?1(?:and(?:item)?2)?)?(?:business(?:andproperties|overview)?|descriptionof(?:the)?business|corporatestructureindustryandotherinformation)|(?:item1)?abouthoneywell",key))

def stop_heading(key):
    # Recognize a boundary, not a reference inside prose.
    return bool(re.fullmatch(r"(?:(?:item)?1a)?riskfactors|(?:item)?1b(?:unresolvedstaffcomments)?|(?:item)?1c(?:cybersecurity)?|(?:item)?2properties|(?:item)?3legalproceedings",key))

def anchor_section(html):
    parser=SectionAnchors();parser.feed(html);parser.close()
    raw="".join(parser.parts)
    labels={}
    for target,offset,label in parser.links:
        positions=parser.targets.get(target,set())
        if len(positions)!=1:continue
        dest=next(iter(positions))
        if offset>=dest:continue
        key=heading_key(label)
        if key and not key.isdigit():labels.setdefault(dest,[]).append(key)
    starts=set();ends=set()
    for dest,keys in labels.items():
        # Table columns may hold separate links to the same target.
        options=keys+["".join(keys)]
        if any(start_heading(k) for k in options):starts.add(dest)
        if any(stop_heading(k) for k in options):ends.add(dest)
    # Prefer linked body targets, especially unnumbered sections. In documents
    # without usable links, accept only complete standalone numbered headings.
    def choose(begins,stops):
        candidates=[]
        for begin in sorted(begins):
            limit=min((x for x in stops if x>begin),default=None)
            if limit is None:continue
            content=re.sub(r"\s+"," ",raw[begin:limit]).strip()
            # Reject table-of-contents fragments and heading-only spans.
            if len(content)>=100 and len(re.findall(r"\b[A-Za-z]{3,}\b",content))>=20:
                candidates.append(content[:SECTION_LIMIT])
        return max(candidates,key=len,default="")
    anchored=choose(starts,ends)
    if anchored:return anchored,"anchor_item_end"
    # Match block headings with split inline formatting; never search arbitrary
    # prose for an unnumbered Business marker.
    offset=0;block_starts=set();block_ends=set()
    for line in raw.splitlines(keepends=True):
        key=heading_key(line)
        if start_heading(key) and re.match(r"(?:items?)?1",key):block_starts.add(offset)
        if stop_heading(key):block_ends.add(offset)
        offset+=len(line)
    bounded=choose(block_starts,block_ends)
    return (bounded,"combined_item_end") if bounded else ("","anchor_not_resolved")

def section_details(html):
    text=filing_text(html)
    starts=list(START.finditer(text))
    if not starts:
        recovered,reason=anchor_section(html)
        return (recovered,reason) if recovered else ("","item_one_heading_unrecognized" if ITEM_ONE.search(text) else "item_one_missing")
    sections=[]
    for i,m in enumerate(starts):
        # Never extend a contents entry through a later actual Item 1 heading.
        limit=starts[i+1].start() if i+1<len(starts) else len(text)
        remain=text[m.end():limit]
        combined=bool(m.group("combined"))
        end=(COMBINED_END if combined else END).search(remain)
        if combined and not end:continue
        content=remain[:end.start()] if end else remain[:SECTION_LIMIT]
        content=content[:SECTION_LIMIT].strip()
        if re.search(r"[A-Za-z]{3,}",content):
            sections.append((content,"combined_item_end" if combined else "bounded_item_end" if end else "bounded_no_end"))
    if not sections:
        recovered,reason=anchor_section(html)
        return (recovered,reason) if recovered else ("","item_one_empty")
    return max(sections,key=lambda x:len(x[0]))

def section(html):
    return section_details(html)[0]

def item_one_contexts(html):
    text=filing_text(html)
    matches=list(ITEM_ONE.finditer(text))
    return len(matches),[safe_excerpt(text[max(0,m.start()-60):m.end()+60]) for m in matches[:20]]

def missing_section_diagnostics(html):
    text=filing_text(html)
    token_count=len(re.findall(r"\bitems?\b",text,re.I))
    contexts=[]
    if token_count==0:
        parser=SectionAnchors();parser.feed(html);parser.close()
        raw="".join(parser.parts)
        offset=0
        for line in raw.splitlines(keepends=True):
            match=re.search(r"\bbusiness\b",line,re.I)
            if match and len(line.strip())<=120 and len(line.split())<=12:
                pos=offset+match.start()
                contexts.append(safe_excerpt(raw[max(0,pos-60):pos+len(match[0])+60]))
                if len(contexts)==3:break
            offset+=len(line)
    return {"extracted_text_length":len(text),"item_token_count":token_count,
            "business_heading_contexts":contexts}

def safe_excerpt(s):
    # Short SEC context, redact all numeric/currency tokens (not a market payload).
    s=re.sub(r"\S*[\d$€£¥]\S*","[redacted]",s)
    return " ".join(s.split()[:24])[:240]

# Liquor also denotes cocoa paste and industrial process liquids.
# Require an explicit local alcohol cue; excluded compounds take precedence.
LIQUOR_NONALCOHOL=re.compile(r"\b(?:chocolate|cocoa|black|mother|urea)[\s-]+liquor\b",re.I)
LIQUOR_CONTEXT=re.compile(r"\b(?:alcohol|alcoholic|distilled|spirits)\b",re.I)

def liquor_is_alcohol(sentence,m):
    if any(x.start()<=m.start() and x.end()>=m.end() for x in LIQUOR_NONALCOHOL.finditer(sentence)):
        return False
    # A six-word window on either side, bounded by punctuation.
    before=re.split(r"[.!?;:]",sentence[:m.start()])[-1]
    after=re.split(r"[.!?;:]",sentence[m.end():])[0]
    left=" ".join(re.findall(r"[A-Za-z]+",before)[-6:])
    right=" ".join(re.findall(r"[A-Za-z]+",after)[:6])
    return bool(LIQUOR_CONTEXT.search(left) or LIQUOR_CONTEXT.search(right)
                or re.search(r"\bwine\s+and$",left,re.I)
                or re.match(r"^stores?\b",right,re.I))

def term_rejection(cat,sentence,m):
    if cat=="alcohol" and m.group(0).lower()=="liquor" and not liquor_is_alcohol(sentence,m):
        return "liquor_non_alcohol_context"
    # Strong categories are review signals, not automatic exclusions.
    if cat in STRONG_CATEGORIES:
        # Local negation: a separate affirmative sentence still triggers review.
        if NEGATION.search(sentence):
            return "negated"
    else:
        if len(sentence)>1600:return "sentence_too_long"
        before=sentence[max(0,m.start()-150):m.start()]
        if not COMMERCIAL.search(sentence):return "no_commercial"
        if GENERIC.search(sentence) and not DIRECT.search(before):return "generic_blocked"
        if not DIRECT.search(before):
            near=sentence[max(0,m.start()-90):m.end()+90]
            if not re.search(r"\b(?:our|we|the company)\b",near,re.I) or not re.search(r"\b(?:products?|services?|segments?|revenues?|sales|operations?|business)\b",near,re.I):
                return "no_own_business_near"
    if not re.fullmatch(r"[a-z -]{2,80}",m.group(0).lower()):return "bad_word"
    return None

def scan(html):
    text=section(html)
    if not text.strip():return "unknown",[],[],[]
    oldwords=sorted({m.group(0).lower() for pat in q.TERMS.values() for m in re.finditer(pat,text,re.I|re.S) if len(m.group(0))<=45 and re.fullmatch(r"[A-Za-z -]+",m.group(0))})
    hits=[];examples=[]
    for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])",text):
        for cat,pat in WORDS.items():
            for m in re.finditer(pat,sentence,re.I|re.S):
                if term_rejection(cat,sentence,m) is not None:continue
                word=m.group(0).lower()
                hits.append((cat,word))
                words=sentence.split();idx=len(sentence[:m.start()].split())
                excerpt=safe_excerpt(" ".join(words[max(0,idx-12):idx+12]))
                if excerpt:examples.append({"category":cat,"keyword":word,"excerpt":excerpt})
    uniq=sorted(set(hits))
    return ("match" if uniq else "clean"),oldwords,[{"category":a,"keyword":b} for a,b in uniq],examples[:8]

def decision(excluded,activity,debt_pct,cash_pct,income_pct):
    if excluded:return "UYGUNSUZ"
    def ok(v,limit):
        return v is not None and Decimal(v).is_finite() and 0<=Decimal(v)<=Decimal(limit)
    return "TAHMİNİ UYGUN" if activity=="clean" and ok(debt_pct,24) and ok(cash_pct,24) and (income_pct is None or ok(income_pct,4)) else "BELİRSİZ"

def pick(vals,tags):
    for t in tags:
        if t in vals and vals[t]>=0:return vals[t],t
    return None,None

def debt(vals):
    v,t=pick(vals,("DebtAndCapitalLeaseObligations","DebtAndFinanceLeaseObligations"))
    if v is not None:return v,[t],"total_debt"
    cur,ct=pick(vals,("DebtCurrent",))
    non,nt=pick(vals,("LongTermDebtNoncurrent","DebtNoncurrent"))
    if cur is not None and non is not None:
        # DebtCurrent contains current maturities and short-term debt. No overlap.
        return cur+non,[ct,nt],"current_noncurrent"
    cur,ct=pick(vals,("LongTermDebtCurrent",))
    short,st=pick(vals,("ShortTermBorrowings","ShortTermDebtCurrent"))
    if cur is not None and non is not None and short is not None:
        return cur+non+short,[ct,nt,st],"maturity_plus_short"
    v,t=pick(vals,("Liabilities",))
    return (v,[t],"liabilities_proxy") if v is not None else (None,[],"missing")

def cash(vals):
    v,t=pick(vals,("CashCashEquivalentsAndShortTermInvestments","CashAndCashEquivalentsAndShortTermInvestments","CashAndShortTermInvestments"))
    long,lt=pick(vals,("LongTermInvestments","MarketableSecuritiesNoncurrent"))
    if v is not None and long is not None:return v+long,[t,lt],"combined_plus_long"
    c,ct=pick(vals,("CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents","CashAndCashEquivalentsAtCarryingValue"))
    short,st=pick(vals,("ShortTermInvestments","MarketableSecuritiesCurrent"))
    if c is not None and short is not None and long is not None:return c+short+long,[ct,st,lt],"cash_short_long"
    v,t=pick(vals,("Assets",))
    return (v,[t],"assets_proxy") if v is not None else (None,[],"missing")

def month_ends(days,session):
    months={}
    for d in sorted(days):
        dt=date.fromisoformat(d)
        if dt.strftime("%Y-%m")<session.strftime("%Y-%m"):months[d[:7]]=d
    return list(months.values())[-36:]

def redact_fact(f):
    return {k:v for k,v in f.items() if k!="value"}|{"method":VERSION}

def validate_receipt(f,cik):
    if set(f)!={"accession","concept","context","sha256","url","method"} or f["method"]!=VERSION or not old.ACC.fullmatch(f["accession"]) or not HEX.fullmatch(f["sha256"]) or f["url"]!=r.companyfacts_url(cik):raise ValueError("receipt")
    ctx=f["context"]
    if set(ctx)!={"end","filed","form","start","unit"} or old.day(ctx["end"])>old.day(ctx["filed"]):raise ValueError("context")
    if f["concept"]=="dei:EntityCommonStockSharesOutstanding":
        if ctx["unit"]!="shares" or ctx["start"] is not None:raise ValueError("shares context")
    elif f["concept"] not in {"us-gaap:"+t for t in TAGS} or ctx["unit"]!="USD":raise ValueError("concept")

def facts(payload,cik,statement,digest):
    if not statement:return {}
    out={}
    for t in sorted(TAGS):
        # Instant consolidated facts only; income is not inferred from net interest.
        if t in p.DURATION:continue
        choices=set()
        for x in payload.get("facts",{}).get("us-gaap",{}).get(t,{}).get("units",{}).get("USD",[]):
            try:
                if (x["accn"],x["end"],x["filed"],x["form"])!=(statement["accession"],statement["end"],statement["filed"],statement["form"]):continue
                if x.get("start") is not None or any(x.get(k) for k in ("segment","segments","dimension","dimensions")):continue
                val=p.numeric(x["val"])
                if val is not None and val>=0:choices.add(val)
            except Exception:continue
        if len(choices)==1:
            val=next(iter(choices));out[t]=(val,redact_fact(p.receipt(cik,"us-gaap:"+t,{**statement,"start":None,"unit":"USD"},val,digest)))
    return out

def monthly_average(days,raw,split,points,receipts):
    # No price imputation: missing months are omitted. Shares use only the
    # nearest *previously filed* disclosure, never a later filing.
    values=[];proof=[]
    for d in days:
        dt=old.day(d)
        if d not in raw or d not in split or raw[d]<=0 or split[d]<=0:continue
        eligible=[(i,x) for i,x in enumerate(points) if x[0]<=x[1]<dt]
        if not eligible:continue
        i,(e,f,v)=max(eligible,key=lambda x:(x[1][0],x[1][1]))
        # At least one observed close on/before share observation is needed to
        # compare split basis; if a split occurred before month end, omit month.
        prev=[x for x in raw if x<=e.isoformat() and x in split and raw[x]>0 and split[x]>0]
        if not prev:continue
        prev=max(prev)
        if (e-old.day(prev)).days>7:continue
        if abs(raw[prev]/split[prev]-raw[d]/split[d])>Decimal("0.0001"):continue
        if v<=0:continue
        values.append(raw[d]*v)
        proof.append({"month_end":d,"share_receipt":redact_fact(receipts[i]),"carry_forward":e!=dt})
    return (sum(values)/len(values) if len(values)>=24 else None),proof

def activity_scan(sec,cik,meta,session):
    if not meta:return None
    try:
        obj=r.strict_json(meta.body);x=obj["filings"]["recent"];choices=[]
        for form,a,f,e,doc in zip(x["form"],x["accessionNumber"],x["filingDate"],x["reportDate"],x["primaryDocument"],strict=True):
            if form=="10-K" and old.day(e)<=old.day(f)<=session:choices.append((e,f,a,doc))
        if not choices:return None
        e,f,a,doc=max(choices);url=url_for(cik,a,doc);response,_=sec.get(url,"text/html")
        if not response:return None
        state,words,hits,examples=scan(response.body.decode("utf-8",errors="replace"))
        return {"accession":a,"context":{"end":e,"filed":f,"form":"10-K"},"url":url,"sha256":sha256(response.body).hexdigest(),"method":VERSION,
                "state":state,"old_keywords":words,"hits":hits,"examples":examples}
    except Exception:return None

def pct(a,b):
    if a is None or b is None or b<=0:return None
    v=a/b*100
    if not v.is_finite() or not 0<=v<=100000000:return None
    # Preserve the threshold decision before display rounding.
    return format(v,"f")

def assess(sec,cik,info,session,raw,split,days,ex):
    meta,_=sec.get(r.submissions_url(cik));cf,_=sec.get(r.companyfacts_url(cik))
    sic=None;statement=None;one_ticker=False
    if meta:
        try:
            obj=r.strict_json(meta.body)
            if str(obj["cik"]).zfill(10)!=cik:raise ValueError("identity")
            value=str(obj.get("sic") or "")
            if re.fullmatch(r"[0-9]{4}",value):
                sic={"code":value,"sha256":sha256(meta.body).hexdigest(),"url":r.submissions_url(cik)}
            statement=p.latest_statement(obj,session)
            one_ticker=obj.get("tickers")==[info["symbol"]]
        except Exception:pass
    scanrow=activity_scan(sec,cik,meta,session)
    code=sic["code"] if sic else None
    activity="unknown" if not scanrow or not code else "match" if code.startswith(SIC_PREFIX) or code in SIC_CODES else scanrow["state"]
    from equity_research.sector_policy import definite_primary_activity_exclusion
    excluded=cik in ex or bool(code and definite_primary_activity_exclusion(code))
    # Existing specific SEC alcohol evidence remains valid via registry.
    vals={};denom=None;months=[];debt_tags=[];cash_tags=[];dm=cm="missing"
    if cf:
        try:
            _,payload=r.SecCompanyFacts._parse(cf,cik);h=sha256(cf.body).hexdigest()
            vals=facts(payload,cik,statement,h)
            pts,receipts=p.share_points(payload,cik,h,session)
            if one_ticker:
                denom,months=monthly_average(days,raw.get(info["symbol"],{}),split.get(info["symbol"],{}),pts,receipts)
        except Exception:vals={};denom=None;months=[]
    numeric={k:v[0] for k,v in vals.items()}
    dv,debt_tags,dm=debt(numeric);cv,cash_tags,cm=cash(numeric)
    ratios={"debt_pct":pct(dv,denom),"cash_securities_pct":pct(cv,denom),"impermissible_income_pct":None}
    # SEC companyfacts does not establish total impermissible and all gross
    # interest revenue; no net-interest or missing-income zero substitution.
    status=decision(excluded,activity,*(Decimal(v) if v is not None else None for v in ratios.values()))
    row={"symbol":info["symbol"],"issuer_id":cik,"cohorts":sorted(set(info["cohorts"])),"status":status,
         "activity":activity,"activity_scan":scanrow,"sic":sic,"excluded":bool(excluded),
         "exclusion_source":"registry" if cik in ex else "sic" if excluded else None,
         "ratios":ratios,"income_unverified":True,"months":months,"month_coverage":len(months),
         "debt_method":dm,"cash_method":cm,"debt_receipts":[vals[t][1] for t in debt_tags],"cash_receipts":[vals[t][1] for t in cash_tags],
         "method":VERSION,"reference_session":session.isoformat(),"single_current_ticker":bool(one_ticker)}
    validate_row(row);return row

KEYS={"symbol","issuer_id","cohorts","status","activity","activity_scan","sic","excluded","exclusion_source","ratios","income_unverified","months","month_coverage","debt_method","cash_method","debt_receipts","cash_receipts","method","reference_session","single_current_ticker"}
def validate_row(row):
    if set(row)!=KEYS or row["method"]!=VERSION or not r.SYMBOL.fullmatch(row["symbol"]) or not re.fullmatch(r"[0-9]{10}",row["issuer_id"]) or row["status"] not in STATUSES or row["activity"] not in ("clean","match","unknown"):raise ValueError("row schema")
    if not row["cohorts"] or row["cohorts"]!=sorted(set(row["cohorts"])) or not set(row["cohorts"])<={"base212","top20"}:raise ValueError("cohort")
    cik=row["issuer_id"];session=old.day(row["reference_session"])
    if type(row["excluded"]) is not bool or type(row["single_current_ticker"]) is not bool or row["income_unverified"] is not True or row["exclusion_source"] not in (None,"registry","sic") or row["excluded"]!=(row["exclusion_source"] is not None):raise ValueError("flags")
    sic=row["sic"];scanrow=row["activity_scan"]
    if sic is not None and (set(sic)!={"code","sha256","url"} or not re.fullmatch(r"[0-9]{4}",sic["code"]) or not HEX.fullmatch(sic["sha256"]) or sic["url"]!=r.submissions_url(cik)):raise ValueError("sic")
    if scanrow is not None:
        if set(scanrow)!={"accession","context","url","sha256","method","state","old_keywords","hits","examples"} or scanrow["method"]!=VERSION or not HEX.fullmatch(scanrow["sha256"]) or scanrow["url"]!=url_for(cik,scanrow["accession"],scanrow["url"].rsplit("/",1)[-1]) or set(scanrow["context"])!={"end","filed","form"} or scanrow["context"]["form"]!="10-K" or old.day(scanrow["context"]["end"])>old.day(scanrow["context"]["filed"]) or old.day(scanrow["context"]["filed"])>session:raise ValueError("activity receipt")
        if scanrow["state"] not in ("clean","match","unknown") or bool(scanrow["hits"])!=(scanrow["state"]=="match") or len(scanrow["examples"])>8 or any(not re.fullmatch(r"[a-z -]{1,45}",v) for v in scanrow["old_keywords"]):raise ValueError("activity fields")
        for hit in scanrow["hits"]:
            if set(hit)!={"category","keyword"} or hit["category"] not in WORDS or not re.fullmatch(r"[a-z -]{2,80}",hit["keyword"]):raise ValueError("keyword")
        for e in scanrow["examples"]:
            if set(e)!={"category","keyword","excerpt"} or {"category":e["category"],"keyword":e["keyword"]} not in scanrow["hits"] or not isinstance(e["excerpt"],str) or not 0<len(e["excerpt"])<=240 or re.search(r"[\d$€£¥]",e["excerpt"]):raise ValueError("excerpt")
    code=sic["code"] if sic else None
    expected="unknown" if not scanrow or not code else "match" if code.startswith(SIC_PREFIX) or code in SIC_CODES else scanrow["state"]
    if row["activity"]!=expected:raise ValueError("activity binding")
    if row["debt_method"] not in DEBT_METHODS or row["cash_method"] not in CASH_METHODS:raise ValueError("numerator method")
    for k in ("debt_receipts","cash_receipts"):
        if not isinstance(row[k],list) or len(row[k])>3:raise ValueError("receipt census")
        for f in row[k]:validate_receipt(f,cik)
    months=row["months"]
    if type(row["month_coverage"]) is not int or row["month_coverage"]!=len(months) or not 0<=len(months)<=36 or (months and not row["single_current_ticker"]):raise ValueError("month count")
    seen=set()
    for m in months:
        if set(m)!={"month_end","share_receipt","carry_forward"} or type(m["carry_forward"]) is not bool:raise ValueError("month proof")
        d=old.day(m["month_end"]);f=m["share_receipt"];validate_receipt(f,cik)
        if f["concept"]!="dei:EntityCommonStockSharesOutstanding" or old.day(f["context"]["filed"])>=d or d.strftime("%Y-%m")>=session.strftime("%Y-%m") or m["month_end"][:7] in seen or m["carry_forward"]!=(f["context"]["end"]!=m["month_end"]):raise ValueError("month context")
        seen.add(m["month_end"][:7])
    ratios=row["ratios"]
    if set(ratios)!={"debt_pct","cash_securities_pct","impermissible_income_pct"} or ratios["impermissible_income_pct"] is not None:raise ValueError("ratio schema")
    for k,v in ratios.items():
        if v is not None and (not isinstance(v,str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",v) or not Decimal(v).is_finite() or not 0<=Decimal(v)<=100000000 or len(months)<24):raise ValueError("ratio value")
    if row["status"]!=decision(row["excluded"],row["activity"],*(Decimal(ratios[k]) if ratios[k] is not None else None for k in ("debt_pct","cash_securities_pct","impermissible_income_pct"))):raise ValueError("decision binding")
    if ratios["debt_pct"] is not None and (not row["debt_receipts"] or row["debt_method"]=="missing"):raise ValueError("debt proof")
    if ratios["cash_securities_pct"] is not None and (not row["cash_receipts"] or row["cash_method"]=="missing"):raise ValueError("cash proof")

def evaluate(infos,now,measurement=False):
    if len(infos)>232:raise ValueError("cohort size")
    session,_=r.completed_session(now-timedelta(minutes=16));deadline=monotonic()+(2600 if measurement else 650)
    raw,split,days=p.history([x["symbol"] for x in infos.values()],session,min(deadline-60,monotonic()+(600 if measurement else 180)))
    ends=month_ends(days,session)
    sec=p.Sec(os.getenv("SEC_USER_AGENT"),deadline,3*len(infos)+2)
    ex=p.registry()
    rows=[assess(sec,cik,info,session,raw,split,ends,ex) for cik,info in sorted(infos.items())]
    return rows,session.isoformat(),len(ends),sec.count

def summarize(rows):
    out={}
    for group in ("base212","top20","unique"):
        sub=[x for x in rows if group=="unique" or group in x["cohorts"]]
        counts=Counter(x["status"] for x in sub)
        out[group]={"n":len(sub),**{k:counts[k] for k in sorted(STATUSES)},"activity":dict(Counter(x["activity"] for x in sub)),
                    "income_unverified":sum(x["status"]=="TAHMİNİ UYGUN" and x["income_unverified"] for x in sub),
                    "months_at_least_24":sum(x["month_coverage"]>=24 for x in sub),
                    "debt_estimate":sum(x["ratios"]["debt_pct"] is not None for x in sub),
                    "cash_estimate":sum(x["ratios"]["cash_securities_pct"] is not None for x in sub),
                    "debt_methods":dict(Counter(x["debt_method"] for x in sub)),
                    "cash_methods":dict(Counter(x["cash_method"] for x in sub)),
                    "old_keywords":dict(Counter(k for x in sub if x["activity_scan"] for k in x["activity_scan"]["old_keywords"])),
                    "new_keywords":dict(Counter(k for x in sub if x["activity_scan"] for k in {h["keyword"] for h in x["activity_scan"]["hits"]}))}
    return out

def review_list(rows,report):
    by={x["issuer_id"]:x for x in rows};selected=[]
    for c in report["candidates"]:
        x=by.get(c["issuer_id"])
        if x and x["status"]=="TAHMİNİ UYGUN" and c["confidence"] in ("Orta","Yüksek") and c["coverage_pct"]>=60 and not c["risks"]:
            selected.append(x["issuer_id"])
            if len(selected)==5:break
    return selected

def publish(rows,session,months,calls,report,path):
    for x in rows:validate_row(x)
    counts=summarize(rows);review=review_list(rows,report)
    obj={"profile":p.PROFILE,"method":VERSION,"disclaimer":LABEL,"reference_session":session,"observed_month_ends":months,"sec_get":calls,
         "counts":counts,"review_list":review,"rows":rows}
    with path.open("x",encoding="utf-8") as out:json.dump(obj,out,ensure_ascii=False,sort_keys=True,allow_nan=False)
    return counts

def render(rows,report):
    by={x["issuer_id"]:x for x in rows}
    lines=["","## P9 — Tahmini katılım taraması",LABEL,"Komutla belirlenmiş, kalibre edilmemiş tampon: resmi eşiklerin yüzde sekseni. Gelir doğrulanmadı; AL kapısı kapalı. Aylık nokta tahmini kesin S&P uygunluğu değildir.",
           "| Şirket | Durum | Borç % | Nakit ve menkul kıymetler % | Uygunsuz gelir % | Ay kapsamı |","|---|---|---:|---:|---:|---:|"]
    def fmt(v):return "doğrulanmadı" if v is None else format(Decimal(v),".2f")
    for x in rows:
        validate_row(x)
        status=LABEL if x["status"]=="TAHMİNİ UYGUN" else x["status"]
        lines.append("| "+" | ".join([x["symbol"],status,*(fmt(x["ratios"][k]) for k in ("debt_pct","cash_securities_pct","impermissible_income_pct")),str(x["month_coverage"])])+" |")
    lines+=["","## Katılım inceleme listesi","Yalnız kullanıcı incelemesi içindir; yatırım emri veya AL onayı değildir.",
            "| Şirket | Borç % | Nakit ve menkul kıymetler % | Gelir | Makbuz |","|---|---:|---:|---|---|"]
    ids=review_list(rows,report)
    for cik in ids:
        x=by[cik];scanrow=x["activity_scan"]
        lines.append("| "+" | ".join([x["symbol"],fmt(x["ratios"]["debt_pct"]),fmt(x["ratios"]["cash_securities_pct"]),"doğrulanmadı",f"[SEC faaliyet]({scanrow['url']}); [oran makbuzları](p7-participation.json) (CIK {cik})"])+" |")
    if not ids:lines.append("Koşulları sağlayan şirket yok.")
    return "\n".join(lines)+"\n"

def infos_for(report,members,prior=None):
    out={}
    exclusions=p.registry() if prior is not None else {}
    def add(cik,symbol,group):
        historical=group=="base212" and cik in exclusions and exclusions[cik]["symbol"]==symbol and cik not in members
        if members.get(cik)!=symbol and not historical:raise ValueError("identity")
        v=out.setdefault(cik,{"symbol":symbol,"cohorts":[]})
        if group not in v["cohorts"]:v["cohorts"].append(group)
    if prior is not None:
        for cik,info in prior.items():add(cik,info["symbol"],"base212")
        for cik in BASE_TOP:add(cik,members[cik],"base212")
        if len(out)!=212:raise ValueError("baseline cohort")
    for x in report["candidates"]:add(x["issuer_id"],x["symbol"],"top20")
    return out

def main():
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/p9-estimated-screen"):return 1
    stage="source"
    try:
        from scripts.daily_research_r import latest,build,SecReader
        now=datetime.now(timezone.utc);members=r.frozen_members(now);batches=read_batches(Path("_score_ledger"),members)
        prior=json.loads(old.PRIOR.read_bytes())["companies"];union=old.union_cohorts(prior,batches[0]["rows"])
        if len(union)!=201 or batches[0]["meta"]["run_id"]!=48973411032:raise ValueError("cohort")
        data=latest(batches);reader=SecReader(os.getenv("SEC_USER_AGENT"),now);report=build(data,lambda x:reader.review(x["issuer_id"]),now)
        stage="cohort";infos=infos_for(report,members,union)
        stage="measurement";rows,session,months,calls=evaluate(infos,now,True)
        stage="publication";counts=publish(rows,session,months,calls,report,Path(os.environ["RUNNER_TEMP"])/"p9-participation.json")
        print(json.dumps({"counts":counts,"observed_month_ends":months,"sec_get":calls,"review_count":len(review_list(rows,report))},ensure_ascii=False));return 0
    except Exception:print("P9: "+stage+" validation blocked");return 1
if __name__=="__main__":raise SystemExit(main())
