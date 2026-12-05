"""Forward research report. This module reads but does not append to a journal."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, DecimalException
from random import Random

from .forward_closing import HORIZONS, NY, PENDING_PRICE_RULE, close_for, digest, utc
from .shadow_signal_maturity import evaluate_adjusted_shadow

ROUND_TRIP = Decimal("0.002")
SAMPLES = 1000
SEED = 20261205


def average(values):
    return sum(values, Decimal(0)) / len(values)


def frozen_calendar(start, end):
    sessions = []
    if (end - start).days > 400:
        raise ValueError("evaluation window exceeds reviewed calendar limit")
    while start <= end:
        when = close_for(start)
        if when is not None:
            sessions.append({"date": start.isoformat(), "close_at": when.isoformat()})
        start += timedelta(days=1)
    return sessions


def windows(rows):
    for row in rows:
        if row["kind"] not in ("score_snapshot", "decision"):
            continue
        if row["kind"] == "score_snapshot":
            raw = row.get("horizons_sessions", row.get("horizons", row.get("horizon_sessions")))
            if tuple(raw or ()) != HORIZONS:
                raise ValueError("score snapshot must declare the reviewed horizons")
        else:
            raw = [row["horizon_sessions"]]
        if row.get("entry_rule") != PENDING_PRICE_RULE or any(type(x) is not int or x not in HORIZONS for x in raw):
            raise ValueError("unexpected forward entry rule or horizon")
        for horizon in raw:
            yield row, horizon


def measure(symbol, paid_at, calendar, horizon, market):
    try:
        values = market.get(symbol, [])
        result = evaluate_adjusted_shadow(paid_at, calendar, values, horizon)
    except (KeyError, TypeError, ValueError, DecimalException):
        return {"status": "invalid_adjusted_input"}
    if result["status"] == "evaluated_shadow_only":
        if result["entry"].get("currency") != "USD":
            return {"status": "unmatched_market_currency"}
        result["return_value"] = Decimal(result["return"])
    return result


def target_result(row, measured, calendar, bars):
    """Compare an original USD target in the adjustment vintage of the price evidence.

    Requires raw close on the target's quote date and adjusted intraday bounds
    after the executable entry close. No entry-day high/low before purchase.
    """
    if row["kind"] != "decision":
        return {"status": "not_applicable"}
    try:
        selected = {bar["date"]: bar for bar in bars}
        base = selected[row["price_session"]]
        entry, exit_ = measured["entry"], measured["exit"]
        source = tuple(entry[k] for k in ("source_sha256", "source_url", "currency", "adjustment"))
        same = lambda b: tuple(b[k] for k in ("source_sha256", "source_url", "currency", "adjustment")) == source
        if not same(base):
            return {"status": "target_vintage_pending"}
        raw, adjusted = Decimal(str(base["raw_close"])), Decimal(str(base["close"]))
        target, reference = Decimal(str(row["target_price"])), Decimal(str(row["record_price"]))
        if raw != reference or not all(x.is_finite() and x > 0 for x in (raw, adjusted, target, reference)):
            return {"status": "target_reference_pending"}
        level = target * adjusted / raw
        upward = target >= reference
        crossed = lambda x: x >= level if upward else x <= level
        if crossed(Decimal(str(entry["close"]))):
            return {"status": "touched", "adjusted_level": str(level), "first_touch": entry["date"]}
        missing = False
        for s in calendar:
            day = s["date"]
            if not entry["date"] < day <= exit_["date"]:
                continue
            bar = selected.get(day)
            if not bar or not same(bar):
                missing = True
                continue
            edge = bar.get("high" if upward else "low")
            if edge is None:
                # A verified close at or beyond the target is positive touch evidence;
                # absent intraday extremes cannot establish a negative result.
                edge = bar["close"]
                missing = True
            point = Decimal(str(edge))
            if not point.is_finite() or point <= 0:
                return {"status": "target_price_evidence_pending"}
            if crossed(point):
                return {"status": "touched", "adjusted_level": str(level),
                        "first_verified_touch": day}
        return {"status": "target_intraday_pending" if missing else "not_touched",
                "adjusted_level": str(level)}
    except (KeyError, TypeError, ValueError, DecimalException):
        return {"status": "target_price_evidence_pending"}


def draw_benchmark(pool, size):
    """Equal-weight selection, without replacement within each of 1000 draws."""
    if size < 1 or size > len(pool):
        raise ValueError("invalid benchmark size")
    rng = Random(SEED)
    return average([average(rng.sample(pool, size)) for _ in range(SAMPLES)])


def compare(gross, spy, random):
    net, spy_net, random_net = gross - ROUND_TRIP, spy - ROUND_TRIP, random - ROUND_TRIP
    return {"gross_return": str(gross), "net_return": str(net),
            "spy_gross_return": str(spy), "spy_net_return": str(spy_net),
            "random_gross_return": str(random), "random_net_return": str(random_net),
            "excess_vs_spy": str(net - spy), "excess_vs_random": str(net - random),
            "success": net > spy and net > random}


def quintiles(rows):
    # Freeze groups by publication score before any future outcome is loaded.
    order = sorted(rows, key=lambda row: (Decimal(str(row["score"])), row["symbol"]))
    return [order[i * len(order) // 5:(i + 1) * len(order) // 5] for i in range(5)]


def report(rows, as_of, evidence=None):
    """Compute separately from decisions; never edits or produces advice."""
    as_of = utc(as_of)
    market = (evidence or {}).get("symbols", {})
    if evidence is not None and evidence.get("source_verification") != "reviewed_adjusted_bundle":
        raise ValueError("reviewed adjusted evidence required")
    events = [(r, h) for r, h in windows(rows) if utc(r["published_at_utc"]) <= as_of]
    groups, cohorts, calendars, evaluated = defaultdict(list), defaultdict(list), {}, {}
    for row, horizon in events:
        day = date.fromisoformat(row["session"])
        key = (row["session"], row["published_at_utc"], horizon)
        groups[key].append(row)
        if row["kind"] == "score_snapshot":
            cohorts[(row["session"], row["published_at_utc"], horizon)].append(row)
        if day not in calendars:
            end = min(as_of.astimezone(NY).date(), day + timedelta(days=225))
            full = frozen_calendar(day, end)
            calendars[day] = [s for s in full if utc(s["close_at"]) <= as_of]

    results, comparisons, quintile_reports = [], [], []
    for (session, published, horizon), group in sorted(groups.items()):
        calendar = calendars[date.fromisoformat(session)]
        baseline = cohorts[(session, published, horizon)]
        if len({r["symbol"] for r in baseline}) != len(baseline):
            raise ValueError("duplicate company in the same frozen score cohort")
        def at(symbol):
            key = (session, published, horizon, symbol)
            if key not in evaluated:
                evaluated[key] = (measure(symbol, published, calendar, horizon, market)
                                  if calendar else {"status": "future_sessions_pending"})
            return evaluated[key]

        spy = at("SPY")
        cohort_prices = [at(r["symbol"]) for r in sorted(baseline, key=lambda x: x["symbol"])]
        complete = bool(cohort_prices and all("return_value" in p for p in cohort_prices))
        pool = [p["return_value"] for p in cohort_prices] if complete else []
        random_single = draw_benchmark(pool, 1) if pool else None
        for row in group:
            m = at(row["symbol"])
            event = {"event_hash": row["hash"], "kind": row["kind"], "symbol": row["symbol"],
                     "session": session, "horizon_sessions": horizon, "status": m["status"]}
            if "return_value" in m:
                event.update(entry_close_at=m["entry_close_at"], exit_close_at=m["exit_close_at"],
                             gross_return=m["return"], net_return=str(m["return_value"] - ROUND_TRIP),
                             target=target_result(row, m, calendar, market.get(row["symbol"], [])))
                if "return_value" in spy:
                    event["excess_vs_spy"] = str(m["return_value"] - ROUND_TRIP - spy["return_value"])
                    event["spy_evidence_sha256"] = spy["entry"]["source_sha256"]
                if pool and "return_value" in spy:
                    event.update(compare(m["return_value"], spy["return_value"], random_single))
                if "success" not in event:
                    event["comparison_status"] = "same_session_universe_or_spy_evidence_pending"
                event["adjusted_price_source_sha256"] = m["entry"]["source_sha256"]
            results.append(event)

        decisions = [r for r in group if r["kind"] == "decision"]
        if (decisions and pool and "return_value" in spy
                and len(decisions) <= len(pool) and all("return_value" in at(r["symbol"]) for r in decisions)):
            gross = average([at(r["symbol"])["return_value"] for r in decisions])
            comparisons.append(dict(session=session, horizon_sessions=horizon, decision_size=len(decisions),
                                    cohort_size=len(pool),
                                    **compare(gross, spy["return_value"], draw_benchmark(pool, len(decisions)))))

        rankable = [r for r in baseline if r.get("confidence") != "very_low"
                    and r.get("ranking_eligible") is not False]
        if len(rankable) >= 5:
            buckets = quintiles(rankable)
            values = []
            for i, bucket in enumerate(buckets, 1):
                marks = [at(r["symbol"]) for r in bucket]
                proven = [m["return_value"] - ROUND_TRIP for m in marks if "return_value" in m]
                values.append({"quintile": i, "population": len(bucket), "evaluated": len(proven),
                               "mean_net_return": str(average(proven)) if len(proven) == len(bucket) else None})
            spread = (str(Decimal(values[-1]["mean_net_return"]) - Decimal(values[0]["mean_net_return"]))
                      if all(x["mean_net_return"] is not None for x in values) else None)
            quintile_reports.append({"session": session, "horizon_sessions": horizon, "quintiles": values,
                                      "top_minus_bottom_net_return": spread})

    priced = sum("net_return" in x for x in results)
    due = sum(x["status"] not in ("future_sessions_pending", "calendar_before_publication_missing") for x in results)
    return {"status": "market_evidence_missing" if due and not priced else
                      "nothing_matured_yet" if not due else
                      "evaluation_report_partial" if any("success" not in x for x in results
                          if x["status"] not in ("future_sessions_pending", "calendar_before_publication_missing")) else
                      "evaluation_report_ready", "evaluated_count": priced, "due_count": due, "as_of": as_of.isoformat(), "journal_head": rows[-1]["hash"] if rows else None,
            "adjusted_evidence_digest": digest(evidence) if evidence is not None else None,
            "research_only": True, "decision_weight": 0, "cost_per_round_trip": str(ROUND_TRIP),
            "benchmark_repetitions": SAMPLES, "seed": SEED,
            "success_return_basis": "costed_hypothesis_minus_gross_benchmarks",
            "matured_with_prices": priced,
            "fully_compared": sum("success" in x for x in results),
            "adjusted_source_loaded": evidence is not None, "results": results,
            "decision_portfolios": comparisons, "score_quintiles": quintile_reports}
