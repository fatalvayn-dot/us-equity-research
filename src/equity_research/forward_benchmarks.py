"""Forward research report. This module reads but does not append to a journal."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, DecimalException
from random import Random
import re

from . import forward_closing

from .forward_closing import HORIZONS, NY, PENDING_PRICE_RULE, close_for, closing_deadline, digest, utc
from .forward_universe import ENTRY_KEY, VERSION_KEY
from .shadow_signal_maturity import evaluate_adjusted_shadow
from .forward_weight_gate import calendar_mature, first_maturity_schedule, weight_report

from .cyclical_normalization import matched_spearman
from .forward_sector_attribution import classification_index, cohort_attribution

ROUND_TRIP = Decimal("0.002")
SAMPLES = 1000
SEED = 20261205
MIN_INDEPENDENT_DECISIONS = 30
CIK = re.compile(r"[0-9]{10}")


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


def cohort_date(session):
    """Freeze month on the first verified NYSE day; execution is never backdated."""
    first = session.replace(day=1)
    helper = getattr(forward_closing, "month_cohort_date", None)
    if helper:
        return helper(session)
    # The first supported month starts before the original close_for floor.
    if first == date(2026, 12, 1):
        return first
    while close_for(first) is None:
        first += timedelta(days=1)
    return first


from .forward_score_policy import KNOWN_FLAG, VERSION as SCORE_VERSION


def validated_identity(row):
    """Return canonical CIK only for a corroborated monthly intake session."""
    issuer = row.get("issuer_id")
    if not isinstance(issuer, str) or not CIK.fullmatch(issuer) or int(issuer) < 1:
        return None, "issuer_identity_missing"
    if row.get(KNOWN_FLAG) is True:
        return issuer, KNOWN_FLAG
    if row.get("kohort_geçiş_kaydı") is True or row.get(SCORE_VERSION) == "v1":
        return issuer, "score_release_transition_diagnostic_only"
    try:
        session = date.fromisoformat(row["session"])
        published = utc(row["published_at_utc"])
        observed = published.astimezone(NY).date()
        cohort = date.fromisoformat(row["kohort_tarihi"])
        updated = date.fromisoformat(row["puan_hesap_tarihi"])
        close = close_for(session)
        # Preserve legacy same-day report acceptance. Cross-date records must
        # satisfy the actual delayed publication window; never change entry time.
        if (close is None
                or (observed != session and not close < published < closing_deadline(session))
                or cohort != cohort_date(session) or cohort > session or updated > session):
            return None, "cohort_or_score_date_invalid"
        if session != cohort:
            return issuer, "outside_monthly_intake_diagnostic_only"
    except (KeyError, TypeError, ValueError):
        return None, "cohort_or_score_date_missing_or_invalid"
    version = row.get(VERSION_KEY)
    if type(version) is not int or version < 1:
        return issuer, "universe_version_missing_diagnostic_only"
    try:
        entry_date = date.fromisoformat(row[ENTRY_KEY])
        if entry_date.isoformat() != row[ENTRY_KEY] or entry_date > cohort:
            return issuer, "outside_verified_cohort_universe_diagnostic_only"
    except (KeyError, TypeError, ValueError):
        return issuer, "universe_entry_date_missing_diagnostic_only"
    return issuer, None


def first_records(events):
    """Freeze membership before reading prices; later overlaps never replace it."""
    seen, scope = set(), {}
    ordered = sorted(events, key=lambda rh: utc(rh[0]["published_at_utc"]))
    for row, horizon in ordered:
        issuer, reason = validated_identity(row)
        key = (row["hash"], horizon)
        if reason:
            scope[key] = (issuer, reason)
            continue
        if (row.get("confidence") == "very_low" or row.get("ranking_eligible") is False
                or (row["kind"] == "decision" and row.get("decision_eligible") is False)):
            scope[key] = (issuer, "watch_only")
            continue
        rank = (row["kind"], issuer, horizon)
        if rank in seen:
            scope[key] = (issuer, "issuer_repeat_diagnostic_only")
            continue
        seen.add(rank)
        scope[key] = (issuer, "independent")
    return scope


def theme_queue_diagnostic(queue, admitted, at, spy, session, published, horizon, version):
    if not queue or utc(queue["first_documented_at"]) > utc(published):
        return None
    members = {(x["issuer_id"], x["symbol"]) for x in queue["members"]}
    matching = [r for r in admitted if r["kind"] == "score_snapshot"
                and (r["issuer_id"], r["symbol"]) in members]
    if not matching:
        return None
    values = [at(r["symbol"]).get("return_value") for r in matching]
    priced = [x for x in values if x is not None]
    net = average(priced) - ROUND_TRIP if len(priced) == len(matching) else None
    spy_return = spy.get("return_value")
    return {"label": "Tema odaklı inceleme kuyruğu (B)", "session": session,
            "horizon_sessions": horizon, VERSION_KEY: version,
            "selected_at": queue["first_documented_at"], "matched_population": len(matching),
            "queue_population": len(members), "priced": len(priced),
            "net_equal_weight_return": str(net) if net is not None else None,
            "excess_vs_spy": str(net - spy_return) if net is not None and spy_return is not None else None,
            "descriptive_only": True, "counts_toward_success": False}


def report(rows, as_of, evidence=None, classifications=None, theme_queue=None, review_selection=None):
    """Compute separately from decisions; never edits or produces advice."""
    as_of = utc(as_of)
    try:
        sector_index = classification_index(classifications)
        classification_status = "loaded" if classifications is not None else "missing"
    except (ValueError, TypeError, AttributeError, KeyError):
        sector_index = classification_index(None)
        classification_status = "invalid_sidecar"
    market = (evidence or {}).get("symbols", {})
    if evidence is not None and evidence.get("source_verification") != "reviewed_adjusted_bundle":
        raise ValueError("reviewed adjusted evidence required")
    events = [(r, h) for r, h in windows(rows) if utc(r["published_at_utc"]) <= as_of]
    eligibility = first_records(events)
    groups, calendars, evaluated = defaultdict(list), {}, {}
    for row, horizon in events:
        day = date.fromisoformat(row["session"])
        version = row.get(VERSION_KEY)
        version = version if type(version) is int and version > 0 else 0
        key = (row["session"], row["published_at_utc"], horizon, version)
        groups[key].append(row)
        if day not in calendars:
            end = min(as_of.astimezone(NY).date(), day + timedelta(days=225))
            full = frozen_calendar(day, end)
            calendars[day] = [s for s in full if utc(s["close_at"]) <= as_of]

    results, comparisons, quintile_reports, attribution_reports, cycle_pair_reports = [], [], [], [], []
    theme_queue_reports = []
    weight_population = defaultdict(list)
    counts = {
        h: {k: {m: set() for m in ("eligible", "matured_priced", "fully_compared")}
            for k in ("score_snapshot", "decision")}
        for h in HORIZONS
    }
    for (session, published, horizon, version), group in sorted(groups.items()):
        calendar = calendars[date.fromisoformat(session)]
        frozen_pool = {}
        for r in sorted(group, key=lambda row: (row["symbol"], row["hash"])):
            issuer, scope = eligibility[(r["hash"], horizon)]
            if r["kind"] == "score_snapshot" and scope in ("independent", "issuer_repeat_diagnostic_only", "watch_only"):
                frozen_pool.setdefault(issuer, r)
        def at(symbol):
            key = (session, published, horizon, symbol)
            if key not in evaluated:
                evaluated[key] = (measure(symbol, published, calendar, horizon, market)
                                  if calendar else {"status": "future_sessions_pending"})
            return evaluated[key]

        spy = at("SPY")
        cohort_prices = [at(r["symbol"]) for r in frozen_pool.values()]
        complete = bool(cohort_prices and all("return_value" in p for p in cohort_prices))
        pool = [p["return_value"] for p in cohort_prices] if complete else []
        random_single = draw_benchmark(pool, 1) if pool else None
        admitted = []
        for row in group:
            issuer, category = eligibility[(row["hash"], horizon)]
            independent = category == "independent"
            measure_counts = counts[horizon][row["kind"]]
            if independent:
                admitted.append(row)
                measure_counts["eligible"].add(issuer)
            m = at(row["symbol"])
            event = {"event_hash": row["hash"], "kind": row["kind"], "symbol": row["symbol"],
                     "issuer_id": issuer, "kohort_tarihi": row.get("kohort_tarihi"),
                     "puan_hesap_tarihi": row.get("puan_hesap_tarihi"), VERSION_KEY: row.get(VERSION_KEY),
                     ENTRY_KEY: row.get(ENTRY_KEY),
                     "session": session, "horizon_sessions": horizon, "status": m["status"],
                     "independence_status": category, "admitted_to_independent_statistics": independent}
            if "return_value" in m:
                event.update(entry_close_at=m["entry_close_at"], exit_close_at=m["exit_close_at"],
                             gross_return=m["return"], net_return=str(m["return_value"] - ROUND_TRIP),
                             target=target_result(row, m, calendar, market.get(row["symbol"], [])))
                if independent:
                    measure_counts["matured_priced"].add(issuer)
                    if "return_value" in spy:
                        event["excess_vs_spy"] = str(m["return_value"] - ROUND_TRIP - spy["return_value"])
                        event["spy_evidence_sha256"] = spy["entry"]["source_sha256"]
                    if pool and "return_value" in spy:
                        event.update(compare(m["return_value"], spy["return_value"], random_single))
                        measure_counts["fully_compared"].add(issuer)
                    else:
                        event["comparison_status"] = "same_session_universe_or_spy_evidence_pending"
                event["adjusted_price_source_sha256"] = m["entry"]["source_sha256"]
            results.append(event)

        decisions = [r for r in admitted if r["kind"] == "decision"]
        if (decisions and pool and "return_value" in spy
                and len(decisions) <= len(pool) and all("return_value" in at(r["symbol"]) for r in decisions)):
            gross = average([at(r["symbol"])["return_value"] for r in decisions])
            comparisons.append(dict(session=session, kohort_tarihi=decisions[0]["kohort_tarihi"],
                                    horizon_sessions=horizon, decision_size=len(decisions),
                                    cohort_size=len(pool), **{VERSION_KEY: version},
                                    **compare(gross, spy["return_value"], draw_benchmark(pool, len(decisions)))))

        b = theme_queue_diagnostic(theme_queue, admitted, at, spy, session, published, horizon, version)
        if b:
            theme_queue_reports.append(b)
        rankable = [r for r in admitted if r["kind"] == "score_snapshot"]
        if rankable:
            mature = calendar_mature(published, calendar, horizon)
            slot = weight_population[(horizon, rankable[0]["kohort_tarihi"])]
            slot.extend((r, at(r["symbol"]), mature) for r in rankable)
            cycle_pair_reports.append({"session":session, "kohort_tarihi":rankable[0]["kohort_tarihi"],
                "horizon_sessions":horizon, VERSION_KEY:version, **matched_spearman(rankable, at, mature=mature)})
        # Descriptive sector exposure includes watch-only issuers in all-scored,
        # and separately keeps known-difference/transition records out of every price statistic.
        all_cohort_rows = dict(frozen_pool)
        for r in group:
            issuer, state = eligibility[(r["hash"], horizon)]
            if (issuer and r["kind"] == "score_snapshot" and r.get("kohort_tarihi") == session
                    and state in (KNOWN_FLAG, "score_release_transition_diagnostic_only")
                    and r.get(ENTRY_KEY, "9999-12-31") <= session):
                all_cohort_rows.setdefault(issuer, r)
        cohort_ranking = [r for r in all_cohort_rows.values()
                          if r.get("confidence") != "very_low" and r.get("ranking_eligible") is not False]
        if all_cohort_rows:
            size = len(cohort_ranking)
            representative = next(iter(all_cohort_rows.values()))
            attribution_reports.append({
                "session": session, "kohort_tarihi": representative["kohort_tarihi"],
                "horizon_sessions": horizon, VERSION_KEY: version,
                **cohort_attribution(cohort_ranking, size - 4 * size // 5 if size >= 5 else 0,
                                     sector_index, at, mature=calendar_mature(published, calendar, horizon),
                                     cost=ROUND_TRIP, independent_issuers={r["issuer_id"] for r in rankable},
                                     all_scored_rows=list(all_cohort_rows.values())),
            })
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
            quintile_reports.append({"session": session, "kohort_tarihi": rankable[0]["kohort_tarihi"],
                                     "horizon_sessions": horizon, VERSION_KEY: version, "quintiles": values,
                                     "top_minus_bottom_net_return": spread})

    priced = sum("net_return" in x for x in results)
    due = sum(x["status"] not in ("future_sessions_pending", "calendar_before_publication_missing") for x in results)
    independent_due = [x for x in results if x["admitted_to_independent_statistics"]
                       and x["status"] not in ("future_sessions_pending", "calendar_before_publication_missing")]
    effective = {
        str(h): {k: {m: len(issuers) for m, issuers in by_metric.items()}
                 for k, by_metric in by_kind.items()}
        for h, by_kind in counts.items()
    }
    decision_n = {h: c["decision"]["fully_compared"] for h, c in effective.items()}
    return {"status": "market_evidence_missing" if due and not priced else
                      "nothing_matured_yet" if not due else
                      "evaluation_report_partial" if any("success" not in x for x in independent_due) else
                      "no_independent_sample" if not independent_due else "evaluation_report_ready",
            "evaluated_count": priced, "due_count": due, "journal_head": rows[-1]["hash"] if rows else None,
            "adjusted_evidence_digest": digest(evidence) if evidence is not None else None,
            "as_of": as_of.isoformat(), "research_only": True, "decision_weight": 0,
            "cost_per_round_trip": str(ROUND_TRIP), "benchmark_repetitions": SAMPLES, "seed": SEED,
            "success_return_basis": "costed_hypothesis_minus_gross_benchmarks",
            "sample_unit": "first_eligible_record_per_CIK_kind_and_horizon_across_cohorts",
            "records_are_not_proof_of_statistical_independence": True,
            "etkin_ornek_sayisi": effective,
            "independent_decision_threshold": MIN_INDEPENDENT_DECISIONS,
            "independent_decision_threshold_scope": "individual_decision_label_research_only",
            "weight_change_gate": weight_report(weight_population),
            "first_cohort_maturity_projection": first_maturity_schedule(),
            "independent_decisions_fully_compared": decision_n,
            "independent_decision_threshold_met": {h: n >= MIN_INDEPENDENT_DECISIONS for h, n in decision_n.items()},
            "matured_with_prices": priced,
            "fully_compared": sum("success" in x for x in results),
            "adjusted_source_loaded": evidence is not None, "results": results,
            "decision_portfolios": comparisons, "score_quintiles": quintile_reports,
            "classification_evidence_digest": digest(classifications) if classifications is not None else None,
            "classification_evidence_status": classification_status,
            "cohort_sector_theme_attribution": attribution_reports,
            "paired_cyclical_score_comparison": cycle_pair_reports,
            "review_selection_A_B": review_selection,
            "secondary_theme_queue_B_comparison": theme_queue_reports,
            "theme_attribution_proven": False}
