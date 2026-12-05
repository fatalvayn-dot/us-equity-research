"""Maturity projection and a report-only test for evidence of score ordering."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, DecimalException
import re
from zoneinfo import ZoneInfo

from .forward_closing import CALENDAR_SOURCE, FIRST_CLOSE_RUN, HORIZONS, NY, close_for, month_cohort_date, utc

MIN_MATURE_MONTHS = 6
SHA256 = re.compile(r"[a-f0-9]{64}")


def first_maturity_schedule():
    launch = FIRST_CLOSE_RUN.astimezone(NY).date()
    cohort = month_cohort_date(launch)
    if cohort < launch:
        cohort = month_cohort_date(launch.replace(day=28) + timedelta(days=4))
    dates = []
    cursor = cohort + timedelta(days=1)
    while len(dates) <= max(HORIZONS):
        close = close_for(cursor)
        if close is not None:
            dates.append((cursor, close))
        cursor += timedelta(days=1)
    istanbul = ZoneInfo("Europe/Istanbul")
    return {
        "mode": "calendar_projection_not_maturity_proof",
        "calendar_source": CALENDAR_SOURCE,
        "assumes_publication_after_close": True,
        "first_eligible_cohort_nyse_date": cohort.isoformat(),
        "expected_executable_entry_nyse_date": dates[0][0].isoformat(),
        "horizons": {
            str(h): {"expected_maturity_nyse_date": dates[h][0].isoformat(),
                     "expected_close_utc": dates[h][1].isoformat(),
                     "expected_close_istanbul": dates[h][1].astimezone(istanbul).isoformat()}
            for h in HORIZONS
        },
    }


def ranked(values):
    """Average ordinal ranks across ties, without breaking ties by issuer."""
    order = sorted(range(len(values)), key=values.__getitem__)
    result = [Decimal(0)] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        rank = Decimal(i + 1 + j) / 2
        for index in order[i:j]:
            result[index] = rank
        i = j
    return result


def spearman(scores, returns):
    if len(scores) != len(returns) or len(scores) < 2:
        return None
    if not all(v.is_finite() for v in scores + returns):
        return None
    def centered(values):
        ranks = ranked(values)
        mean = sum(ranks, Decimal(0)) / len(ranks)
        return [r - mean for r in ranks]
    x, y = centered(scores), centered(returns)
    numerator = sum((a * b for a, b in zip(x, y)), Decimal(0))
    denom = sum((a * a for a in x), Decimal(0)) * sum((b * b for b in y), Decimal(0))
    if not denom:
        return None
    return max(Decimal(-1), min(Decimal(1), numerator / denom.sqrt()))


def component_inputs(rows, name):
    """Only explicit point-in-time rank attribution, never inferred from total score."""
    values = []
    for row in rows:
        try:
            item = row["component_rank_scores"][name]
            value = Decimal(str(item["score"]))
            if (item["review_status"] != "verified_component_provenance"
                    or not value.is_finite() or not SHA256.fullmatch(item["source_sha256"])
                    or utc(item["observed_at_utc"]) > utc(row["published_at_utc"])):
                return None
            values.append(value)
        except (KeyError, TypeError, ValueError, DecimalException):
            return None
    return values


def calendar_mature(published_at, calendar, horizon):
    after = [s for s in calendar if utc(s["close_at"]) > utc(published_at)]
    return len(after) > horizon


def _signal_status(values):
    measured = [v for v in values if v is not None]
    positive = sum(x > 0 for x in measured)
    return {"calendar_matured_cohorts": len(values), "cohorts_with_proven_spearman": len(measured),
            "positive_cohorts": positive, "negative_cohorts": sum(x < 0 for x in measured),
            "zero_cohorts": sum(x == 0 for x in measured),
            "condition_met": len(measured) >= MIN_MATURE_MONTHS and len(measured) == len(values)
            and 2 * positive > len(values)}


def weight_report(population):
    """All independent cohort members must have same-window verified return pairs.

    population: {(horizon, cohort_date): [(snapshot, priced_outcome, is_calendar_mature), ...]}
    """
    by_horizon = defaultdict(list)
    for (horizon, date), members in sorted(population.items()):
        by_horizon[horizon].append((date, members))
    output = {}
    for horizon in HORIZONS:
        cohorts = by_horizon[horizon]
        components = sorted({name for _, members in cohorts for r, _, _ in members
                             if isinstance(r.get("component_rank_scores"), dict)
                             for name in r["component_rank_scores"] if isinstance(name, str)})
        total_measured, component_measured, findings = [], defaultdict(list), []
        for date, members in cohorts:
            rows = [r for r, _, _ in members]
            outcomes = [m for _, m, _ in members]
            matured = all(done for _, _, done in members)
            item = {"kohort_tarihi": date, "eligible_issuers": len(members), "calendar_mature": matured,
                    "paired_issuers": sum("return_value" in m for m in outcomes), "score_spearman": None,
                    "component_spearman": {}}
            findings.append(item)
            if not matured:
                item["status"] = "pending_future_sessions"
                continue
            full = (len(rows) >= 2 and item["paired_issuers"] == len(rows)
                    and len({(m["entry_close_at"], m["exit_close_at"]) for m in outcomes}) == 1)
            values = [m["return_value"] for m in outcomes] if full else []
            try:
                scores = [Decimal(str(r["score"])) for r in rows]
            except (KeyError, TypeError, ValueError, DecimalException):
                scores = []
            rho = spearman(scores, values) if full else None
            total_measured.append(rho)
            if rho is not None:
                item.update(status="proven_spearman", score_spearman=str(rho),
                            entry_close_at=outcomes[0]["entry_close_at"],
                            maturity_close_at=outcomes[0]["exit_close_at"],
                            source_sha256=sorted({m["entry"]["source_sha256"] for m in outcomes}),
                            event_hashes=sorted(r["hash"] for r in rows))
            else:
                item["status"] = "complete_comparable_pairs_or_rank_variation_missing"
            for name in components:
                comp = component_inputs(rows, name) if full else None
                comp_rho = spearman(comp, values) if comp is not None else None
                component_measured[name].append(comp_rho)
                item["component_spearman"][name] = None if comp_rho is None else str(comp_rho)
        overall = _signal_status(total_measured)
        component_evidence = {}
        for name in components:
            condition = _signal_status(component_measured[name])
            aligned_positive = sum(a is not None and b is not None and a > 0 and b > 0
                                   for a, b in zip(total_measured, component_measured[name]))
            component_evidence[name] = {
                **condition, "aligned_positive_cohorts": aligned_positive,
                "eligible_to_consider_weight_change": overall["condition_met"] and condition["condition_met"]
                and 2 * aligned_positive > len(total_measured)
            }
        output[str(horizon)] = {
            "overall_score_condition": overall, "cohorts": findings, "component_evidence": component_evidence,
            "component_weight_change_eligible": any(v["eligible_to_consider_weight_change"]
                                                     for v in component_evidence.values()),
            "component_evidence_status": "component_scores_or_provenance_missing"
                                         if not any(v["cohorts_with_proven_spearman"] for v in component_evidence.values())
                                         else "component_scores_examined",
        }
    return {"minimum_mature_monthly_cohorts": MIN_MATURE_MONTHS,
            "criterion": "all_matured_cohorts_measured_and_strict_majority_positive_by_horizon",
            "no_automatic_weight_changes": True, "decision_weight": 0, "by_horizon": output}
