"""Review selection is not a filter for monthly score outcomes."""
from decimal import Decimal

from .sec_sector_groups import exposure, ranked_for_concentration

A_RULE = ("Puan azalan; eşitlikte sembol ters alfabetik (mevcut rapor düzeni); "
          "çok düşük güven, sıralama dışı ve kesin eleme hariç; tema/kapsam kotası yok.")
A_RULE_V2 = ("Puan, gözlenen bileşen sayısı, veri kapsamı ve güven azalan; "
             "son eşitlikte sembol alfabetik artan. Çok düşük güven, sıralama dışı ve kesin eleme hariç.")
CONFIDENCE_RANK = {"very_low": 0, "low": 1, "medium": 2, "high": 3}
B_RULE = ("Arşivlenmiş Pass12 araştırma kuyruğu; P70 üstü, kapsam en az %70, "
          "orta/yüksek güven ve MPWR/SEZL risk bekletmesi, ardından manuel iş sırası. "
          "Geriye dönük olarak tema odaklı ek kıyas; tema, belgelenmiş ilk seçim filtresi değildi.")


def rankable_reviews(rows, exclusions=(), *, component_counts=None):
    excluded = {x["issuer_id"] for x in exclusions}
    eligible = [r for r in rows if r["issuer_id"] not in excluded
                and r.get("ranking_eligible") is True and r.get("confidence") != "very_low"
                and not any(x.startswith("definite_exclusion:") for x in r.get("risk_flags", ()))]
    if component_counts is None:
        return ranked_for_concentration(eligible)
    def sort_key(row):
        count = component_counts.get((row["issuer_id"], row["symbol"]))
        if type(count) is not int or not 2 <= count <= 6:
            raise ValueError("exact component count required for every rankable observation")
        return (-Decimal(str(row["score"])), -count, -Decimal(str(row["coverage_pct"])),
                -CONFIDENCE_RANK[row["confidence"]], row["symbol"])
    return sorted(eligible, key=sort_key)


def selection_a(rows, exclusions=(), *, component_counts=None):
    return rankable_reviews(rows, exclusions, component_counts=component_counts)[:20]


def selection_report(rows, exclusions, classifications, legacy, *, selected_at, legacy_selected_at, component_counts=None):
    a = selection_a(rows, exclusions, component_counts=component_counts)
    by_issuer = {r["issuer_id"]: r for r in rows}
    b = [by_issuer[r["issuer_id"]] for r in legacy
         if r["issuer_id"] in by_issuer and by_issuer[r["issuer_id"]]["symbol"] == r["symbol"]]
    indexed = {r["issuer_id"]: r for r in classifications}
    def entry(members, title, rule, at):
        details = exposure(members, indexed)
        documented = sum(bool(indexed.get(r["issuer_id"], {}).get("themes")) for r in members)
        return {"label": title, "selection_rule": rule, "selection_date": at, "selected_by": "Çırak",
                "symbols": [r["symbol"] for r in members], "sector_counts": details["sector_counts"],
                "documented_theme_count": documented, "population": len(members),
                "documented_theme_ratio": documented / len(members) if members else None}
    result = {"A": entry(a, "Puan sırası ilk 20", A_RULE if component_counts is None else A_RULE_V2, selected_at),
            "B": entry(b, "Tema odaklı inceleme kuyruğu", B_RULE, legacy_selected_at),
            "overlap": sorted({r["issuer_id"]: r["symbol"] for r in a if
                               r["issuer_id"] in {q["issuer_id"] for q in b}}.values()),
            "cohort_scope": "Puanlı evren; A ve B üyeliği kohort filtresi değildir.",
            "decision_review_priority": "A",
            "B_is_secondary_descriptive_only": True}
    if component_counts is not None:
        old = selection_a(rows, exclusions)
        old_rank = {r["symbol"]: i for i, r in enumerate(old, 1)}
        new_rank = {r["symbol"]: i for i, r in enumerate(a, 1)}
        result["A"]["selection_version"] = "A-v2"
        result["A"]["rows"] = [dict(symbol=r["symbol"], rank=i, score=str(r["score"]),
                                    observed_components=component_counts[(r["issuer_id"], r["symbol"])],
                                    coverage_pct=str(r["coverage_pct"]), confidence=r["confidence"])
                               for i, r in enumerate(a, 1)]
        result["A_v1_comparison"] = dict(selection_version="A-v1", rule=A_RULE,
            symbols=list(old_rank), entered=[s for s in new_rank if s not in old_rank],
            exited=[s for s in old_rank if s not in new_rank],
            retained=[dict(symbol=s, old_rank=old_rank[s], new_rank=i)
                      for s, i in new_rank.items() if s in old_rank])
    return result


def restrict_review_intake(decisions, reviews, ranked):
    """Do not let B-only or mixed review rows enter the official A decision feed."""
    allowed = {r["symbol"] for r in ranked}
    good = [d for d in decisions if isinstance(d, dict) and d.get("symbol") in allowed]
    completed = []
    rejected = len(decisions) - len(good)
    for review in reviews:
        if not isinstance(review, dict) or not isinstance(review.get("decisions", []), list):
            rejected += 1
            continue
        proposed = review.get("decisions", [])
        if not proposed:
            continue
        symbols = {d.get("symbol") for d in proposed if isinstance(d, dict)}
        if (not all(isinstance(d, dict) for d in proposed)
                or len(symbols) != 1 or not symbols <= allowed
                or ("symbol" in review and review["symbol"] not in symbols)
                or review.get("approved") is not True or review.get("review_complete") is not True):
            rejected += len(proposed)
            continue
        completed.append(review)
    return good, completed, rejected
