"""Private diagnostics for issuer totals. Never a historical release or share-class proof."""
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sqlite3
import logging

from equity_research.providers import ProviderFailure
from scripts.daily_research_r import validate_filing
from scripts.iex6_observation import record_verified
from scripts.iex6_parity import FIELDS, exact_fields


def private_dir():
    return Path.home() / ".atlas-sec-shadow"


def observe(response, row, session, facts):
    try:
        cik = row["cik"]
        net = facts["net_income"]
        accession, filed = net["filing_accession"], net["filed_on"]
        start, end = net["period_start"], net["period_end"]
        matches = [f for f in row["filings"] if f["accession"] == accession]
        if len(matches) != 1 or filed >= session or response.retrieved_at > datetime.now(timezone.utc):
            raise ValueError("TIME_OR_ID")
        filing = matches[0]
        validate_filing(filing, cik)
        if filing["filed"] != filed.isoformat() or filing["form"] != "10-K":
            raise ValueError("VERSION")
        values = exact_fields(response, cik, accession, filed, "10-K", start, end)
        if values.keys() != FIELDS.keys():
            raise ValueError("INCOMPLETE")
        for name, spec in FIELDS.items():
            if name == "equity":
                continue
            f = facts[name]
            if (f["issuer_id"], f["currency"], f["accounting_definition"],
                f["filing_accession"], f["filed_on"], f["period_start"], f["period_end"],
                f["value"]) != (cik, "USD", spec.accounting_definition, accession, filed,
                               None if spec.instant else start, end, values[name]):
                raise ValueError("MISMATCH")
        parts = [cik, accession, str(filed), str(start), str(end), "10-K", "USD"]
        for key in sorted(values):
            parts.extend((FIELDS[key].tag, format(values[key], "f")))
        digest = sha256("|".join(parts).encode()).hexdigest()
        root = private_dir()
        root.mkdir(mode=0o700, exist_ok=True)
        path = root / "observations.sqlite"
        if root.is_symlink() or root.stat().st_mode & 0o077 or path.is_symlink():
            raise ValueError("PRIVATE")
        with closing(sqlite3.connect(path, timeout=0.2)) as db:
            return record_verified(db, cik, accession, digest)
    except (KeyError, TypeError, AttributeError, ValueError, OSError, ArithmeticError,
            sqlite3.Error, ProviderFailure):
        logging.getLogger(__name__).warning("SEC_SHADOW_UNVERIFIED")
        return None
