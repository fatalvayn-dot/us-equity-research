"""Four exact FY25 filing reviews for A-v2; no generic XBRL alias or zero-fill."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from .concept_diagnostics import Inventory, number
from .models import Fact, Source

START, END = date(2025, 1, 1), date(2025, 12, 31)
U = "https://www.sec.gov/Archives/edgar/data"
GAAP = "us-gaap:"
REVIEWS = {
    "RIGL": ("0001034842", "0001034842-26-000015", "reviewed_fixed_zero",
             (("f-312", "rigl:PaymentsToAcquireCapitalExpenditures", 3),)),
    "EOG": ("0000821189", "0000821189-26-000054", "reviewed_two_direct_cash_outflows",
            (("f-377", GAAP+"PaymentsToAcquireOilAndGasPropertyAndEquipment", 6),
             ("f-380", GAAP+"PaymentsToAcquireOtherPropertyPlantAndEquipment", 6))),
    "AUPH": ("0001600620", "0001600620-26-000017", "combined_ppe_and_intangibles_no_exact_ppe",
             (("f-332", GAAP+"PaymentsToAcquireOtherProductiveAssets", 3),)),
    "INCY": ("0000879169", "0000879169-26-000010", "other_productive_assets_not_ppe_scope",
             (("f-346", GAAP+"PaymentsToAcquireOtherProductiveAssets", 3),)),
}


def url(symbol):
    cik, accession, _, _ = REVIEWS[symbol]
    return f"{U}/{int(cik)}/{accession.replace('-', '')}/{symbol.lower()}-20251231.htm"


def review(symbol, response):
    cik, accession, definition, specs = REVIEWS[symbol]
    if response.url != url(symbol):
        raise ValueError("unreviewed SEC filing URL")
    p = Inventory()
    p.feed(response.body.decode("utf-8"))
    p.close()
    if p.conflict or p.stack or p.context or p.unit:
        raise ValueError("ambiguous SEC document")
    if p.namespaces.get("us-gaap") != "http://fasb.org/us-gaap/2025":
        raise ValueError("unreviewed taxonomy")
    if p.namespaces.get("iso4217") != "http://www.xbrl.org/2003/iso4217":
        raise ValueError("unreviewed currency namespace")
    if symbol == "RIGL" and p.namespaces.get("rigl") != "http://www.rigel.com/20251231":
        raise ValueError("unreviewed Rigel taxonomy")

    results = []
    for anchor, concept, scale in specs:
        facts = []
        for fact in p.facts:
            a = fact["attrs"]
            if a.get("name") != concept:
                continue
            ctx = p.contexts.get(a.get("contextref"), {})
            if (ctx.get("startdate", "").strip(), ctx.get("enddate", "").strip()) != (str(START), str(END)):
                continue
            if ctx.get("dimensional"):
                continue
            if (ctx.get("scheme") != "http://www.sec.gov/CIK"
                    or ctx.get("identifier", "").strip().zfill(10) != cik or ctx.get("instant")):
                raise ValueError("unverified consolidated annual SEC context")
            facts.append(fact)
        if len(facts) != 1 or facts[0]["attrs"].get("id") != anchor:
            raise ValueError("missing or competing exact annual source fact")
        f = facts[0]
        a = f["attrs"]
        unit = p.units.get(a.get("unitref"), {})
        if a.get("scale") != str(scale) or a.get("decimals") != str(-scale) or a.get("sign") not in (None, ""):
            raise ValueError("unreviewed precision or sign")
        if symbol == "RIGL":
            if (a.get("format") != "ixt:fixed-zero" or p.namespaces.get("ixt") !=
                    "http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"
                    or f["text"].strip() != "—" or f["excluded"] or a.get("continuedat")
                    or a.get("xsi:nil", "false") != "false" or unit.get("compound")
                    or unit.get("measures") != ["iso4217:USD"]):
                raise ValueError("zero only when explicitly transformed in this exact fact")
            value = Decimal(0)
        else:
            value = number(f, unit, p.namespaces)
        if value < 0:
            raise ValueError("unsupported cash payment sign")
        results.append(dict(anchor=anchor, concept=concept, context=a["contextref"],
                            scale=scale, format=a.get("format"), usd=str(value)))
    usable = symbol in {"RIGL", "EOG"}
    return dict(symbol=symbol, issuer_id=cik, accession=accession, source=response.url,
                source_sha256=response.sha256, definition=definition, components=results,
                period_start=str(START), period_end=str(END), usd=str(sum(Decimal(r["usd"]) for r in results)),
                eligible_as_exact_capex=usable)


def as_fact(symbol, annual, response, *, cutoff):
    result = review(symbol, response)
    if (not result["eligible_as_exact_capex"] or annual.form != "10-K"
            or annual.accession != result["accession"] or annual.report_end != END):
        raise ValueError("review not authorized for this annual fact")
    # No same-day timing inferred from a date alone.
    available = datetime.combine(annual.filed_on + timedelta(days=1), time.min,
                                 ZoneInfo("America/New_York")).astimezone(timezone.utc)
    if not available <= response.retrieved_at <= cutoff:
        raise ValueError("unverified source chronology")
    return result, Fact(result["issuer_id"], "capital_expenditure", Decimal(result["usd"]),
                       Source.SEC, START, END, "USD", "currency", response.retrieved_at, available,
                       result["definition"], response.url, annual.accession, annual.filed_on, response.sha256,
                       "+".join(row["concept"] for row in result["components"]))
