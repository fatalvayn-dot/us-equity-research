"""Use bounded existing public chart adapters only on an eligible US closing run."""
import argparse
from datetime import datetime, timezone
from http.client import HTTPException
import json
from pathlib import Path
from time import sleep

from scripts import market_radar_pilot as pilot
from equity_research.forward_closing import closing_run, digest, utc, NY


def collect(now, *, retry_delays=(60, 300, 900), sleep_fn=sleep, clock=None):
    # Current completed bar only. Some sources deliberately omit today's bar;
    # try the next source when they do, not only on a transport exception.
    clock = clock or (lambda: datetime.now(timezone.utc))
    session = now.astimezone(NY).date().isoformat()
    universe = pilot.DEFAULT_WATCH["ABD_HISSE"]
    forecasts = {}
    pending = {}
    for delay in (0, *retry_delays):
        if delay:
            sleep_fn(delay)
        for symbol, stooq_symbol in universe.items():
            if symbol in forecasts:
                continue
            attempts = []
            adapters = (
                ("yahoo_chart_daily", lambda: pilot.fetch_yahoo_chart(symbol)),
                ("stooq_daily", lambda: pilot.fetch_prices(stooq_symbol)),
            )
            for source, fetch in adapters:
                try:
                    history = fetch()
                    if not history or history[-1]["date"] != session:
                        raise ValueError("stale_or_future_session")
                    row = pilot.signal(history)
                except (ValueError, KeyError, TypeError, OSError, HTTPException) as exc:
                    attempts.append({"source": source, "reason": type(exc).__name__})
                    continue
                forecasts[symbol] = dict(row, symbol=symbol, source=source, asset_group="ABD_HISSE",
                                         history_sha256=digest(history))
                pending.pop(symbol, None)
                break
            else:
                pending[symbol] = attempts
        if not pending:
            break
    return {"generated_at_utc": clock().isoformat(), "mode": "live_attempt", "decision_weight": 0,
            "forecasts": list(forecasts.values()), "pending_symbols": pending}


def execute(journal, now, run_id, *, decisions=(), market=None):
    now = utc(now)
    market = market or collect
    last = {}
    def report():
        last.update(market(now))
        return last
    try:
        result = closing_run(journal, now, report, decisions=decisions, run_id=run_id)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"status": "BAŞARISIZ", "reason": str(exc),
                  "session": now.astimezone(NY).date().isoformat(), "new_shadow_count": 0}
    if last.get("pending_symbols"):
        result["pending_symbols"] = last["pending_symbols"]
    return result


def main():
    parser = argparse.ArgumentParser(description="Append public research-only regular US close events")
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--decisions", type=Path, help="Optional reviewed decision evidence; never synthesized")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    session = now.astimezone(NY).date().isoformat()
    decisions = []
    decision_feed_status = "no_approved_current_session_decisions"
    if args.decisions and args.decisions.is_file():
        try:
            evidence = json.loads(args.decisions.read_text(encoding="utf-8"))
            if (evidence["schema"] != "us-forward-reviewed-decisions-v1"
                    or evidence["session"] != session or evidence["reviewed"] is not True):
                raise ValueError("reviewed decision evidence is not from current session")
            decisions = evidence["decisions"]
            if not isinstance(decisions, list):
                raise ValueError("reviewed decisions are not a list")
            decision_feed_status = "reviewed_input"
        except (ValueError, KeyError, TypeError, OSError):
            decisions = []
            decision_feed_status = "reviewed_input_invalid_or_stale"
    result = execute(args.journal, now, args.run_id, decisions=decisions)
    result["decision_feed_status"] = decision_feed_status
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 2 if result["status"] == "BAŞARISIZ" else 0


if __name__ == "__main__":
    raise SystemExit(main())
