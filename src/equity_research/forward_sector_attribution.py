"""Read-only cohort exposure and attribution with dated issuer classifications."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
import re
from urllib.parse import urlsplit

from .forward_closing import NY, utc
from .forward_weight_gate import spearman

SCHEMA = "us-forward-classifications-v1"
SEMICONDUCTOR = "semiconductors"
BENCHMARKS = ("SMH", "SOXX")
MISSING = "unclassified"


def classification_index(evidence):
    """Use a separate reviewed, versioned source; never infer sector from a ticker."""
    index = defaultdict(list)
    if evidence is None:
        return index
    if not isinstance(evidence, dict) or evidence.get("schema") != SCHEMA:
        raise ValueError("unknown forward classification schema")
    if not isinstance(evidence.get("records"), list):
        raise ValueError("classification records must be a list")
    seen = set()
    for row in evidence["records"]:
        cik, sector = row["issuer_id"], row["sector"]
        effective = date.fromisoformat(row["effective_from"])
        known = utc(row["reviewed_at"])
        source = urlsplit(row["source_url"])
        themes = row.get("themes")  # None is unknown; [] is a reviewed no-match.
        subsector = row.get("subsector", MISSING)
        token = r"[a-z][a-z0-9_-]{0,79}"
        key = cik, effective, known
        if (not isinstance(cik, str) or not re.fullmatch(r"[0-9]{10}", cik) or int(cik) < 1
                or not re.fullmatch(token, sector) or sector == MISSING
                or not isinstance(subsector, str) or not re.fullmatch(token, subsector)
                or source.scheme != "https" or not source.hostname or source.username
                or (themes is not None and (not isinstance(themes, list)
                    or any(not isinstance(t, str) or not re.fullmatch(token, t)
                           or t == MISSING for t in themes) or len(set(themes)) != len(themes)))
                or key in seen):
            raise ValueError("invalid or duplicate classification evidence")
        seen.add(key)
        index[cik].append((effective, known, sector, None if themes is None else tuple(themes), subsector))
    return index


def classification_at_publication(index, issuer, cohort, published):
    cutoff = utc(published)
    visible = [r for r in index.get(issuer, ())
               if r[0] <= date.fromisoformat(cohort) and r[1] <= cutoff
               and r[1].astimezone(NY).date() <= date.fromisoformat(cohort)]
    if not visible:
        return MISSING, None, MISSING
    ranked = max(visible, key=lambda r: (r[0], r[1]))
    return ranked[2], ranked[3], ranked[4]


def at_publication(index, issuer, cohort, published):
    return classification_at_publication(index, issuer, cohort, published)[:2]


def breakdown(rows, *, subsector_counts=None):
    sectors = Counter(s for _, s, _ in rows)
    themes = Counter(t for _, _, ts in rows for t in (ts or ()))
    unknown = sum(ts is None for _, _, ts in rows)
    no_theme = sum(ts == () for _, _, ts in rows)
    return {"population": len(rows), "sector_counts": dict(sorted(sectors.items())),
            "theme_counts": dict(sorted(themes.items())),
            "subsector_counts": dict(sorted((subsector_counts or {}).items())), "sector_unknown": sectors[MISSING],
            "theme_unknown": unknown, "theme_none": no_theme,
            "theme_counts_can_overlap": True}


def cohort_attribution(rows, top_quintile_count, index, at, *, mature, cost, independent_issuers=None, all_scored_rows=None):
    """Descriptive diagnostics; neither changes ranking nor proves skill."""
    ordered = sorted(rows, key=lambda r: (Decimal(str(r["score"])), r["symbol"]), reverse=True)
    def tag(rows):
        return [(r, *classification_at_publication(index, r["issuer_id"], r["kohort_tarihi"], r["published_at_utc"]))
                for r in rows]

    def distribution(tagged_rows):
        return breakdown([(r, sector, themes) for r, sector, themes, _ in tagged_rows],
                         subsector_counts=Counter(sub for _, _, _, sub in tagged_rows))

    tagged_full = tag(ordered)
    tagged = [(r, sector, themes) for r, sector, themes, _ in tagged_full]
    top20, topq = tagged[:20], tagged[:top_quintile_count]
    top30_count = (len(tagged_full) * 3 + 9) // 10
    all_scored = tag(all_scored_rows) if all_scored_rows is not None else tagged_full
    statistics = [(r, s, ts) for r, s, ts in tagged
                  if independent_issuers is None or r["issuer_id"] in independent_issuers]
    sectors = defaultdict(list)
    for r, s, _ in statistics:
        if s != MISSING:
            sectors[s].append(r)
    estimates, usable = {}, []
    for s, group in sorted(sectors.items()):
        returns = [at(r["symbol"]).get("return_value") for r in group] if mature else []
        available = sum(v is not None for v in returns)
        rho = (spearman([Decimal(str(r["score"])) for r in group], returns)
               if mature and len(group) >= 3 and available == len(group) else None)
        status = ("future_sessions_pending" if not mature else "small_sector_sample" if len(group) < 3
                  else "sector_price_evidence_incomplete" if available < len(group)
                  else "rank_variation_missing" if rho is None else "descriptive_only")
        estimates[s] = {"population": len(group), "priced": available,
                        "spearman": str(rho) if rho is not None else None, "status": status}
        if rho is not None:
            usable.append(rho)
    neutral = sum(usable, Decimal(0)) / len(usable) if usable else None
    sector_unknown = sum(s == MISSING for _, s, _ in statistics)

    def semi(rows):
        tagged_semis = [r for r, _, themes in rows if themes and SEMICONDUCTOR in themes]
        suitable = [r for r in tagged_semis if independent_issuers is None or r["issuer_id"] in independent_issuers]
        candidate_count = len(suitable)
        prices = ([at(r["symbol"]).get("return_value") for r in suitable] if mature else [])
        count = sum(x is not None for x in prices)
        complete = bool(prices) and count == candidate_count
        net = sum(prices, Decimal(0)) / count - cost if complete else None
        impacts = {}
        for ticker in ("SPY", *BENCHMARKS):
            mark = at(ticker) if mature and candidate_count else None
            value = mark.get("return_value") if mark else None
            matched = net is not None and value is not None
            status = ("no_independent_semiconductor_sample" if not candidate_count and tagged_semis else
                      "classification_or_candidates_missing" if not candidate_count else
                      "future_sessions_pending" if not mature else
                      "candidate_prices_incomplete" if not complete else
                      mark["status"] if not matched else "descriptive_only")
            impacts[ticker] = {"status": status, "benchmark_gross_return": str(value) if value is not None else None,
                               "excess_return": str(net - value) if matched else None,
                               "benchmark_evidence_sha256": mark.get("entry", {}).get("source_sha256") if mark else None}
        return {"candidates": candidate_count, "descriptive_candidates": len(tagged_semis), "symbols": [r["symbol"] for r in suitable],
                "priced": count, "known_theme_only": True,
                "theme_unknown": sum(t is None for _, _, t in rows),
                "equal_weight_candidate_net_return": str(net) if net is not None else None,
                "comparisons": impacts}

    return {"ranking_population": len(tagged), "independent_statistics_population": len(statistics), "top_20": distribution(tagged_full[:20]),
            "top_quintile": distribution(tagged_full[:top_quintile_count]),
            "top_30_pct": distribution(tagged_full[:top30_count]),
            "all_scored": distribution(all_scored),
            "all_scored_watch_only_available": all_scored_rows is not None,
            "top_quintile_available": top_quintile_count > 0,
            "sector_neutral": {"method": "equal_sector_mean_of_within_sector_spearman_min_3_full_price_pairs",
                               "within_sector": estimates, "included_sectors": len(usable),
                               "sector_unknown": sector_unknown,
                               "eligible_sector_count": len(sectors),
                               "observed_subset_only": not statistics or sector_unknown > 0 or len(usable) < len(sectors),
                               "equal_sector_mean_spearman": str(neutral) if neutral is not None else None},
            "semiconductor_comparisons": {"all_ranked": semi(tagged), "top_20": semi(top20),
                                          "top_quintile": semi(topq)},
            "theme_attribution_proven": False,
            "interpretation": "Tema ve sektör etkisi ayrıştırılmadan puan başarısı kanıtlanmış sayılmaz."}
