"""SEC evidence-only risk checks for the isolated forward v2 lane."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re

from .concept_diagnostics import Inventory

CHECKS = (
    "late_filing", "auditor_or_restatement", "going_concern", "internal_controls",
    "customer_concentration", "material_acquisition", "nonrecurring_items",
    "share_classes", "merger_or_halt", "cycle_peak",
)
RATIO_LIMIT = Decimal(".10")   # Provisional reporting threshold, not a new investment rule.
ANNUAL = frozenset(("10-K","10-K/A"))
PERIODIC = ANNUAL | {"10-Q","10-Q/A"}
MONEY = {
    "gainlossonlitigationsettlement", "litigationsettlementgainloss", "gainlossrelatedtolitigationsettlement",
    "gainonbusinessinterruptioninsurancerecovery", "insurancerecoveries",
    "gainlossondispositionofbusiness", "gainlossonsaleofbusiness",
    "restructuringandrelatedcostincurredcost", "assetimpairmentcharges",
    "goodwillimpairmentloss", "insuranceproceedsrelatedtoassetdamage",
    "gainlossonextinguishmentofdebt", "incomelossfromdiscontinuedoperationsnetoftax",
}
CONTROL = re.compile(
    r"(?<!no )\b(?:identified|had|has|have|reported|disclosed|continues to have)\b.{0,65}"
    r"\bmaterial weakness(?:es)?\b|\bmaterial weakness(?:es)?\b.{0,100}"
    r"\b(?:not (?:yet )?remediated|continued to exist|remains? unremediated|was identified|were identified)\b",
    re.I,
)
CONTROL_CLEAR = re.compile(
    r"disclosure controls and procedures (?:were|are|was) effective|"
    r"internal control over financial reporting (?:was|were|is) effective",re.I)
GOING = re.compile(r"rais(?:e|es|ed|ing) substantial doubt about (?:the |our |its )?[^.]{0,90}"
                   r"ability to continue as a going concern",re.I)
EVENT = re.compile(
    r"\b(?:completed|closed|consummated)\s+(?:(?:the|this|our|its|an?|its previously announced|the previously announced)\s+)?"
    r"(?:all[- ](?:stock|cash)\s+)?(?:acquisition|merger|transaction|business combination)\b"
    r"|\b(?:acquisition|merger)\b.{1,85}\b(?:was|were) (?:completed|consummated)\b"
    r"|\b(?:acquired all|acquired substantially all|merged with)\b",re.I)
HALT = re.compile(r"\btrading (?:in|of) [^.]{2,75}(?:was|has been) (?:halted|suspended)\b",re.I)
DATE = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)"
                  r"\s+\d{1,2},\s+20\d{2}\b",re.I)


def dated_events(text, as_of):
    start = as_of.replace(year=as_of.year-1)
    for m in EVENT.finditer(text):
        window=text[max(0,m.start()-72):m.end()+42]
        try:
            dates=[datetime.strptime(d.group(0).title(),"%B %d, %Y").date() for d in DATE.finditer(window)]
        except ValueError:
            continue
        if len(set(dates))==1 and start <= dates[0] < as_of:
            yield m, dates[0]



def checked(state, evidence=(), reason=None):
    return {"state":state,"evidence":list(evidence),"reason":reason}


def filed_record(cik, rec):
    acc = rec["accessionNumber"]
    doc = rec["primaryDocument"]
    if (not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}",acc) or
            not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*",doc) or ".." in doc):
        raise ValueError("invalid accession/document")
    return {"source":f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{doc}",
            "accession":acc,"filed_on":rec["filingDate"],"period_end":rec["reportDate"],"form":rec["form"]}


class Filing(Inventory):
    def __init__(self, body):
        super().__init__()
        self.visible, self.hidden, self.other_tags, self.text_stack = [], 0, [], []
        self.continuations = {}
        self.feed(body.decode("utf-8"))
        self.close()
        if self.conflict or self.stack or self.context is not None or self.unit is not None:
            raise ValueError("malformed iXBRL")
        self.plain = " ".join(" ".join(self.visible).split())

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if self.context is not None and tag.rsplit(":",1)[-1] in ("explicitmember","typedmember"):
            self.context.setdefault("dimensions",[]).append(dict(attrs).get("dimension",""))
            self.context.setdefault("members",[]).append("")
        if tag in ("script","style","ix:header","ix:hidden"):
            self.hidden += 1
        if tag in ("ix:nonnumeric","ix:continuation"):
            a=dict(attrs)
            item=dict(attrs=a,text=[],element=tag)
            if tag=="ix:nonnumeric":
                self.other_tags.append(item)
            elif a.get("id"):
                i=a["id"]
                self.continuations[i]=item if i not in self.continuations else None
            self.text_stack.append(item)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if self.text_stack and self.text_stack[-1]["element"]==tag:
            self.text_stack.pop()
        if tag in ("script","style","ix:header","ix:hidden"):
            self.hidden = max(0,self.hidden-1)

    def handle_data(self, data):
        super().handle_data(data)
        if self.context is not None and self.context.get("members") and not self.capture:
            # Dimension values appear as visible literals within a context.
            if ":" in data.strip() and re.fullmatch(r"[A-Za-z0-9_:.-]+",data.strip()):
                self.context["members"][-1] += data.strip()
        for item in self.text_stack:
            if data.strip():
                item["text"].append(data.strip())
        if not self.hidden and data.strip():
            self.visible.append(data)


    def text_block(self,item):
        blocks=[]; seen=set()
        for _ in range(30):
            blocks.extend(item["text"])
            nxt=item["attrs"].get("continuedat")
            if not nxt:
                return " ".join(" ".join(blocks).split())
            item=self.continuations.get(nxt)
            if item is None or nxt in seen:
                break
            seen.add(nxt)
        return ""


def key(tag):
    return tag.lower().split(":")[-1]


def context(filing, attrs, cik, end):
    c = filing.contexts.get(attrs.get("contextref"),{})
    return c if (c.get("scheme") == "http://www.sec.gov/CIK" and
        c.get("identifier","").strip().zfill(10) == cik and
        (c.get("enddate") or c.get("instant") or "").strip() == end) else {}


def checked_number(filing, fact, unit):
    a = fact["attrs"]
    u = filing.units.get(a.get("unitref"),{})
    measure = u.get("measures",[])
    if u.get("compound") or len(measure) != 1 or measure[0].strip().lower() != unit:
        return None
    value = fact["text"].strip().removesuffix("%").strip()
    if value in ("–","—","-") and key(a.get("format","")) in ("fixed-zero","zerodash"):
        value = "0"
    if (a.get("xsi:nil","").lower() in ("true","1") or a.get("continuedat") or
            fact.get("excluded") or not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?",value)):
        return None
    if a.get("format") and key(a["format"]) not in ("num-dot-decimal","numdotdecimal","fixed-zero","zerodash"):
        return None
    try:
        scale = int(a.get("scale",0))
        if not -12 <= scale <= 12 or len(value) > 50 or a.get("sign") not in (None,"-"):
            return None
        return Decimal(value.replace(",","")) * Decimal(10)**scale * (-1 if a.get("sign") == "-" else 1)
    except (InvalidOperation,ValueError):
        return None


def customer_tag(tag):
    return ("percent" in tag and
        (("customer" in tag and ("concentrat" in tag or "sale" in tag or "revenue" in tag)) or
         tag in ("concentrationriskpercentage","concentrationriskpercentage1",
                 "concentrationriskpercentage2","concentrationriskpercentageofrevenue")))


def quote(match):
    # A bounded real excerpt, not surrounding filing boilerplate.
    return " ".join(match.group(0).split()[:15])


def filed_signals(cik, rec, filing, as_of=date(2026,12,6)):
    end = rec["period_end"]
    out = {name:[] for name in ("going_concern","internal_controls","customer_concentration",
                                 "material_acquisition","nonrecurring_items","merger_or_halt","share_classes")}
    supported = set()
    controls = []
    for m in CONTROL.finditer(filing.plain):
        left = filing.plain[max(0,m.start()-34):m.start()]
        clause = m.group(0).lower()
        if re.search(r"(?:\bno|\bnot|\bif|\bmay|\bcould)\s+(?:\w+\s+){0,2}$",left,re.I) or re.search(
                r"\b(?:no|not any|any) material weakness",clause):
            continue
        controls.append(dict(rec, locator="Controls and procedures / filing text", context=quote(m)))
    if controls:
        out["internal_controls"].extend(controls[:1])
    elif CONTROL_CLEAR.search(filing.plain):
        supported.add("internal_controls")
    going = GOING.search(filing.plain)
    if going and not re.search(r"\b(?:no|not|would|could)\s+(?:\w+\s+){0,2}$",
                               filing.plain[max(0,going.start()-28):going.start()],re.I):
        out["going_concern"].append(dict(rec,locator="Going concern / filing text",context=quote(going)))
    m = HALT.search(filing.plain)
    if m:
        out["merger_or_halt"].append(dict(rec,locator="Trading halt / filing text",context=quote(m)))
    recent_context_facts = []
    # CompanyFacts intentionally omits dimensional facts. Use rendered inline
    # XBRL with exact issuer, period, namespace and unit instead.
    for f in filing.facts:
        a = f["attrs"]; name = a.get("name",""); tag = key(name)
        c = context(filing,a,cik,end)
        if not c or not filing.namespaces.get(name.split(":")[0]):
            continue
        recent_context_facts.append((f,name,tag,c))
        if customer_tag(tag):
            pct = checked_number(filing,f,"xbrli:pure")
            if pct is None:
                pct = checked_number(filing,f,"pure")
            if pct is not None and 0 <= pct <= 1:
                # Generic concentration tags may refer to suppliers or plants.
                # Require issuer-specific customer tag or a customer dimension.
                axes = " ".join(c.get("dimensions", []))
                if not (re.search(r"customer|majorcustomer",axes,re.I)
                        or "customer" in tag and "concentration" in tag):
                    continue
                if pct > RATIO_LIMIT:
                    out["customer_concentration"].append(dict(rec,tag=name,
                        context_id=a.get("contextref"),percent=str(pct*100),
                        period_start=c.get("startdate","").strip() or None,
                        context_members=c.get("members",[])))
        if tag == "entitycommonstocksharesoutstanding" and c["dimensional"]:
            dims = c.get("dimensions",[])
            if any("classofstock" in d.lower() for d in dims):
                supported.add("class_dimension_seen")
    # Text tags are event evidence; a generic accounting policy usage is not.
    for item in filing.other_tags:
        a=item["attrs"]
        name=a.get("name","");tag=key(name)
        if not context(filing,a,cik,end) or not filing.namespaces.get(name.split(":")[0]):
            continue
        block=filing.text_block(item)
        if "goingconcern" in tag and ("substantialdoubt" in tag or "disclosure" in tag):
            if GOING.search(block) and not re.search(r"\bno substantial doubt|does not raise substantial doubt",block,re.I):
                out["going_concern"].append(dict(rec,tag=name,context_id=a.get("contextref")))
        if tag in ("businesscombinationdisclosuretextblock","businesscombinationtextblock"):
            for event, day in dated_events(block,as_of):
                evidence=dict(rec,tag=name,context_id=a.get("contextref"),event_on=str(day),context=quote(event))
                out["material_acquisition"].append(evidence)
                if "merger" in event.group(0).lower():
                    out["merger_or_halt"].append(evidence)
    if re.search(r"\bno (?:single |individual )?customer (?:accounted for|represented) "
                 r"(?:more than |at least )?10\s*% (?:or more )?of (?:our |the |total )?"
                 r"(?:revenue|sales|net sales)",filing.plain,re.I):
        supported.add("customer_concentration")
    if re.search(r"\bno (?:material )?(?:substantial )?doubt (?:exists )?about [^.]{0,70}ability "
                 r"to continue as a going concern",filing.plain,re.I):
        supported.add("going_concern")
    if re.search(r"\bno material (?:nonrecurring|non-recurring|one-time) (?:items|charges|gains|losses)\b",filing.plain,re.I):
        supported.add("nonrecurring_items")
    values = {}
    for f,name,tag,c in recent_context_facts:
        # Same non-dimensional annual/quarter/YTD contexts, no duplicates.
        if c["dimensional"] or "startdate" not in c:
            continue
        if tag not in MONEY | {"netincomeloss","netincomelossavailabletocommonstockholdersbasic"}:
            continue
        v = checked_number(filing,f,"iso4217:usd")
        if v is not None:
            values.setdefault(c["startdate"].strip(),{}).setdefault(tag,set()).add(v)
    for period, entries in sorted(values.items()):
        denominator = "netincomeloss" if "netincomeloss" in entries else "netincomelossavailabletocommonstockholdersbasic"
        base = entries.get(denominator)
        item_rows = {tag:next(iter(vals)) for tag,vals in entries.items()
                     if tag in MONEY and len(vals)==1 and next(iter(vals)) != 0}
        if not item_rows or not base or len(base)!=1 or not next(iter(base)):
            continue
        denom = abs(next(iter(base)))
        # Each item is tested independently. No double-counting of a parent and child.
        for tag, value in item_rows.items():
            pct = abs(value)/denom*100
            if pct > RATIO_LIMIT*100:
                out["nonrecurring_items"].append(dict(rec,tag=tag,period_start=period,denominator_tag=denominator,
                    abs_item_to_abs_net_income_pct=str(pct.quantize(Decimal(".01")))))
    return out, supported


def classify(checks, numeric):
    if set(checks) != set(CHECKS) or any(v["state"] not in ("clear","flagged","unknown") for v in checks.values()):
        raise ValueError("risk contract incomplete")
    flagged = [k for k,v in checks.items() if v["state"]=="flagged"]
    unknown = [k for k,v in checks.items() if v["state"]=="unknown"]
    status = "bayraklı" if flagged else "kanıt eksik" if unknown else "temiz"
    return {"risk_class":status,"flags":flagged,"unknown":unknown,
            "auto_full":numeric and status=="temiz",
            "queue":"insan incelemesi" if flagged else "yeniden dene" if unknown else "sayısal kapı" if not numeric else "otomatik tam"}
