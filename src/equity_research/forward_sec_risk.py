"""SEC evidence-only risk checks for the isolated forward v2 lane."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re

from .concept_diagnostics import Inventory

CHECKS = (
    "late_filing", "auditor_or_restatement", "going_concern", "internal_controls",
    "customer_concentration", "material_acquisition", "nonrecurring_items",
    "share_classes", "trading_halt", "cycle_peak", "hard_exclusion_suspicion",
)
CRITICAL = frozenset(("late_filing", "auditor_or_restatement", "going_concern",
                      "internal_controls", "trading_halt", "hard_exclusion_suspicion"))
INFO = frozenset(CHECKS) - CRITICAL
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
    r"\b(?:not (?:yet )?remediated|continued to exist|remains? unremediated|was identified|were identified)\b"
    r"|\bmaterial weakness(?:es)?\b.{0,105}\b(?:in (?:our |the )?internal control|\bremain(?:s|ed)? outstanding)\b",
    re.I,
)
REMEDIATION = re.compile(r"\b(?:remediated|resolved|remediation (?:was |is )?(?:completed|successful)|no longer exists?)\b", re.I)
ONGOING = re.compile(r"\b(?:not (?:yet |fully )?remediated|not been (?:fully )?remediated|"
                     r"unremediated|remediation (?:is |was )?(?:ongoing|in progress)|"
                     r"working to remediate|plan(?:s|ned)? to remediate|not yet completed)\b", re.I)
CONTROL_CLEAR = re.compile(
    r"(?:disclosure controls and procedures|internal controls? over financial reporting)"
    r"(?:\s*\([^.!?]{1,130}\))?\s+(?:was|were|is|are)\b"
    r"(?:\s*,\s*(?:in design and operation|as designed and operating|as designed and implemented)\s*,"
    r"|\s+(?:designed and operating|designed and operated|designed and implemented)(?:\s+to be)?"
    r"|\s+operating)?(?:\s+at (?:the|a) reasonable assurance level)?\s+effective(?:ly)?\b",re.I)
CONTROL_SUBJECT = re.compile(r"\b(?:disclosure controls and procedures|internal controls? over financial reporting)\b",re.I)
CONTROL_ASSESSMENT = re.compile(r"\b(?:we (?:evaluated|concluded)|management (?:has )?(?:concluded|evaluated)|"
                                r"concluded that|(?:were|are|was|is) (?:not |in)?effective|adequately designed|"
                                r"reasonable assurance level|operating effectiveness)\b",re.I)
CONDITIONAL = re.compile(r"\b(?:if|hypothetically|could|may|might|would|in the event|failure to|risk that)\b",re.I)
CURRENT = re.compile(r"\b(?:currently|remains? unremediated|remain(?:s|ed)? outstanding|not been remediated|"
                     r"were not effective|was not effective|are not effective|continues? to have)\b",re.I)
RESOLVED_GOING = re.compile(r"\b(?:was |were |has been |had been )?(?:alleviated|resolved|removed|no longer exists?)\b",re.I)
GOING_TOPIC = re.compile(r"\bsubstantial doubt\b[^.!?]{0,245}\bgoing concern\b",re.I)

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


def split_clauses(plain):
    # Do not break on SEC rule references and preserve the sentence's modality.
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])|(?<=;)\s+",plain)


def control_review_evidence(rec, plain):
    # Call on the newest usable primary filing only. The existence of a
    # substantive but unparsed statement is a manual queue, not a missing file.
    for clause in split_clauses(plain):
        if (CONTROL_SUBJECT.search(clause) and CONTROL_ASSESSMENT.search(clause)
                and not CONDITIONAL.search(clause) and not CONTROL_CLEAR.search(clause)):
            return [dict(rec,locator="Controls and procedures / unparsed filing text",
                         context=" ".join(clause[max(0,CONTROL_SUBJECT.search(clause).start()-30):].split()[:23]))]
    return []


def going_evidence(rec, plain):
    """Separate scoped assertions from comparisons and conditional risk factors."""
    evidence = []
    resolved = False
    cursor = 0
    for clause in split_clauses(plain):
        offset = plain.find(clause,cursor)
        cursor = max(cursor,offset+len(clause))
        topic = GOING_TOPIC.search(clause)
        if not topic:
            continue
        if (RESOLVED_GOING.search(clause) and not re.search(
                r"\b(?:not|never|may|might|could|cannot|would)\b.{0,30}\b(?:alleviated|resolved|removed)\b",clause,re.I)):
            resolved = True
            continue
        going = GOING.search(clause)
        if going and prior_audit_scope(plain,offset,rec.get("period_end")):
            continue
        if going and not (CONDITIONAL.search(clause[:going.end()]) or re.search(
                r"\b(?:prior (?:year|period)|previously disclosed|former (?:auditor|accountant)|no substantial doubt|"
                r"(?:no|not|does not|did not)\s+(?:\w+\s+){0,2}raise[sd]?)\b",clause,re.I)):
            evidence.append(dict(rec,locator="Going concern / filing text",context=quote(going)))
    return evidence[:1], resolved


def prior_audit_scope(plain, offset, end):
    if offset<0 or not end:
        return False
    # An opinion for earlier comparative statements is present verbatim in some
    # annual filings. Identify the nearest opinion's audit date and explanatory
    # paragraph; the date of the enclosing 10-K is not that opinion's date.
    before=plain[max(0,offset-1800):offset]
    opinions=list(re.finditer(r"\bOpinion on the (?:Consolidated )?Financial Statements\b",before,re.I))
    if not opinions:
        return False
    report=before[opinions[-1].start():]
    section=re.search(r"\bExplanatory Paragraph\s*[–—:-]\s*Going Concern\b",report,re.I)
    if not section:
        return False
    dates=[datetime.strptime(m.group().title(),"%B %d, %Y").date()
           for m in DATE.finditer(report[:section.start()])]
    return bool(dates and max(dates)<date.fromisoformat(end))


def standard_gaap(name, filing):
    namespace = filing.namespaces.get(name.split(":")[0],"")
    return bool(re.fullmatch(r"https?://(?:fasb\.org|xbrl\.fasb\.org|xbrl\.us)/us-gaap(?:/.*)?",namespace,re.I))


def money_concept(cik, rec, name, filing):
    if not standard_gaap(name,filing):
        return False
    if key(name) in MONEY:
        return True
    # The ASTS primary filing labels its BB7 satellite write-off with a generic
    # GAAP contingency tag. Admit only that filing and the specific statement
    # line, not a globally interchangeable loss-contingency concept.
    return (cik=="0001780312" and rec.get("accession")=="0001193125-26-453759"
            and key(name)=="losscontingencylossinperiod"
            and re.search(r"\bloss on satellite\b|\bsatellite\b[^.!?]{0,95}\bwrite.off\b|\bwrite.off of the BB7 satellite\b",filing.plain,re.I))



def single_customer_sales(tag,c):
    axes=" ".join(c.get("dimensions",[]))
    members=" ".join(c.get("members",[]))
    exclusions=r"accounts?receivable|contractasset|creditrisk|supplier|vendor|directcustomersmember|channelpartnersmember"
    if re.search(exclusions,axes+" "+members+" "+tag,re.I):
        return False
    return bool(re.search(r"customer|majorcustomer",axes,re.I)
                or "customer" in tag and ("concentration" in tag or "revenue" in tag or "sales" in tag))


def controls_evidence(rec, plain):
    """Review weakness statements in their own sentence, not all text together."""
    clauses = split_clauses(plain)
    positives = []
    effective = any(CONTROL_CLEAR.search(clause) and not CONDITIONAL.search(clause)
                    for clause in clauses)
    past_resolution = bool(re.search(r"\b(?:we have|we successfully|management (?:has|had))\s+remediated "
                                     r"(?:the |our )?(?:previously identified |previously reported )?"
                                     r"(?:two |all )?material weakness(?:es)?\b",plain,re.I))
    for i, clause in enumerate(clauses):
        for match in CONTROL.finditer(clause):
            left = clause[max(0,match.start()-42):match.start()]
            if re.search(r"\b(?:no|not|if|may|could)\s+(?:\w+\s+){0,3}$",left,re.I) or re.search(
                    r"\b(?:no|not any|any) material weakness",match.group(0),re.I):
                continue
            # Hypothetical risks/forward-looking caveats are not reported current deficiencies.
            if CONDITIONAL.search(clause[:match.end()]) and not CURRENT.search(clause):
                continue
            if re.search(r"\b(?:prior|previous) (?:period|year)\b|\b(?:previously|historically) (?:identified|reported)\b",clause,re.I) \
                    and not (CURRENT.search(clause) or ONGOING.search(clause)):
                continue
            # Annual narratives often repeat last year's finding in a risk factor
            # and explicitly resolve it later in the controls section.
            if (effective and past_resolution and not ONGOING.search(clause)
                    and re.search(r"\bpreviously (?:identified|reported)|\bmaterial weakness(?:es)? existed during the (?:fiscal )?year|\b(?:measures|actions) to remediate "
                                  r"(?:our |the )?previously",clause,re.I)
                    and not re.search(r"\b(?:currently|continues? to have|remain(?:s|ed)? outstanding|was not effective|were not effective)\b",
                                      clause,re.I)):
                continue
            remediated = REMEDIATION.search(clause)
            following = clauses[i+1] if i+1<len(clauses) else ""
            # Adjacent sentences may resolve the same weakness only via explicit coreference.
            linked = re.search(r"\b(?:this|these|such|the (?:above|previously (?:identified|reported))) "
                               r"material weakness(?:es)?\b",following,re.I)
            context = clause
            if linked and REMEDIATION.search(following) and not ONGOING.search(following):
                remediated = True
                context += " " + following
            if (remediated and not ONGOING.search(context)
                    and not re.search(r"\b(?:additional|another|new|except|however|but)\b.{0,80}\b(?:material weakness|not|remain)",context,re.I)
                    and not re.search(r"\b(?:will|must|to be|expect(?:s|ed)? to be)\s+(?:fully )?remediated",context,re.I)):
                continue
            positives.append(dict(rec,locator="Controls and procedures / filing text",context=quote(match)))
            break
    return positives[:1], effective


def filed_signals(cik, rec, filing, as_of=date(2026,12,6)):
    end = rec["period_end"]
    out = {name:[] for name in ("going_concern","internal_controls","customer_concentration",
                                 "material_acquisition","nonrecurring_items","trading_halt","share_classes")}
    supported = set()
    controls, effective = controls_evidence(rec, filing.plain)
    if controls:
        out["internal_controls"].extend(controls)
    elif effective:
        supported.add("internal_controls")
    going, resolved = going_evidence(rec,filing.plain)
    out["going_concern"].extend(going)
    if resolved:
        supported.add("going_concern")
    m = HALT.search(filing.plain)
    if m:
        out["trading_halt"].append(dict(rec,locator="Trading halt / filing text",context=quote(m)))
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
                if not single_customer_sales(tag,c):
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
            risk,_ = going_evidence(rec,block)
            if risk and not resolved:
                out["going_concern"].append(dict(risk[0],tag=name,context_id=a.get("contextref")))
        if tag in ("businesscombinationdisclosuretextblock","businesscombinationtextblock"):
            for event, day in dated_events(block,as_of):
                evidence=dict(rec,tag=name,context_id=a.get("contextref"),event_on=str(day),context=quote(event))
                out["material_acquisition"].append(evidence)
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
        if not money_concept(cik,rec,name,filing) and tag not in {"netincomeloss","netincomelossavailabletocommonstockholdersbasic","profitloss"}:
            continue
        if tag in {"netincomeloss","netincomelossavailabletocommonstockholdersbasic","profitloss"} and not standard_gaap(name,filing):
            continue
        v = checked_number(filing,f,"iso4217:usd")
        if v is not None:
            values.setdefault(c["startdate"].strip(),{}).setdefault(tag,set()).add(v)
    for period, entries in sorted(values.items()):
        denominator = "netincomeloss" if "netincomeloss" in entries else "netincomelossavailabletocommonstockholdersbasic"
        item_rows = {tag:next(iter(vals)) for tag,vals in entries.items()
                     if tag not in {"netincomeloss","netincomelossavailabletocommonstockholdersbasic","profitloss"}
                     and len(vals)==1 and next(iter(vals)) != 0}
        # Each item is tested independently. No double-counting of a parent and child.
        for tag, value in item_rows.items():
            denominator_key = "profitloss" if tag=="losscontingencylossinperiod" else denominator
            base = entries.get(denominator_key)
            if not base or len(base)!=1 or not next(iter(base)):
                continue
            pct = abs(value)/abs(next(iter(base)))*100
            if pct > RATIO_LIMIT*100:
                out["nonrecurring_items"].append(dict(rec,tag=tag,period_start=period,denominator_tag=denominator_key,
                    abs_item_to_abs_net_income_pct=str(pct.quantize(Decimal(".01")))))
    return out, supported


def classify(checks, numeric, base_confidence="yüksek"):
    if set(checks) != set(CHECKS) or any(v["state"] not in ("clear","flagged","unknown") for v in checks.values()):
        raise ValueError("risk contract incomplete")
    levels = ("çok düşük","düşük","orta","yüksek")
    confidence = levels.index(base_confidence)
    flags = sorted(k for k,v in checks.items() if v["state"]=="flagged")
    review = sorted(k for k,v in checks.items() if v.get("manual_review") and v["state"]=="unknown")
    unknown = sorted(k for k,v in checks.items() if v["state"]=="unknown" and k not in review)
    critical = sorted(CRITICAL.intersection(flags))
    info = sorted(INFO.intersection(flags))
    missing_critical = sorted(CRITICAL.intersection(unknown))
    missing_info = sorted(INFO.intersection(unknown))
    if missing_info:
        confidence = max(0,confidence-1)  # one step total, relative to base confidence
    if info:
        confidence = min(2,confidence)
    risk_class = ("kritik bekleyen" if critical else "insan incelemesi" if review else "kanıt eksik" if unknown else
                  "bilgi bayraklı" if info else "temiz")
    auto_full = bool(numeric and not critical and not missing_critical and not review)
    return {"risk_class":risk_class,"flags":flags,"unknown":unknown,
            "critical_flags":critical,"info_flags":info,"missing_critical":missing_critical,
            "missing_info":missing_info,"manual_review":review,"auto_full":auto_full,"confidence":levels[confidence],
            "queue":("insan incelemesi" if critical or review else "kritik kanıtı yeniden dene" if missing_critical
                     else "sayısal kapı" if not numeric else "otomatik tam")}


def positive_candidate(checks, *, full_score, cyclical, normalized_valuation, participation_confirmed, human_review):
    """Necessary review gates, never an AL decision or a trading action."""
    gating = classify(checks,full_score)
    return bool(full_score and not gating["critical_flags"] and not gating["missing_critical"] and not gating["manual_review"]
                and (not cyclical or normalized_valuation) and participation_confirmed and human_review)
