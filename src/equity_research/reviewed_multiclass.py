"""Narrow issuer/filing-specific economic-rights review; not a generic class rule."""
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


def reviewed_multiclass(cik, symbol):
    return (cik, symbol) == (CIK, SYMBOL)


def review(metadata, filing, *, as_of, ttl):
    snapshot = parse_submissions(metadata, CIK)
    if (snapshot.tickers != (SYMBOL,) or not timedelta() <= as_of - metadata.retrieved_at <= ttl
            or filing.url != FILING or filing.sha256 != FILING_SHA256
            or filing.retrieved_at > as_of or filing.retrieved_at.date() < FILED
            or as_of.date() - DISCLOSED > timedelta(days=120)):
        raise ProviderFailure(Status.INVALID_DATA)
    recent = strict_json(metadata.body)["filings"]["recent"]
    periodic = [(date.fromisoformat(end), date.fromisoformat(filed), accession)
                for end, filed, accession, form in zip(recent["reportDate"], recent["filingDate"],
                    recent["accessionNumber"], recent["form"], strict=True)
                if form in ("10-K", "10-Q", "10-K/A", "10-Q/A")
                and date.fromisoformat(filed) < as_of.date()]
    available = datetime.combine(FILED + timedelta(days=1), time(5), timezone.utc)
    if (not periodic or max(periodic) != (date(2026, 9, 30), FILED, ACCESSION)
            or any(f == "8-K" and date.fromisoformat(d) >= FILED
                   and "5.03" in {i.strip() for i in items.split(",")}
                   for f, d, items in zip(recent["form"], recent["filingDate"], recent["items"], strict=True))
            or as_of < available):
        raise ProviderFailure(Status.INVALID_DATA)
    return dict(value=Decimal(sum(CLASSES.values())), disclosed_on=DISCLOSED, available_at=available,
        decimals="INF", unit="shares", concept="dei:EntityCommonStockSharesOutstanding",
        original_filing=dict(url=filing.url, raw_sha256=filing.sha256, retrieved_at=filing.retrieved_at),
        metadata=dict(url=metadata.url, raw_sha256=metadata.sha256, retrieved_at=metadata.retrieved_at),
        share_class_counts=dict(CLASSES), common_security_scope=FLAG, scope_approved=False,
        assumption=dict(label=FLAG, price_proxy_by_class={"A": "observed", "B": "A", "F": "A"},
            rights_source=CHARTER, rights_article="IV.A.3–4",
            qualifications=["cash distributions and liquidation pari passu by default",
                "different treatment can be approved separately by each class",
                "preferred rights can be senior; voting rights and marketability are not equal"]))
