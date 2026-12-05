"""Expand Google Finance quote-link leads; confirm identity without using SEC for discovery."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from equity_research import nasdaq, sec
from equity_research.sector_policy import BANK_CODES, INSURANCE_CODES, SIC_REFERENCE
from equity_research.transport import Response

GOOGLE = "https://www.google.com/finance/quote/"
SOURCES = {
    "nasdaqlisted": "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
    "otherlisted": "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt",
}
PAIR = r"([A-Z][A-Z0-9.\-]{0,12}):(NYSE|NASDAQ)"
QUOTE_PATH = re.compile(r"(?:\./quote/|/finance/quote/)" + PAIR)


class QuotePage(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self._in_title = False
        self.title = ""
        self.quotes = set()
        self.feed(raw.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        self._in_title |= tag == "title"
        if tag == "a":
            href = dict(attrs).get("href") or ""
            match = QUOTE_PATH.fullmatch(href)
            if match:
                self.quotes.add(match.groups())

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


# An issuer's specific primary SEC industry can support a quick exclusion.
# Broad finance/retail or suggestive alcohol codes are not conclusive.
DIRECT_BANK_INSURANCE = BANK_CODES | (INSURANCE_CODES - {"6324"}) | {"6411"}
DIRECT_ALCOHOL = frozenset({"2084", "2085", "5180", "5182"})


def _precheck(sic):
    if sic in DIRECT_BANK_INSURANCE:
        return "bank_or_insurance_policy"
    if sic in DIRECT_ALCOHOL:
        return "alcohol_activity_confirmed_by_specific_sec_sic"
    return None


def _holding_reason(company, cik, symbol, exchange):
    if (company.get("cik") != cik or symbol not in company.get("tickers", [])
            or exchange not in company.get("exchanges", [])):
        return "sec_submission_identity_mismatch"
    sic = str(company.get("sic", ""))
    if reason := _precheck(sic):
        return reason
    if sic == "6770":
        return "blank_check_company"
    if sic.startswith("67"):
        return "investment_vehicle_or_activity_review"
    if company.get("entityType") != "operating":
        return "entity_type_review"
    return None


def run(roster, leads, data, *, as_of, previous=()):
    base = roster["research"] + roster["excluded"] + roster["held_out"]
    for prior in previous:
        base = base + prior["accepted"] + prior["held_out"]
    used_symbols = {r["symbol"] for r in base}
    used_ciks = {r["issuer_id"] for r in base}
    identity = sec.parse_directory(Response(sec.DIRECTORY_URL, (data / "data/directory.json").read_bytes(), as_of))
    listings = tuple(nasdaq.parse_directory(Response(url, (data / f"data/{name}.txt").read_bytes(), as_of), name)
                     for name, url in SOURCES.items())
    by_quote = {r.ticker: r for r in identity.entries}
    by_listing = {r.listing.symbol: r for r in nasdaq.build_universe(listings, identity, as_of=as_of)}
    seed_symbols, seed_ciks = set(), set()
    accepted, held, followup = [], [], {}
    for row in leads["candidates"]:
        s, cik = row["symbol"], row["issuer_id"]
        if (not re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,12}", s) or not re.fullmatch(r"[0-9]{10}", cik)
                or not re.fullmatch(re.escape(GOOGLE + s) + r":(?:NYSE|NASDAQ)", row["discovery_url"])
                or not re.fullmatch(re.escape(GOOGLE) + PAIR + r"\?hl=en", row["linked_from"])
                or not re.fullmatch(r"[0-9a-f]{64}", row["linked_from_sha256"])
                or s in used_symbols | seed_symbols or cik in used_ciks | seed_ciks):
            raise ValueError("invalid, non-Google or duplicate lead: " + s)
        seed_symbols.add(s)
        seed_ciks.add(cik)
        iso = row["discovery_url"].rsplit(":", 1)[-1]
        listing = by_listing.get(s)
        ident = by_quote.get(s)
        base_row = dict(row, investment_approved=False, participation_status="unknown")
        gf, sd = data / f"g/{s}.html", data / f"s/{s}.json"
        reason = None
        if not ident or ident.issuer.cik != cik or (ident.exchange_label or "").upper() != iso:
            reason = "sec_directory_identity_mismatch"
        elif not listing or listing.status != nasdaq.UniverseStatus.CANDIDATE or listing.issuer_id != cik:
            reason = "listing_type_unconfirmed:" + (listing.reason if listing else "not_listed")
        elif not gf.is_file() or not sd.is_file():
            reason = "quote_or_submission_unavailable"
        if reason:
            held.append(dict(base_row, reason=reason))
            continue
        raw = gf.read_bytes()
        page = QuotePage(raw)
        metadata = json.loads(sd.read_bytes())
        reason = _holding_reason(metadata, cik, s, ident.exchange_label)
        if f"({s})" not in page.title or "Google Finance" not in page.title:
            reason = "quote_title_unconfirmed"
        if reason:
            kept = dict(base_row, reason=reason)
            if reason == _precheck(str(metadata.get("sic", ""))):
                kept.update(participation_precheck_status="confirmed_exclusion", sic=str(metadata.get("sic", "")),
                            sic_reference=SIC_REFERENCE, submission_sha256=sha256(sd.read_bytes()).hexdigest(),
                            submission_url=f"https://data.sec.gov/submissions/CIK{cik}.json")
            held.append(kept)
            continue
        accepted.append(dict(base_row, state="research_candidate_unscored", issuer_name=ident.issuer.legal_name,
                             listing_name=listing.listing.name, sic=metadata.get("sic"),
                             participation_precheck_status="unknown_deep_check_only_if_buy_candidate",
                             listing_source=listing.source_url, listing_sha256=listing.raw_sha256,
                             quote_sha256=sha256(raw).hexdigest(),
                             submission_url=f"https://data.sec.gov/submissions/CIK{cik}.json",
                             submission_sha256=sha256(sd.read_bytes()).hexdigest()))
        for ticker, exchange in sorted(page.quotes):
            dx, lx = by_quote.get(ticker), by_listing.get(ticker)
            if (dx and lx and lx.status == nasdaq.UniverseStatus.CANDIDATE
                    and lx.issuer_id == dx.issuer.cik and (dx.exchange_label or "").upper() == exchange):
                followup.setdefault(dx.issuer.cik, dict(symbol=ticker, issuer_id=dx.issuer.cik,
                    discovery_url=f"{GOOGLE}{ticker}:{exchange}", linked_from=row["discovery_url"]+"?hl=en",
                    linked_from_sha256=sha256(raw).hexdigest(), status="discovery_seed_not_screened"))
    next_leads = [r for cik, r in followup.items()
                  if cik not in used_ciks | seed_ciks and r["symbol"] not in used_symbols | seed_symbols]
    return dict(schema_version=1, as_of=as_of.isoformat(), target_milestone=500, base_active=len(roster["research"]),
                screened_count=len(seed_ciks), accepted_count=len(accepted), research_only=True,
                sec_directory_sha256=identity.sha256,
                official_listing_dates={x.name: x.created_on.isoformat() for x in listings},
                held_counts=dict(Counter(r["reason"] for r in held)), accepted=accepted, held_out=held,
                next_leads=sorted(next_leads, key=lambda r: r["symbol"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("roster", type=Path)
    p.add_argument("leads", type=Path)
    p.add_argument("data", type=Path)
    p.add_argument("--as-of", required=True, type=datetime.fromisoformat)
    p.add_argument("--previous", action="append", type=Path, default=[], help="Prior checked frontier batch")
    a = p.parse_args()
    print(json.dumps(run(json.loads(a.roster.read_bytes()), json.loads(a.leads.read_bytes()),
                         a.data, as_of=a.as_of, previous=[json.loads(x.read_bytes()) for x in a.previous]), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
