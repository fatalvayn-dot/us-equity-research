"""Build a separate forward classification sidecar from cached raw SEC submissions."""
import argparse
import datetime as dt
from hashlib import sha256
import json
from pathlib import Path
import re

from equity_research.sec_sector_groups import (
    MAP_VERSION, SEC_REFERENCE, SIC_THEMES, concentration, sector_group,
)

SCHEMA = "us-forward-classifications-v1"
# These reviewed businesses share the coarse 3674 SIC with semiconductor
# issuers, but the primary filing identifies solar module/inverter operations.
BUSINESS_OVERRIDES = {
    ("0001274494", "FSLR", "3674"): ("industrials", ["solar_photovoltaic_modules"],
        "https://www.sec.gov/Archives/edgar/data/1274494/000127449426000021/fslr-20251231.htm"),
    ("0001463101", "ENPH", "3674"): ("industrials", ["solar_power_electronics"],
        "https://www.sec.gov/Archives/edgar/data/1463101/000146310126000013/enph-20251231.htm"),
    ("0001419612", "SEDG", "3674"): ("industrials", ["solar_power_electronics"],
        "https://www.sec.gov/Archives/edgar/data/1419612/000117891326000632/zk2634374.htm"),
}


def issuer_record(row, body, prior, known):
    payload = json.loads(body)
    cik, symbol = row["issuer_id"], row["symbol"]
    sec_cik = payload.get("cik")
    if (not isinstance(cik, str) or not re.fullmatch(r"[0-9]{10}", cik) or int(cik) == 0
            or type(sec_cik) not in (int, str) or not re.fullmatch(r"[0-9]{1,10}", str(sec_cik))
            or str(sec_cik).zfill(10) != cik):
        raise ValueError("sec_cik_mismatch")
    aliases = payload.get("tickers", [])
    canonical = lambda ticker: ticker.upper().replace(".", "-")
    if (not isinstance(aliases, list) or not all(isinstance(t, str) for t in aliases)
            or canonical(symbol) not in {canonical(t) for t in aliases}):
        raise ValueError("sec_ticker_not_listed_at_cik")
    sic = payload.get("sic")
    if type(sic) not in (int, str) or not re.fullmatch(r"[0-9]{1,4}", str(sic)) or int(sic) == 0:
        raise ValueError("missing_or_invalid_sic")
    sic = str(sic).zfill(4)
    title = payload.get("sicDescription")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("missing_or_invalid_sic_description")
    result = {
        "issuer_id": cik, "symbol": symbol, "sector": sector_group(sic),
        "subsector": f"sec_sic_{sic}", "sec_sic": sic, "sec_sic_description": title.strip(),
        "effective_from": known[:10], "reviewed_at": known,
        "source_url": f"https://data.sec.gov/submissions/CIK{cik}.json",
        "source_sha256": sha256(body).hexdigest(),
        "sector_assignment_basis": MAP_VERSION,
    }
    # Keep earlier issuer business overrides only with the same exact identity
    # and current SIC and a named primary filing. Curated themes without a
    # filing link must be supported by the SIC itself.
    if prior and (prior["issuer_id"], prior["symbol"], prior["sec_sic"]) == (cik, symbol, sic):
        filing = prior.get("business_source_url", "")
        if filing.startswith(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"):
            result.update(business_source_url=filing, sector=prior["sector"],
                          sector_assignment_basis="reviewed_sec_business_filing_override")
            result.update(themes=prior["themes"], theme_status="reviewed_primary_business_filing"
                          if prior["themes"] else "reviewed_no_tracked_theme_match")
        else:
            result["themes"] = list(SIC_THEMES.get(sic, ()))
    else:
        result["themes"] = list(SIC_THEMES.get(sic, ()))
    if override := BUSINESS_OVERRIDES.get((cik, symbol, sic)):
        sector, themes, source = override
        result.update(sector=sector, themes=themes, business_source_url=source,
                      sector_assignment_basis="reviewed_sec_business_filing_override",
                      theme_status="reviewed_primary_business_filing")
    if not result.get("themes"):
        result.update(themes=[], theme_status="reviewed_no_tracked_theme_match")
    else:
        result.setdefault("theme_status", "reviewed_sec_sic_rule")
    return result


def build(score_input, prior, cache, known):
    reviewed = dt.datetime.fromisoformat(known)
    if reviewed.utcoffset() is None:
        raise ValueError("reviewed timestamp requires an explicit time zone")
    known = reviewed.astimezone(dt.timezone.utc).isoformat()
    rows = score_input["scores"]
    old = {r["issuer_id"]: r for r in prior["records"]}
    if len({r["symbol"] for r in rows}) != len(rows) or len({r["issuer_id"] for r in rows}) != len(rows):
        raise ValueError("not a unique score manifest")
    evidence, problems = {}, []
    for row in rows:
        cik = row["issuer_id"]
        if not isinstance(cik, str) or not re.fullmatch(r"[0-9]{10}", cik):
            raise ValueError("noncanonical score manifest CIK")
        f = cache / f"CIK{cik}.json"
        try:
            entry = issuer_record(row, f.read_bytes(), old.get(cik), known)
            evidence[cik] = entry
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            problems.append({"symbol": row["symbol"], "issuer_id": cik,
                             "reason": "sec_record_unavailable" if isinstance(exc, OSError) else str(exc)})
    return {
        "schema": SCHEMA, "classification_version": MAP_VERSION,
        "scope": "all scored issuers from the specified input; excludes non-issuer SPY",
        "sec_sic_source": SEC_REFERENCE,
        "theme_method": "Narrow SEC SIC rules and reviewed official filings; [] means reviewed against the limited tracked list with no match, not absence of unrelated theme exposure.",
        "records": sorted(evidence.values(), key=lambda r: r["symbol"]),
        "unclassified": problems,
        "concentration": concentration(rows, evidence, [r["symbol"] for r in prior["records"]]),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("score-input", "prior", "cache", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--reviewed-at", required=True)
    args = p.parse_args()
    if args.output.resolve() == args.score_input.resolve() or args.output.resolve() == args.prior.resolve():
        p.error("classification output must be separate from pinned inputs")
    raw = args.score_input.read_bytes()
    result = build(json.loads(raw), json.loads(args.prior.read_bytes()), args.cache, args.reviewed_at)
    result["score_input_sha256"] = sha256(raw).hexdigest()
    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
