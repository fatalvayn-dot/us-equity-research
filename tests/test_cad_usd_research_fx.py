import unittest
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from equity_research.cad_usd_research_fx import (
    BALANCE, FLOW, SPOT, CadPerUsdFx, NativeFact, native_ratio,
    native_annual_growth, quote_date_pe, translate_to_usd,
)

from equity_research.transport import Response

D = Decimal
SEC = "https://www.sec.gov/Archives/filing"
BANK = "https://www.bankofcanada.ca/rates/exchange/"
START, END = date(2025, 1, 1), date(2025, 12, 31)
PRICE = datetime(2026, 3, 16, 15, 35, tzinfo=timezone.utc)
RETRIEVAL = PRICE + timedelta(seconds=10)
FX_URL = "https://api.massive.com/v3/quotes/C:USD-CAD"
PRICE_URL = "https://api.massive.com/v3/quotes/CP"


def fact(value, concept, start=START, end=END, ccy="CAD"):
    return NativeFact(D(value), ccy, concept, start, end, SEC)


class CadUsdFxTests(unittest.TestCase):
    def test_balance_and_flow_are_tagged_and_cannot_swap(self):
        balance = CadPerUsdFx(BALANCE, D("1.3706"), None, END, BANK)
        avg = CadPerUsdFx(FLOW, D("1.3978"), START, END, BANK)
        assets = fact("13706", "assets", start=None)
        revenue = fact("13978", "revenue")
        self.assertEqual(translate_to_usd(assets, balance).value, 10000)
        self.assertEqual(translate_to_usd(revenue, avg).value, 10000)
        self.assertIs(translate_to_usd(revenue, avg).original, revenue)
        with self.assertRaises(ValueError):
            translate_to_usd(revenue, balance)
        with self.assertRaises(ValueError):
            translate_to_usd(assets, avg)

    def test_correct_annual_average_must_cover_exact_period(self):
        previous = CadPerUsdFx(FLOW, D("1.3698"), date(2024, 1, 1), date(2024, 12, 31), BANK)
        with self.assertRaises(ValueError):
            translate_to_usd(fact("1", "revenue"), previous)

    def test_ratios_and_growth_use_original_not_translated_values(self):
        avg = CadPerUsdFx(FLOW, D("1.3978"), START, END, BANK)
        current = fact("110", "revenue")
        prior = fact("100", "revenue", date(2024, 1, 1), date(2024, 12, 31))
        self.assertEqual(native_ratio(fact("55", "op_income"), current), D("0.5"))
        self.assertEqual(native_annual_growth(current, prior), D("0.1"))
        with self.assertRaises(ValueError):
            native_annual_growth(translate_to_usd(current, avg), prior)
        with self.assertRaises(ValueError):
            native_annual_growth(fact("110", "revenue", ccy="USD"), prior)
        with self.assertRaises(ValueError):
            native_ratio(fact("55", "op_income", ccy="USD"), current)

    def setUp(self):
        self.args = dict(symbol="CP", earnings_symbol="CP",
                         equity=self.tick(PRICE_URL, "sip_timestamp", PRICE, 99, 101),
                         native_eps=fact("10", "diluted_eps"),
                         eps_available_on=date(2026, 2, 26), as_of=RETRIEVAL)

    @staticmethod
    def tick(url, stamp_key, stamp, bid=1.39, ask=1.41, retrieved_at=RETRIEVAL):
        if stamp.tzinfo is None:
            ns = 0
        else:
            delta = stamp - datetime(1970, 1, 1, tzinfo=timezone.utc)
            ns = ((delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds) * 1000
        body = {"status": "OK", "results": [
            {stamp_key: ns, "bid_price": bid, "ask_price": ask}]}
        return Response(url, json.dumps(body).encode(), retrieved_at)

    def test_valuation_uses_timestamp_bound_actual_spot_and_hashes(self):
        spot = self.tick(FX_URL, "participant_timestamp", PRICE - timedelta(seconds=30))
        pe = quote_date_pe(**self.args, spot=spot)
        self.assertEqual(pe.pe, 14)
        self.assertEqual(pe.method, SPOT)
        self.assertEqual(pe.equity_at, PRICE)
        self.assertEqual(pe.fx_at, PRICE - timedelta(seconds=30))
        self.assertEqual(pe.fx_payload_sha256, spot.sha256)
        self.assertEqual(pe.equity_payload_sha256, self.args["equity"].sha256)

    def test_valuation_rejects_daily_indication_stale_and_future_rates(self):
        candidates = [
            CadPerUsdFx(BALANCE, D("1.3706"), None, END, BANK),
            self.tick(BANK, "participant_timestamp", PRICE),
            self.tick(FX_URL, "timestamp", PRICE),
            self.tick(FX_URL, "participant_timestamp", PRICE - timedelta(seconds=301)),
            self.tick(FX_URL, "participant_timestamp", PRICE + timedelta(seconds=1)),
            self.tick(FX_URL, "participant_timestamp", PRICE,
                      retrieved_at=RETRIEVAL.replace(tzinfo=None)),
        ]
        for spot in candidates:
            with self.subTest(spot=spot), self.assertRaises(ValueError):
                quote_date_pe(**self.args, spot=spot)

    def test_valuation_rejects_unreleased_and_same_day_eps(self):
        spot = self.tick(FX_URL, "participant_timestamp", PRICE)
        self.args["eps_available_on"] = PRICE.date()
        with self.assertRaises(ValueError):
            quote_date_pe(**self.args, spot=spot)

    def test_source_fails_closed(self):
        for bad in (BANK, "https://api.massive.com.example.com/v3/quotes/C:USD-CAD",
                    FX_URL + "?apiKey=avoid-publicating-credentials"):
            with self.assertRaises(ValueError):
                quote_date_pe(**self.args, spot=self.tick(bad, "participant_timestamp", PRICE))
