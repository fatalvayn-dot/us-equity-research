"""N1 versioned analytical proxies, not equivalent literal accounting facts."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import re

from equity_research.fields import SPECS
from equity_research.companyfacts import SecCompanyFacts
from equity_research.providers import ProviderFailure

VERSION="sec-annual-input-map-v1"
FIELDS=("assets","liabilities","current_assets","current_liabilities","net_income",
        "operating_income","operating_cash_flow","capital_expenditure","revenue",
        "revenue_total","profit_loss","gross_profit")
# Other exact concepts are deliberately single-entry: no defensible proxy chosen.
MAP={k:(SPECS[k].tag,) for k in FIELDS}
MAP["revenue"]+=("Revenues","SalesRevenueNet")
MAP["capital_expenditure"]+=("PaymentsToAcquireProductiveAssets",)
MAP["net_income"]+=("ProfitLoss",)
EXTRA={"input_map_version","input_map_receipts"}
FLAGS=frozenset("annual_missing_"+k for k in FIELDS)
RECEIPT_KEYS={"field","concept","map_version","kind","accession","start","end","filed","source_sha256"}
ACC=re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")
HEX=re.compile(r"[a-f0-9]{64}")

def _day(v):
    if not isinstance(v,str) or date.fromisoformat(v).isoformat()!=v:raise ValueError("date")
    return date.fromisoformat(v)

def validate_receipts(receipts):
    if not isinstance(receipts,list) or len(receipts)>len(FIELDS):raise ValueError("map receipt count")
    seen=set()
    for x in receipts:
        if not isinstance(x,dict) or set(x)!=RECEIPT_KEYS or x["field"] not in MAP or x["field"] in seen:
            raise ValueError("map receipt schema")
        seen.add(x["field"])
        if (x["map_version"]!=VERSION or x["kind"]!="alternative_concept" or
            x["concept"] not in {"us-gaap:"+a for a in MAP[x["field"]][1:]} or
            not isinstance(x["accession"],str) or not ACC.fullmatch(x["accession"]) or
            not isinstance(x["source_sha256"],str) or not HEX.fullmatch(x["source_sha256"])):
            raise ValueError("map receipt binding")
        start,end,filed=map(_day,(x["start"],x["end"],x["filed"]))
        if not 350<=(end-start).days<=380 or end>filed:raise ValueError("annual context")

def decorate(row,receipts):
    validate_receipts(receipts)
    return {**row,"input_map_version":VERSION,"input_map_receipts":receipts}

def validate_extension(row):
    if row["input_map_version"]!=VERSION:raise ValueError("map version")
    validate_receipts(row["input_map_receipts"])

def candidates(payload,tag):
    rows=payload.get("facts",{}).get("us-gaap",{}).get(tag,{}).get("units",{}).get("USD",[])
    return rows if isinstance(rows,list) else []

def available_annual(row,now):
    try:
        s,e,f=map(date.fromisoformat,(row["start"],row["end"],row["filed"]))
        if (row["form"] not in ("10-K","10-K/A") or not 350<=(e-s).days<=380 or e>f or
            datetime.combine(f+timedelta(days=1),time(5),timezone.utc)>now or
            any(row.get(k) for k in ("segment","segments","dimension","dimensions")) or
            not ACC.fullmatch(row["accn"])):
            return None
        value=row["val"]
        if type(value) not in (int,Decimal) or not Decimal(value).is_finite():return None
        return (s,e,f,row["accn"],Decimal(value))
    except (KeyError,ValueError,TypeError,ArithmeticError):return None

def exact_annual(payload,tag,start,end,now):
    rows=[x for row in candidates(payload,tag) if (x:=available_annual(row,now)) and x[:2]==(start,end)]
    if not rows:return None
    last=max(x[2] for x in rows)
    choices=[x for x in rows if x[2]==last]
    if len({x[4] for x in choices})!=1:return None
    return max(choices,key=lambda x:x[3])

def has_context(payload,tag,start,end):
    # Never use a proxy to conceal an ambiguous/invalid primary observation.
    return any(isinstance(x,dict) and x.get("start")==start.isoformat() and x.get("end")==end.isoformat()
               for x in candidates(payload,tag))

def mapped_annual(payload,field,start,end,now):
    for i,tag in enumerate(MAP[field]):
        fact=exact_annual(payload,tag,start,end,now)
        if fact is not None:return tag,fact
        if has_context(payload,tag,start,end):return None
    return None

def mapped_inputs(response,cik,symbol,now):
    from scripts.rotating_preliminary_v3 import financial_inputs
    old,peer,old_flags=financial_inputs(response,cik,symbol,now)
    if old is None:return old,peer,sorted(set(old_flags)-{"annual_fact_missing"}|FLAGS),[]
    _,payload=SecCompanyFacts._parse(response,cik)
    fields={x["query"]["field"]:x["fact"] for x in old["fields"]}
    periods={(f["period_start"],f["period_end"]) for f in fields.values() if f["period_start"] is not None}
    receipts=[];new_fields=dict(fields)
    if len(periods)==1:
        start,end=next(iter(periods))
        for field in FIELDS:
            if field in fields or len(MAP[field])==1:continue
            if has_context(payload,MAP[field][0],start,end):continue
            found=mapped_annual(payload,field,start,end,now)
            if not found:continue
            tag,(s,e,fd,acc,val)=found
            if tag==MAP[field][0]:continue
            # Actual concept definition retained; adapter explicitly marked.
            new_fields[field]={"issuer_id":cik,"value":val,"period_start":s,"period_end":e,
                               "currency":"USD","accounting_definition":"us-gaap:"+tag,
                               "filing_accession":acc,"filed_on":fd,
                               "input_kind":"alternative_concept","input_map_version":VERSION}
            receipts.append({"field":field,"concept":"us-gaap:"+tag,"map_version":VERSION,
                             "kind":"alternative_concept","accession":acc,"start":s.isoformat(),
                             "end":e.isoformat(),"filed":fd.isoformat(),
                             "source_sha256":sha256(response.body).hexdigest()})
    # Preserve legacy peer precisely. Do not derive growth across different concepts.
    # When a revenue proxy is used, only same-concept contiguous prior year is allowed.
    if "revenue" not in fields and "revenue" in new_fields:
        cur=new_fields["revenue"];tag=cur["accounting_definition"].split(":")[1]
        start,end=cur["period_start"],cur["period_end"]
        prior={(x[0],x[1]) for row in candidates(payload,tag) if (x:=available_annual(row,now))
               and 350<=(end-x[1]).days<=380 and 1<=(start-x[1]).days<=15}
        if len(prior)==1 and cur["value"]>0:
            oldrow=exact_annual(payload,tag,*next(iter(prior)),now)
            if oldrow and oldrow[4]>0:
                s,e,fd,acc,val=oldrow
                prior_fact={**cur,"value":val,"period_start":s,"period_end":e,"filed_on":fd,"filing_accession":acc}
                peer={"symbol":symbol,"status":"review_required","calculations":[{"field":"revenue",
                      "value":(cur["value"]-val)/val,"inputs":[cur,prior_fact]}]}
    company=old if not receipts else {**old,"fields":[{"query":{"field":k},"state":"collected","fact":new_fields[k]} for k in FIELDS if k in new_fields]}
    flags=sorted("annual_missing_"+k for k in FIELDS if k not in new_fields)
    validate_receipts(receipts)
    return company,peer,flags,receipts
