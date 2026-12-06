"""Narrow issuer/filing-specific economic-rights review; not a generic class rule."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from .providers import ProviderFailure, Status
from .submissions import parse_submissions
from .transport import strict_json

CIK = "0001321655"
SYMBOL = "PLTR"
ACCESSION = "0001321655-26-000048"
FILING = "https://www.sec.gov/Archives/edgar/data/1321655/000132165526000048/pltr-20260930.htm"
FILING_SHA256 = "d2425f3c4e2ef5700e1678ae4c8a4d6acba5e9bb508580c33f57781cf0ae404f"
CHARTER = "https://investors.palantir.com/files/Certificate%20of%20Incorporation.pdf#page=5"
FLAG = "çok_sınıflı_varsayım"
# Exact iXBRL cover counts on the reviewed, hash-pinned filing. Do not carry
# them forward when a new periodic report or charter exhibit appears.
CLASSES = {"A": 2306705341, "B": 101787133, "F": 1005000}
DISCLOSED = date(2026, 10, 26)
FILED = date(2026, 11, 3)


@dataclass(frozen=True)
class ReviewedClasses:
    cik: str
    symbol: str
    accession: str
    filing: str
    filing_sha256: str
    rights_source: str
    rights_sha256: str | None
    rights_section: str
    check_charter_from: date
    counts: tuple[tuple[str, int], ...]
    observed: str
    disclosed: date
    filed: date
    end: date
    decimals: str = "INF"
    qualifications: tuple[str, ...] = (
        "preferred rights can be senior; voting rights and marketability are not equal",
    )


_SEC = "https://www.sec.gov/Archives/edgar/data/"
_REVIEWED = {
    ("0001585521", "ZM"): ReviewedClasses(
        "0001585521", "ZM", "0001585521-26-000173",
        _SEC + "1585521/000158552126000173/zm-20261031.htm",
        "229438c9b28e60c115b3120bb0a2f848585d306f9b80dee037af2843c2ce5c26",
        _SEC + "1585521/000158552126000030/zm-20260131.htm",
        "cdc545037edc37a5de3318c6c03505c80715aea2355158b932ebaf42e5440e79",
        "FY26 10-K Note 10 — Dual-Class Common Stock Structure",
        date(2026, 2, 27), (("A", 261108953), ("B", 28478437)), "A",
        date(2026, 11, 13), date(2026, 11, 24), date(2026, 10, 31),
        qualifications=("equal dividends and liquidation; 1:1 Class B conversion subject to exceptions",
                        "distinct voting and marketability; Class B concentration remains a risk"),
    ),
    ("0000872589", "REGN"): ReviewedClasses(
        "0000872589", "REGN", "0000872589-26-000034",
        _SEC + "872589/000087258926000034/regn-20260930.htm",
        "f54b55d8aa50ef3d3d76e0c1356f23cb2f6c1f3cae229dee40d30b2bc7797d55",
        _SEC + "872589/000087258925000019/regn-ex_31x06302025.htm",
        "545e1c2836e2f8d79a112a5b11a608c4659d87c1b1118fbc703449574608dd0a",
        "IV §2(a), (c), (d)",
        date(2025, 8, 1), (("Common", 101630713), ("A", 1817146)), "Common",
        date(2026, 10, 22), date(2026, 10, 30), date(2026, 9, 30), decimals="0",
        qualifications=("pari passu liquidation and identical simultaneous distributions per share",
                        "Class A converts 1:1 to listed Common, not the reverse; voting differs",
                        "preferred rights can be senior"),
    ),
    ("0001713445", "RDDT"): ReviewedClasses(
        "0001713445", "RDDT", "0001713445-26-000116",
        _SEC + "1713445/000171344526000116/rddt-20260930.htm",
        "2129408a65690a76704689a8e5497dc158c56b54363c9b41fa42ded502f2e55a",
        _SEC + "1713445/000162828024012880/exhibit31-8xk.htm",
        "640f6e6c76ad50a1acf241f7782181b7863e98acde82f937e25837525c3cd49d",
        "V.A.1, 3–4",
        date(2024, 3, 26), (("A", 146942127), ("B", 46151604), ("C", 0)), "A",
        date(2026, 10, 28), date(2026, 10, 30), date(2026, 9, 30),
        qualifications=("default economic parity; separate class approval can permit differences",
                        "C is expressly zero on the original cover; governance and voting rights differ",
                        "preferred rights can be senior; model sector scope is not approved"),
    ),
}


def _proof(cik, symbol):
    if (cik, symbol) == (CIK, SYMBOL):
        return ReviewedClasses(CIK, SYMBOL, ACCESSION, FILING, FILING_SHA256,
            CHARTER, None, "IV.A.3–4", FILED, tuple(CLASSES.items()), "A",
            DISCLOSED, FILED, date(2026, 9, 30),
            qualifications=("cash distributions and liquidation pari passu by default",
                "different treatment can be approved separately by each class",
                "preferred rights can be senior; voting rights and marketability are not equal"))
    return _REVIEWED.get((cik, symbol))


def reviewed_multiclass(cik, symbol):
    return _proof(cik, symbol) is not None


def filing_url(cik, symbol):
    reviewed = _proof(cik, symbol)
    return reviewed.filing if reviewed else None


def review(metadata, filing, *, as_of, ttl, cik=CIK, symbol=SYMBOL):
    reviewed = _proof(cik, symbol)
    if reviewed is None:
        raise ProviderFailure(Status.INVALID_DATA)
    snapshot = parse_submissions(metadata, cik)
    if (snapshot.tickers != (symbol,) or not timedelta() <= as_of - metadata.retrieved_at <= ttl
            or filing.url != reviewed.filing or filing.sha256 != reviewed.filing_sha256
            or filing.retrieved_at > as_of or filing.retrieved_at.date() < reviewed.filed
            or as_of.date() - reviewed.disclosed > timedelta(days=120)):
        raise ProviderFailure(Status.INVALID_DATA)
    recent = strict_json(metadata.body)["filings"]["recent"]
    # Conservative for the current calendar date: a same-day replacement
    # blocks rather than making the prior reviewed report silently win.
    periodic = [(date.fromisoformat(end), date.fromisoformat(filed), accession, form, doc)
                for end, filed, accession, form, doc in zip(recent["reportDate"], recent["filingDate"],
                    recent["accessionNumber"], recent["form"], recent["primaryDocument"], strict=True)
                if form in ("10-K", "10-Q", "10-K/A", "10-Q/A")
                and date.fromisoformat(filed) <= as_of.date()]
    available = datetime.combine(reviewed.filed + timedelta(days=1), time(5), timezone.utc)
    if (not periodic or max(periodic) != (reviewed.end, reviewed.filed, reviewed.accession,
                "10-Q", reviewed.filing.rsplit("/", 1)[-1])
            or any(f in {"8-K", "8-K/A"} and reviewed.check_charter_from <= date.fromisoformat(d) <= as_of.date()
                   and "5.03" in {i.strip() for i in items.split(",")}
                   for f, d, items in zip(recent["form"], recent["filingDate"], recent["items"], strict=True))
            or as_of < available):
        raise ProviderFailure(Status.INVALID_DATA)
    classes = dict(reviewed.counts)
    return dict(value=Decimal(sum(classes.values())), disclosed_on=reviewed.disclosed, available_at=available,
        decimals=reviewed.decimals, unit="shares", concept="dei:EntityCommonStockSharesOutstanding",
        original_filing=dict(url=filing.url, raw_sha256=filing.sha256, retrieved_at=filing.retrieved_at),
        metadata=dict(url=metadata.url, raw_sha256=metadata.sha256, retrieved_at=metadata.retrieved_at),
        share_class_counts=classes, common_security_scope=FLAG, scope_approved=False,
        assumption=dict(label=FLAG, price_proxy_by_class={
                name: ("observed" if name == reviewed.observed else reviewed.observed if count else "not_outstanding")
                for name, count in classes.items()},
            rights_source=reviewed.rights_source, rights_source_sha256=reviewed.rights_sha256,
            rights_article=reviewed.rights_section, qualifications=list(reviewed.qualifications)))
