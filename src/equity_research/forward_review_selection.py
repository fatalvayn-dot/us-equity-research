"""Review selection is not a filter for monthly score outcomes."""
from .sec_sector_groups import exposure, ranked_for_concentration

A_RULE = ("Puan azalan; eşitlikte sembol ters alfabetik (mevcut rapor düzeni); "
          "çok düşük güven, sıralama dışı ve kesin eleme hariç; tema/kapsam kotası yok.")
B_RULE = ("Arşivlenmiş Pass12 araştırma kuyruğu; P70 üstü, kapsam en az %70, "
          "orta/yüksek güven ve MPWR/SEZL risk bekletmesi, ardından manuel iş sırası. "
          "Geriye dönük olarak tema odaklı ek kıyas; tema, belgelenmiş ilk seçim filtresi değildi.")


def rankable_reviews(rows, exclusions=()):
    excluded = {x["issuer_id"] for x in exclusions}
    return ranked_for_concentration(
        r for r in rows if r["issuer_id"] not in excluded
        and r.get("ranking_eligible") is True
        and not any(x.startswith("definite_exclusion:") for x in r.get("risk_flags", ()))
    )


def selection_a(rows, exclusions=()):
    return rankable_reviews(rows, exclusions)[:20]


def selection_report(rows, exclusions, classifications, legacy, *, selected_at, legacy_selected_at):
    a = selection_a(rows, exclusions)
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
    return {"A": entry(a, "Puan sırası ilk 20", A_RULE, selected_at),
            "B": entry(b, "Tema odaklı inceleme kuyruğu", B_RULE, legacy_selected_at),
            "overlap": sorted({r["issuer_id"]: r["symbol"] for r in a if
                               r["issuer_id"] in {q["issuer_id"] for q in b}}.values()),
            "cohort_scope": "Puanlı evren; A ve B üyeliği kohort filtresi değildir.",
            "decision_review_priority": "A",
            "B_is_secondary_descriptive_only": True}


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
