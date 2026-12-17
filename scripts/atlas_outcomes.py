"""Reconcile labels before fitting the shadow correction or reporting accuracy."""
from statistics import mean
from scripts.atlas_model import COST, FLAT, HORIZONS, direction


def reconcile(state, session):
    pending = {}
    results = []
    for event in state:
        if event["kind"] == "day":
            if event["id"] > session:
                raise ValueError("İleri tarihli seans.")
            for p in event["predictions"]:
                key = f"result/{event['id']}/{p['symbol']}/{p['h']}"
                pending[key] = (event["id"], p)
        elif event["kind"] == "result":
            original = pending.pop(event["id"], None)
            if (not original or event["origin"] != original[0] or event["end"] > session
                    or any(event[k] != value for k, value in original[1].items())):
                raise ValueError("Sonuç kaydı ilk tahmine bağlanamadı.")
            actual = event["actual"]
            alt = event["alternative"]
            delta = None if alt is None else round(abs(alt-actual)-abs(event["center"]-actual), 3)
            touch = event["touch"]
            abstain = event["direction"] == FLAT
            if ((touch is not None and (abstain or type(touch) is not int or not 1 <= touch <= event["h"]))
                    or (abstain and event["correct"] is not None)
                    or (not abstain and (type(event["correct"]) is not bool or
                        event["correct"] != (direction(actual) == event["direction"])))
                    or abs(event["net"] - (actual-COST)) > .0011
                    or abs(event["excess"] - (event["net"]-event["benchmark"])) > .0011
                    or event["delta_error"] != delta):
                raise ValueError("Sonuç aritmetiği veya etiket geçersiz.")
            results.append(event)
    return len(pending), sum(p["end"] <= session for _, p in pending.values()), results


def average(values):
    return round(mean(values), 3) if values else None


def scorecard(results):
    summary = []
    for h in HORIZONS:
        cohort = [r for r in results if r["h"] == h]
        calls = [r for r in cohort if r["correct"] is not None]
        dates = sorted({(r["start"],r["end"]) for r in cohort})
        last = ""
        distinct = 0
        for start, end in dates:
            if start > last:
                distinct += 1
                last = end
        changes = [r["delta_error"] for r in cohort if r["delta_error"] is not None]
        summary.append(dict(h=h, samples=len(cohort), calls=len(calls), cohorts=len(dates),
                            nonoverlap=distinct, right=sum(r["correct"] for r in calls),
                            hit=sum(r["touch"] is not None for r in calls),
                            mae=average([abs(r["actual"]-r["center"]) for r in cohort]),
                            flatError=average([abs(r["actual"]) for r in cohort]),
                            spyError=average([abs(r["actual"]-r["benchmark"]) for r in cohort]),
                            compared=len(changes), deltaMean=average(changes)))
    return summary
