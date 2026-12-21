"""Separate admission contract. No approved private IEX producer exists yet."""
from datetime import timedelta
from equity_research.forward_closing import digest, utc
from scripts.atlas_acceptance import accept, history, schedule
from scripts.atlas_cards import company_card
from scripts.daily_research_r import validate_filing
from scripts.rotating_preliminary_v3 import valuation_operand
from scripts.atlas_shadow_iex import sessions
from scripts.atlas_scale import CORE, manifest, require

SOURCE = "alpaca_iex_daily"
VERSION = "atlas-25-iex-observed-v1"

def iex_operand(sec, response, cik, symbol, session, raw, split, reference, *, source):
    """Bind the existing share proof to a previously verified raw IEX close.

    The legacy helper verifies SEC share class and split consistency against
    exactly these series, but embeds a SIP label unconditionally. Its label is
    not reused. Unproven source, mismatched raw close or SEC source fails closed.
    """
    require(source == SOURCE, "IEX_VALUATION_FEED")
    proof, error = valuation_operand(sec, response, cik, symbol, session, raw, split, reference)
    if not proof or error:
        return None, error or "valuation_unverified"
    try:
        close = raw[session.isoformat()][0]
        shares = proof["disclosed_shares"]
        if (proof["price"]["value"] == close and shares["source"] == "sec_edgar"
                and close.is_finite() and close > 0 and type(shares["value"]) is int
                and shares["value"] > 0):
            return {"price":{"value":close, "source":SOURCE}, "disclosed_shares":dict(shares)}, None
    except (AttributeError, IndexError, KeyError, TypeError, ArithmeticError):
        pass
    return None, "valuation_source_mismatch"



def validate_pair(records, target):
    """Structural verification only. Self-reported hashes never establish provenance."""
    require(len(records) == 2, "TWO_SESSIONS")
    ids = {s: row[0] for s, row in manifest().items() if s in CORE}
    previous = []
    last = None
    runs = set()
    for record in records:
        report, state, proof = record["report"], record["state"], record["proof"]
        day = proof["session"]
        close, entry, _ = schedule(day)
        require(proof["source"] == SOURCE and proof["mode"] == "observed"
                and proof["event"] == "schedule" and proof["status"] == "success"
                and proof["namespace"] == "atlas-25-iex" and proof["durable"] is True
                and proof["private"] is True and proof["authorized"] is True
                and proof["membersDigest"] == digest(ids)
                and proof["calendarDigest"] == digest(sessions(day))
                and proof["run"] not in runs and type(proof["run"]) is int and proof["run"] > 0
                and close + timedelta(minutes=16) <= utc(proof["firstSeen"])
                <= utc(proof["lastSeen"]) <= utc(report["at"])
                <= utc(record["stored"]) < utc(record["reopened"]) < schedule(entry)[0],
                "IEX_ORIGIN")
        runs.add(proof["run"])
        require(report["version"] == VERSION and not report["failures"] and not report["gaps"]
                and report["inputs"]["forward"] == digest(proof)
                and record["digest"] == record["readDigest"] == digest([report, state])
                and accept(report, state, CORE, day) == 100, "IEX_PACKAGE")
        days, gaps = history(state, CORE)
        require(not gaps and len(days) == len(runs) and days[-1]["id"] == day
                and all(d["version"] == VERSION for d in days)
                and state[:len(previous)] == previous and (not last or
                    (schedule(last["proof"]["session"])[1] == day
                     and proof["prior"] == last["digest"]
                     and utc(last["reopened"]) < utc(proof["firstSeen"])))
                and (last or proof["prior"] == "0"*64), "IEX_HISTORY")
        for row in report["rows"]:
            for filing in row["filings"]:
                validate_filing(filing, row["cik"])
            require(row["cik"] == ids[row["symbol"]] and row["sector"] == CORE[row["symbol"]]
                    and not row["shadow"] and not row["tape"] and row["technical"]
                    and row["card"] == company_card(row, day) and row["card"]["sourced"]
                    and any(f["accession"] == row["card"]["evidence"] and f["filed"] < day
                            and f["url"].startswith("https://www.sec.gov/Archives/edgar/data/"
                                                    + str(int(row["cik"])) + "/")
                            for f in row["filings"]), "SEC_CARD")
        previous, last = state, record
    require(schedule(day)[1] == target, "STALE_PAIR")
    return digest(records)


def prerequisite(records, target):
    validate_pair(records, target)
    # No pinned independent signer, authorized runner or immutable store binding.
    # Never accept an observer-provided boolean or verifier as a trust root.
    raise ValueError("IEX_PRODUCER_UNVERIFIED")
