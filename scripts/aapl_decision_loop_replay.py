"""Tek tarihsel araştırma döngüsü; gerçek karar, emir veya performans kanıtı değil."""
import argparse
import csv
import hashlib
import io
import json
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo
from zipfile import ZipFile

from equity_research import advice_ledger as ledger
from scripts.market_radar_pilot import signal

REPLAY = "aapl-advice-replay-v1"
MODEL = "5d_20d_momentum_baseline"
SOURCE = "https://query1.finance.yahoo.com/v8/finance/chart/"
QUERY = "?period1=1704067200&period2=1709596800&interval=1d"
ECBSOURCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
START, END = "2024-01-02", "2024-03-04"
NY = ZoneInfo("America/New_York")


def _stamp(day):
    return datetime.combine(date.fromisoformat(day), time(16), NY)


def _bars(raw, symbol):
    result, = json.loads(raw)["chart"]["result"]
    meta = result["meta"]
    if (meta["symbol"], meta["currency"], meta["dataGranularity"]) != (symbol, "USD", "1d"):
        raise ValueError("unexpected symbol, currency or interval")
    stamp = result["timestamp"]
    close = result["indicators"]["quote"][0]["close"]
    rows = []
    for tick, price in zip(stamp, close, strict=True):
        day = datetime.fromtimestamp(tick, NY).date().isoformat()
        if price is None or isinstance(price, bool):
            raise ValueError("invalid close")
        amount = Decimal(str(price))
        if not amount.is_finite() or amount <= 0:
            raise ValueError("invalid close")
        rows.append({"date": day, "close": str(amount.quantize(Decimal("0.01")))})
    days = [r["date"] for r in rows]
    if not days or days != sorted(set(days)) or (days[0], days[-1]) != (START, END):
        raise ValueError("unexpected historical window")
    return rows


def _freeze(prices, benchmark):
    for i in range(21, len(prices)):
        thesis = signal(prices[:i + 1])
        if thesis["direction"] == "kararsiz":
            continue
        if thesis["method"] != MODEL:
            raise ValueError("replay model changed")
        day = thesis["as_of"]
        return i, thesis, prices[i]["close"], benchmark[day]
    raise ValueError("no directional signal in archive")


def _eur(rows, origin, finish, a0, a1, b0, b1):
    rates = {}
    with ZipFile(io.BytesIO(rows)) as archive:
        raw = archive.read("eurofxref-hist.csv").decode("utf-8-sig")
    for row in csv.DictReader(raw.splitlines()):
        day = row["Date"]
        if day not in (origin, finish):
            continue
        rate = Decimal(row["USD"])
        if day in rates or not rate.is_finite() or rate <= 0:
            raise ValueError("invalid ECB rate")
        rates[day] = rate
    if set(rates) != {origin, finish}:
        raise ValueError("missing ECB reference rate")

    def change(p0, p1):
        ratio = (Decimal(p1) / rates[finish]) / (Decimal(p0) / rates[origin])
        return (ratio - 1) * 100
    net_a, net_b = change(a0, a1), change(b0, b1)
    return dict(currency="EUR", basis="gross_close_to_close_reference_rate_not_executable",
                usd_per_eur_at_decision=str(rates[origin]), usd_per_eur_at_due=str(rates[finish]),
                stock_pct=format(net_a, ".3f"), benchmark_pct=format(net_b, ".3f"),
                excess_pp=format(net_a - net_b, ".3f"))


def derived_projection(report):
    """Preserve derived results and historical proof references, not operands."""
    forbidden = frozenset(("close", "price", "benchmark_price", "target_price",
                           "usd_per_eur_at_decision", "usd_per_eur_at_due"))
    def project(value):
        if isinstance(value, dict):
            return {k: project(v) for k, v in value.items() if k not in forbidden}
        if isinstance(value, list):
            return [project(x) for x in value]
        return value
    result = project(report)
    result["publication_projection"] = "derived-only-v1"
    result["hash_scope"] = "Original pre-redaction simulation chain; not a hash of the projected records."
    return result


def replay(aapl, spy, fx=None):
    prices, benchmarks = _bars(aapl, "AAPL"), _bars(spy, "SPY")
    by_day = {r["date"]: r["close"] for r in benchmarks}
    i, thesis, a0, b0 = _freeze(prices, by_day)
    origin = thesis["as_of"]
    # Confirm outcome rows cannot change the frozen decision. Validate alignment
    # separately so a missing quote never shifts the maturity date.
    if _freeze(prices[:i+1], {k: v for k, v in by_day.items() if k <= origin}) != (i, thesis, a0, b0):
        raise ValueError("decision depends on future rows")
    span = thesis["horizon_sessions"]
    if i + span >= len(prices):
        raise ValueError("no completed review window")
    window = [r["date"] for r in prices[i:i + span + 1]]
    finish = window[-1]
    if window != [day for day in by_day if origin <= day <= finish]:
        raise ValueError("stock and benchmark must share all sessions")
    start, due = _stamp(origin), _stamp(finish)
    a1, b1 = prices[i + span]["close"], by_day[finish]
    sources = {s: dict(url=SOURCE+s+QUERY, sha256=hashlib.sha256(raw).hexdigest())
               for s, raw in (("AAPL", aapl), ("SPY", spy))}
    absolute_direction = ("yukari" if Decimal(a1) > Decimal(a0) else
                          "asagi" if Decimal(a1) < Decimal(a0) else "duz")
    with TemporaryDirectory(prefix="historical-replay-") as tmp:
        path = Path(tmp) / "simulation-only.jsonl"
        params = dict(created_at=start, symbol="AAPL", price=a0, price_at=start,
                      price_source=sources["AAPL"]["url"], benchmark="SPY",
                      benchmark_price=b0, benchmark_at=start,
                      horizon_days=(due.date() - start.date()).days,
                      rationale=["Tarihsel deney: fiyat yönü SPY göreli tez olarak ayrıca sınanıyor."],
                      evidence=[v["url"] for v in sources.values()], model_version=MODEL,
                      confidence="dusuk", invalidation="Vade sonunda SPY göreli sonuç.",
                      participation_verified=False)
        try:
            ledger.record_advice(path, view="AL", **params)
        except ValueError as err:
            if str(err) != "AL requires verified participation eligibility":
                raise
        else:
            raise ValueError("participation guard failed")
        view = "ARASTIRMA_ADAYI" if thesis["direction"] == "yukari" else "AZALT"
        decision = ledger.record_advice(path, view=view, **params)
        if datetime.fromisoformat(decision["due_at"]) != due:
            raise ValueError("ledger due time does not match chosen market session")
        outcome = ledger.evaluate(path, decision["id"], observed_at=due, price=a1,
                                  benchmark_price=b1, price_at=due, benchmark_at=due)
        review = ledger.review(path, decision["id"],
                               error_class="dogru" if outcome["label"] == "dogru" else "sans_belirsizlik",
                               note="Tek gözlem; sapmanın nedeni ayrıştırılamıyor.")
        calibration = ledger.calibration(path)
        if calibration["hit_rate"] is not None or calibration["investment_edge_claim"]:
            raise ValueError("single historical replay must not calibrate production")
        head = ledger.verify_chain(ledger.read(path))
    if fx is not None:
        sources["ECB"] = dict(url=ECBSOURCE, sha256=hashlib.sha256(fx).hexdigest())
    return derived_projection(dict(replay_version=REPLAY, historical_reconstruction=True,
                actual_prior_decision=False, production_weights_changed=False,
                production_rule="keep_momentum_direction_disabled_pending_out_of_sample_validation",
                no_live_order=True, sources=sources, forecast=thesis,
                absolute_direction=absolute_direction,
                absolute_hit=absolute_direction == thesis["direction"], decision=decision,
                outcome=outcome, review=review, calibration=calibration, ledger_head=head,
                eur=_eur(fx, origin, finish, a0, a1, b0, b1) if fx else None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aapl", type=Path)
    parser.add_argument("spy", type=Path)
    parser.add_argument("--ecb", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.aapl.read_bytes(), args.spy.read_bytes(),
                            args.ecb.read_bytes() if args.ecb else None),
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
