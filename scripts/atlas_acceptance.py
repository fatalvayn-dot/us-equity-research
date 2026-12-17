"""Atlas admission. Only validated whole sessions can enter a published chain."""
from datetime import date, timedelta
from functools import lru_cache
from math import isfinite

from equity_research.forward_closing import close_for, digest, utc
from scripts.atlas_outcomes import reconcile, scorecard
from scripts.atlas_model import HORIZONS, direction, trading, verify

# Explicit recursive field list. No quotes, provider responses or execution data.
FIELDS = set("""
id kind at rowDigest version inputs start exit predictions books decisions previous hash scores forward
h n target center direction low high eta touches alternative symbol end Temel Trend Karma
rank action coverage risk reason session rows results total pending failures query overdue chain
cik sector score scoreDay confidence fresh missing trend trendText technical shadow tape forecasts
filings review events focus source eligible warning thesis relative momentum rsi macd sma vol
high form filed accession url items name symbols net origin actual correct touch excess benchmark
drawdown_from_entry delta_error gaps card sourced eventNote evidence counterpoint question
scorecard samples calls cohorts nonoverlap right hit mae flatError spyError compared deltaMean
markets calendar supported fx blockers market region currency zone cutoff availability rejected late stale invalid duplicates accepted
feedHash retrieved unavailable businessProof business fundamentals riskNote blindSpots eventRefs aiResearch context signals newsStatus macroStatus scope topic published seen
waiting requirements sectorCoverage shareRef shareFiled partial ready observed cashPct phase sectorView metrics basisStatus ratioPct label annualEnd
""".split())


def publication_guard(obj):
    if isinstance(obj, dict):
        if set(obj) - FIELDS:
            raise ValueError("Yayım şeması dışı alan.")
        for value in obj.values():
            publication_guard(value)
    elif isinstance(obj, (tuple, list)):
        for value in obj:
            publication_guard(value)
    elif isinstance(obj, float) and not isfinite(obj):
        raise ValueError("Geçersiz sayı.")


@lru_cache(maxsize=512)
def schedule(session):
    cutoff = close_for(date.fromisoformat(session))
    if not cutoff:
        raise ValueError("Geçerli bir seans gerekli.")
    days = trading(session, max(HORIZONS)+1)
    return cutoff, days[0], {h: days[h] for h in HORIZONS}


def check_time(session, at):
    cutoff, start, ends = schedule(session)
    if not cutoff <= utc(at) < close_for(date.fromisoformat(start)):
        raise ValueError("Giriş kapanışı sonrasında veya kesimden önce kayıt yapılamaz.")
    return start, ends


def check_set(predictions, symbols, start, ends):
    expected = {(s, h) for s in symbols for h in HORIZONS}
    for p in predictions:
        key = p["symbol"], p["h"]
        if (type(p["h"]) is not int or key not in expected or p["start"] != start
                or p["end"] != ends[p["h"]] or p["direction"] != direction(p["center"])
                or p["target"] != (None if direction(p["center"]) == "Kararsız" else p["center"])):
            raise ValueError("Tahmin kimliği, yönü veya tarihi geçersiz.")
        expected.remove(key)
    if expected:
        raise ValueError(f"Eksik tahmin sayısı {len(expected)}. Seans kabul edilmedi.")


def flatten(rows, session, symbols):
    _, start, ends = schedule(session)
    if len(rows) != len(symbols) or {r["symbol"] for r in rows} != set(symbols):
        raise ValueError("Pilot sembol kümesi eksik veya yinelenmiş.")
    data = [dict(p, symbol=r["symbol"], start=start, end=ends.get(p["h"]))
            for r in rows for p in r["forecasts"]]
    check_set(data, symbols, start, ends)
    return data


def history(state, symbols):
    verify(state)
    publication_guard(state)
    days, gaps = [], []
    for event in state:
        if event["kind"] == "entry":
            origin = next((d for d in days if d["id"] == event["origin"]), None)
            if (not origin or event["start"] != origin["start"]
                    or event["symbols"] != origin["books"].get(event["name"])
                    or event["observed"] < event["start"]
                    or event["id"] != f"entry/{event['origin']}/{event['name']}"):
                raise ValueError("Sanal giriş kaydı planla uyuşmuyor.")
            continue
        if event["kind"] == "result":
            continue
        if event["kind"] != "day":
            raise ValueError("Bilinmeyen defter olayı.")
        day = event["id"]
        start, ends = check_time(day, event["at"])
        check_set(event["predictions"], symbols, start, ends)
        if event["start"] != start or event["exit"] != ends[21]:
            raise ValueError("Giriş veya çıkış tarihi tutarsız.")
        if days:
            if day <= days[-1]["id"]:
                raise ValueError("Defter tarih sırası bozuk.")
            cursor = date.fromisoformat(days[-1]["id"]) + timedelta(days=1)
            while cursor < date.fromisoformat(day):
                if close_for(cursor):
                    gaps.append(cursor.isoformat())
                cursor += timedelta(days=1)
        for basket in event["books"].values():
            if len(set(basket)) != len(basket) or len(basket) > 5 or not set(basket) <= set(symbols):
                raise ValueError("Geçersiz sanal sepet.")
        days.append(event)
    return days, gaps


def accept(report, state, symbols, session):
    days, gaps = history(state, symbols)
    publication_guard(report)
    if (not days or days[-1]["id"] != session or report["session"] != session
            or report["chain"] != state[-1]["hash"] or report["query"] is not None
            or report["overdue"] or report.get("gaps", gaps) != gaps):
        raise ValueError("Rapor ve kabul edilmiş seans uyuşmuyor.")
    pending, late, results = reconcile(state, session)
    if (late or report["pending"] != pending or report["total"] != len(results)
            or report["results"] != results[-250:]
            or ("scorecard" in report and report["scorecard"] != scorecard(results))):
        raise ValueError("Vade raporu defterle uyuşmuyor.")
    if any("waiting" in r.get("sectorView",{}) for r in report["rows"]):
        from scripts.atlas_sector import coverage
        if report.get("sectorCoverage") != coverage(report["rows"]):
            raise ValueError("Sektör kapsamı kayıtlarla uyuşmuyor.")
    current = days[-1]
    check_time(session, report["at"])
    decisions = [{k:r[k] for k in ("symbol","rank","action","coverage","risk","reason")}
                 for r in report["rows"]]
    if decisions != current["decisions"] or any(r["action"] == "AL" for r in decisions):
        raise ValueError("Karar kanıtı çelişkili veya tam teyit eksik.")
    if current["version"] != "atlas-1" and current["rowDigest"] != digest(report["rows"]):
        raise ValueError("Kaynaklı satırlar değiştirildi.")
    predictions = flatten(report["rows"], session, symbols)
    if (digest(predictions) != digest(current["predictions"])
            or report["inputs"] != current["inputs"] or report["at"] != current["at"]
            or report["version"] != current["version"]):
        raise ValueError("Rapor ilk tahmin setini yansıtmıyor.")
    return len(predictions)
