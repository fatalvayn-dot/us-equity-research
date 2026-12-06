from datetime import datetime, timezone
from decimal import Decimal

import unittest

from equity_research.forward_sector_attribution import (
    SCHEMA, at_publication, classification_index, cohort_attribution,
)


def tag(n, sector, themes, review="2027-01-04T18:00:00+00:00", effective="2026-12-04"):
    return {"issuer_id": f"{n:010d}", "sector": sector, "themes": themes,
            "reviewed_at": review, "effective_from": effective,
            "source_url": "https://www.sec.gov/example"}


def candidates(n):
    return [{"symbol": f"T{i}", "issuer_id": f"{i:010d}", "kohort_tarihi": "2027-01-04",
             "published_at_utc": "2027-01-04T23:00:00+00:00", "score": Decimal(i)}
            for i in range(1, n+1)]


class SectorAttributionTests(unittest.TestCase):
    def test_no_lookahead_classification_or_same_day_backfill(self):
        sources = {"schema": SCHEMA, "records": [tag(1, "technology", ["semiconductors"]),
                   tag(1, "future", [], review="2027-01-05T01:00:00+00:00", effective="2026-12-30"),
                   tag(2, "future", [], effective="2027-01-05")]}
        index = classification_index(sources)
        when = datetime(2027, 1, 4, 23, tzinfo=timezone.utc).isoformat()
        assert at_publication(index, "0000000001", "2027-01-04", when) == ("technology", ("semiconductors",))
        assert at_publication(index, "0000000002", "2027-01-04", when) == ("unclassified", None)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            classification_index({"schema": SCHEMA, "records": 2 * sources["records"][:1]})


    def test_demands_nonfuture_prices_and_reports_top_sets_missing_theme(self):
        sources = {"schema": SCHEMA, "records": [tag(1, "tech", None),
                   tag(3, "technology", ["semiconductors"])]}
        def never(symbol):
            raise AssertionError(f"lookahead price fetch {symbol}")
        attribution = cohort_attribution(candidates(3), 0, classification_index(sources), never,
                                         mature=False, cost=Decimal(".002"))
        assert not attribution["top_quintile_available"]
        assert attribution["top_20"]["sector_counts"] == {"tech": 1, "technology": 1, "unclassified": 1}
        assert attribution["top_20"]["theme_unknown"] == 2
        assert attribution["sector_neutral"]["equal_sector_mean_spearman"] is None
        assert attribution["semiconductor_comparisons"]["top_20"]["comparisons"]["SMH"]["status"] == "future_sessions_pending"


    def test_neutral_correlation_cannot_confuse_intersector_trends_and_uses_same_window(self):
        sources = {"schema": SCHEMA, "records": [tag(i, "tech" if i <= 3 else "health",
                   ["semiconductors", "ai"] if i <= 3 else []) for i in range(1, 7)]}
        prices = {"SPY": "0.10", "SMH": "0.40", "T1": "0.01", "T2": "0.02",
                  "T3": "0.03", "T4": "0.95", "T5": "0.94", "T6": "0.93"}
        def at(symbol):
            if symbol in prices:
                return {"status": "evaluated_shadow_only", "return_value": Decimal(prices[symbol]),
                        "entry": {"source_sha256": "a"*64}}
            return {"status": "adjusted_price_evidence_pending"}
        attribution = cohort_attribution(candidates(6), 2, classification_index(sources), at,
                                        mature=True, cost=Decimal(".002"))
        neutral = attribution["sector_neutral"]
        assert neutral["equal_sector_mean_spearman"] == "0"
        assert not neutral["observed_subset_only"]
        assert neutral["within_sector"]["tech"]["spearman"] == "1"
        assert neutral["within_sector"]["health"]["spearman"] == "-1"
        assert attribution["top_quintile"]["theme_none"] == 2
        assert attribution["top_20"]["theme_counts"] == {"ai": 3, "semiconductors": 3}
        outcomes = attribution["semiconductor_comparisons"]["top_20"]["comparisons"]
        assert Decimal(outcomes["SMH"]["excess_return"]) == Decimal("-.382")
        assert Decimal(outcomes["SPY"]["excess_return"]) == Decimal("-.082")
        assert outcomes["SOXX"]["excess_return"] is None
        assert outcomes["SOXX"]["status"] == "adjusted_price_evidence_pending"
        assert not attribution["theme_attribution_proven"]

    def test_repeat_issuers_stay_in_exposure_but_not_independent_statistics(self):
        sources = {"schema": SCHEMA, "records": [tag(i, "tech", ["semiconductors"]) for i in range(1, 5)]}
        attribution = cohort_attribution(candidates(4), 0, classification_index(sources), lambda _: {},
                                         mature=False, cost=Decimal(".002"), independent_issuers=set())
        self.assertEqual(attribution["top_20"]["sector_counts"], {"tech": 4})
        self.assertEqual(attribution["independent_statistics_population"], 0)
        top = attribution["semiconductor_comparisons"]["top_20"]
        self.assertEqual(top["descriptive_candidates"], 4)
        self.assertEqual(top["candidates"], 0)
        self.assertEqual(top["comparisons"]["SMH"]["status"], "no_independent_semiconductor_sample")
