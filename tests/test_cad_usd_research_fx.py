import unittest
from datetime import date
from decimal import Decimal
from equity_research.cad_usd_research_fx import (
    BALANCE, FLOW, SPOT, CadPerUsdFx, NativeFact, native_ratio,
    native_annual_growth, quote_date_pe, translate_to_usd,
)

D = Decimal
SEC = "https://www.sec.gov/Archives/filing"
BANK = "https://www.bankofcanada.ca/rates/exchange/"
START, END = date(2025, 1, 1), date(2025, 12, 31)
PRICE = date(2026, 3, 16)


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

    def test_valuation_spot_is_exact_quote_date_and_not_an_average(self):
        eps = fact("10", "diluted_eps")
        args = dict(symbol="CP", earnings_symbol="CP", price_usd=D(100),
                    price_date=PRICE, price_source="https://www.nyse.com/quote/XNYS:CP",
                    native_eps=eps, eps_available_on=date(2026, 2, 26))
        self.assertEqual(quote_date_pe(**args, spot=CadPerUsdFx(SPOT, D("1.4"), None, PRICE, BANK)), 14)
        for invalid in (
            CadPerUsdFx(SPOT, D("1.4"), None, date(2026, 3, 13), BANK),
            CadPerUsdFx(FLOW, D("1.3978"), START, END, BANK),
            CadPerUsdFx(BALANCE, D("1.3706"), None, END, BANK),
        ):
            with self.assertRaises(ValueError):
                quote_date_pe(**args, spot=invalid)
        args["eps_available_on"] = PRICE  # no time proof for a same-date EPS
        with self.assertRaises(ValueError):
            quote_date_pe(**args, spot=CadPerUsdFx(SPOT, D("1.4"), None, PRICE, BANK))

    def test_source_fails_closed(self):
        with self.assertRaises(ValueError):
            CadPerUsdFx(SPOT, D("1.4"), None, PRICE, "https://bankofcanada.ca.example.com/")
