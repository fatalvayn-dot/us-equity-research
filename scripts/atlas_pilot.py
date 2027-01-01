"""Independent, read-only US pilot. No order API or writes to source ledgers."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path

from equity_research.forward_closing import digest, read, utc
from scripts.atlas_intake import read_intake
from scripts.atlas_context import annotate, capabilities, market, read_sources
from scripts.atlas_verify import warnings as quality_warnings
from scripts.atlas_bundle import isolate, publish
from scripts.atlas_outcomes import reconcile, scorecard
from scripts.atlas_books import book_report, record_entries
from scripts.atlas_sector import coverage as sector_coverage, enrich, waiting
from scripts.atlas_cards import CardReader as SecReader, company_card
from scripts.atlas_acceptance import accept, check_time, flatten, history as audit_history, publication_guard
from scripts.atlas_model import (HORIZONS, UP, DOWN, FLAT, challenger, direction, estimate,
                                 evaluate, indicators, portfolios, research, seal, trading, verify)
from scripts.daily_research_r import ITEMS, latest
from scripts.atlas_sip_guard import BLOCKED, collect_bars
from scripts.llm_team import ask
from scripts.rotating_preliminary_v3 import frozen_members
from scripts.score_ledger import loads, read_batches
from scripts.us_market_data_probe import completed_session

GROUPS = {"Yazılım": "MSFT ORCL ADBE IBM", "Yarı iletken": "NVDA AMD AVGO INTC",
          "Sağlık": "JNJ LLY ABT MRK PFE", "Tüketim": "AMZN HD NKE SBUX PG TSLA",
          "Sanayi": "CAT UNP BA", "Enerji": "CVX", "İletişim": "META NFLX"}
PILOT = {s: sector for sector, group in GROUPS.items() for s in group.split()}
DIRECTIONS = {"asagi": DOWN, "yukari": UP, "kararsiz": FLAT}
FOCUS = {"cash": "Nakit akışının sürekliliğini incele", "filing": "Son SEC bildirimini incele",
         "risk": "Risk göstergelerini doğrula", "trend": "Trendin kalıcılığını incele",
         "value": "Çarpanları sektörle karşılaştır"}
REASONS = {"growth_missing": "Büyüme", "financial_strength_missing": "Finansal güç",
           "profitability_missing": "Kârlılık", "valuation_missing": "Değerleme",
           "risk_missing": "Risk", "cash_flow_missing": "Nakit akışı"}
VERSION = "atlas-2"


def sources(root, now):
    members = frozen_members(now)
    batches = read_batches(root / "scores", members)
    journal, _ = read(root / "forward" / "journal.jsonl")
    if not batches or not journal:
        raise ValueError("Gözlem defteri boş.")
    cutoff = completed_session(now)[0].isoformat()
    if (any(utc(b["meta"]["run_started_at"]) > now for b in batches)
            or any(utc(r["published_at_utc"]) > now for r in journal)):
        raise ValueError("Gelecek tarihli girdi.")
    batches = [b for b in batches if all(r["session"] <= cutoff for r in b["rows"])]
    if not batches:
        raise ValueError("Kesim tarihinde finansal tarama yok.")
    final = {(r["session"], r["run_id"]) for r in journal if r["kind"] == "closing_run"}
    history = {}
    for r in journal:
        if (r["kind"] == "shadow_prediction" and (r["session"], r["run_id"]) in final
                and r["source"] == "alpaca_sip_daily"):
            history.setdefault(r["symbol"], {})[r["session"]] = DIRECTIONS[r["direction"]]
    return ({s: c for c, s in members.items()}, latest(batches), history,
            {"scores": batches[-1]["rows"][-1]["hash"], "forward": journal[-1]["hash"]})


def ai_focus(rows, ask_fn=ask):
    # Send only an allowlist of derived fields. Ignore model prose and unknown codes.
    for i in range(0, len(rows), 5):
        batch = rows[i:i+5]
        evidence = [{k: r[k] for k in ("symbol", "sector", "coverage", "score", "missing",
                                       "risk", "trend", "events")} for r in batch]
        data = {"görev": "Her şirketin en önemli araştırma açığını seç. Sadece JSON nesnesi döndür. "
                "Anahtar hisse sembolü, değer cash, filing, risk, trend veya value.", "özet": evidence}
        try:
            reply = loads(ask_fn("researcher", data).strip().removeprefix(
                "```json").removesuffix("```").strip())
            if isinstance(reply, dict):
                for r in batch:
                    code = reply.get(r["symbol"])
                    if isinstance(code, str) and code in FOCUS:
                        r["focus"] = FOCUS[code]
        except (ValueError, TypeError, RuntimeError, AttributeError):
            continue


def analyze(symbol, cik, score, history, bars, session, reader, results, status):
    spy = bars.get("SPY", {})
    series = bars.get(symbol, {})
    dates = sorted(d for d in spy if d <= session)
    tech = None
    forecasts = []
    if (len(dates) >= 253 and dates[-1] == session and all(d in series for d in dates)
            and (date.fromisoformat(session)-date.fromisoformat(dates[-253])).days <= 385):
        prices = [series[d] for d in dates]
        tech = indicators(prices, [spy[d] for d in dates])
        for h in HORIZONS:
            p = estimate(prices, h)
            if p:
                adjustment = challenger(results, h)
                p["alternative"] = None if adjustment is None else round(p["center"]+adjustment, 2)
                forecasts.append(p)
    tape = {d:v for d,v in history.get(symbol, {}).items() if d <= session}
    shadow = tape.get(session)
    trend = tech["trend"] if tech else {UP: 75, DOWN: 25, FLAT: 50}.get(shadow)
    filings, receipt, review = reader.review(cik) if reader else ([], None, "unknown")
    # Date-only filings are not evidence of an intraday release time.
    if (receipt and receipt["filed"]>=session) or (
            not receipt and any(f["filed"]>=session for f in filings)):
        review = "unknown"
    filings = [f for f in filings if f["filed"] < session]
    proof = getattr(reader,"business",None)
    if not isinstance(proof,dict) or not any(f["url"]==proof["url"] for f in filings):
        proof = None
    events = sorted({ITEMS[i] for f in filings for i in f["items"]})
    risk = review in ("confirmed", "dated_confirmed") or any(
        set(f["items"]) & {"1.03", "4.02", "3.01"} for f in filings)
    s = score if score and score.get("session") and score["session"] <= session else {}
    score_day = s.get("session")
    fresh = bool(score_day and 0 <= (date.fromisoformat(session)-date.fromisoformat(score_day)).days <= 7)
    missing = [v for k, v in REASONS.items() if k in s.get("reasons", [])]
    if not s:
        missing.append("Finansal puan")
    if not tech:
        missing.append("Uzun seri")
    if review == "unknown":
        missing.append("SEC incelemesi")
    sector = PILOT.get(symbol, "Diğer")
    coverage = s.get("coverage_pct", 0)
    # No full financial certification is issued by preliminary K2.
    view = research(s.get("score"), coverage, trend, fresh, False, risk, sector, status)
    trend_text = shadow or "Veri yok"
    if tech:
        trend_text = next((p["direction"] for p in forecasts if p["h"] == 21), FLAT)
    reason = ("SEC riskini incele" if risk else "Finansal girdiyi yenile" if not fresh
              else "Kapsam sınırlı" if coverage < 60 else "Tam finansal teyit bekleniyor")
    return dict(symbol=symbol, cik=cik, sector=sector, score=s.get("score"), scoreDay=score_day,
                coverage=coverage, confidence=s.get("confidence", "Yok"), fresh=fresh, risk=risk,
                missing=missing, trend=trend, trendText=trend_text, technical=tech, shadow=shadow,
                tape=sorted(tape.items())[-5:], forecasts=forecasts, filings=filings,
                review=review, businessProof=proof, events=events, focus=None, reason=reason, source=s.get("run_id"),
                eligible=bool(fresh and s.get("ranking_eligible") and coverage >= 60 and not risk),
                **view)


def thesis(r):
    parts = []
    if r["score"] is not None:
        quality = "güçlü" if r["score"] >= 70 else "zayıf" if r["score"] < 40 else "orta"
        parts.append(f"Finansal ön puan {quality}.")
    if not r["fresh"] or r["coverage"] < 60:
        parts.append("Veri kapsamı veya güncelliği karar için yetersiz.")
    if r["technical"]:
        tech = r["technical"]
        relative = "önde" if tech["relative"] > 0 else "geride" if tech["relative"] < 0 else "aynı düzeyde"
        parts.append(f"Son 63 seansta SPY karşısında {relative}.")
        if r["trendText"] == UP and tech["trend"] < 50:
            parts.append("Yukarı tahmini genel trend desteklemiyor.")
        if r["trendText"] == DOWN and tech["trend"] >= 65:
            parts.append("Aşağı tahmini güçlü trendle çelişiyor.")
        if tech["vol"] > 40:
            parts.append("Oynaklık yüksek. Hedef belirsizliği ayrıca incelenmeli.")
    if r["risk"]:
        parts.append("SEC risk işareti açıklığa kavuşmadan olumlu sinyal verilmez.")
    if "Değerleme" in r["missing"]:
        parts.append("Ucuzluk hakkında yeterli kanıt yok.")
    return " ".join(parts) or "Güvenilir tez için ek kanıt gerekiyor."


def settle(state, bars, session):
    record_entries(state, bars, session)
    existing = {e["id"] for e in state}
    for e in list(state):
        if e["kind"] != "day":
            continue
        for p in e["predictions"]:
            key = f"result/{e['id']}/{p['symbol']}/{p['h']}"
            if key in existing or p["end"] > session:
                continue
            outcome = evaluate(p, bars.get(p["symbol"], {}), bars.get("SPY", {}))
            if outcome:
                alt = p["alternative"]
                diff = None if alt is None else round(abs(alt-outcome["actual"]) -
                                                      abs(p["center"]-outcome["actual"]), 3)
                seal(state, dict(p, **{"id": key, "kind": "result", "origin": e["id"],
                                      "delta_error": diff}, **{k:v for k,v in outcome.items() if k != "end"}))


def freeze(state, rows, session, now, inputs, *, version=None):
    existing, _ = audit_history(state, PILOT)
    start, _ = check_time(session, now)
    predictions = flatten(rows, session, PILOT)
    if existing and existing[-1]["id"] >= session:
        frozen = existing[-1]
        if (frozen["id"] != session or digest(frozen["predictions"]) != digest(predictions)
                or frozen["inputs"] != inputs or frozen.get("rowDigest") != digest(rows)):
            raise ValueError("Kayıtlı tahmin değiştirilemez.")
        return
    last = next((d for d in reversed(existing) if d.get("books")), None)
    books = portfolios(rows) if not last or session >= last["exit"] else {}
    seal(state, dict(id=session, kind="day", at=now.isoformat(), version=VERSION if version is None else version, inputs=inputs, rowDigest=digest(rows),
                     start=start, exit=trading(start, 21)[-1], predictions=predictions, books=books,
                     decisions=[{k:r[k] for k in ("symbol","rank","action","coverage","risk","reason")}
                                for r in rows]))


def render(report):
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    return Path(__file__).with_name("atlas.html").read_text(encoding="utf-8").replace(
        "__REPORT__", payload)


def run(root, out, live=False, symbol=None, prior=None, *, region="US", currency="USD", events=None):
    now = datetime.now(timezone.utc)
    session = completed_session(now)[0].isoformat()
    profile = market(region,currency,session)
    event_index = read_sources(events)
    intake = read_intake(root/"atlas-intake.json")
    daily = live and not symbol
    prior = isolate(out, prior, daily)
    members, scores, history, inputs = sources(root, now)
    if symbol and symbol not in members:
        raise ValueError("Sembol mevcut ABD araştırma evreninde bulunamadı.")
    universe = [symbol] if symbol else list(PILOT)
    state = loads(prior.read_bytes()) if prior else []
    audit_history(state, PILOT)
    reader = None
    bars, errors = {}, {}
    if live:
        bars, errors, _, _ = collect_bars(universe+["SPY"], session, days=790, total_budget=160)
        if os.getenv("SEC_USER_AGENT"):
            reader = SecReader(os.environ["SEC_USER_AGENT"], now)
    settle(state, bars, session)
    _, _, results = reconcile(state, session)
    participation = loads(Path("docs/evidence/fresh100/us-participation-evidence-run9-2026-12-03.json").read_bytes())
    flags = {(r["symbol"], r["issuer_id"]) for r in participation["companies"]
             if r["status"] == "uygunsuz_kullanici_alkol_kurali"}
    rows = [analyze(s, members[s], scores.get(members[s]), history, bars, session, reader,
                    results, "uygunsuz" if (s, members[s]) in flags else None) for s in universe]
    availability = annotate(rows,session,event_index,intake)
    for row in rows:
        row["thesis"] = thesis(row)
        row["sectorView"] = waiting(row["sector"],"Piyasa ve pay temeli doğrulanamadı")
    if live and reader and os.getenv("ALPACA_API_KEY_ID"):
        enrich(rows, session)
    for row in rows:
        row["card"] = company_card(row, session)
    if live and os.getenv("RADAR_FREE_LLM_ENABLED") == "true" and os.getenv("OPENROUTER_API_KEY"):
        scored = [r for r in rows if r["score"] is not None]
        ai_focus(scored)
        # One bounded second pass for missing classifications. Never call a paid model.
        gaps = [r for r in scored if not r["focus"]]
        if gaps and len(gaps) < len(scored):
            ai_focus(gaps)
    now = datetime.now(timezone.utc)
    if completed_session(now)[0].isoformat() != session:
        raise ValueError("Seans değişti. Taramayı yenileyin.")
    if live and not symbol:
        freeze(state, rows, session, now, inputs)
    verify(state)
    pending, overdue, results = reconcile(state, session)
    report = dict(markets=capabilities(), sectorCoverage=sector_coverage(rows), market=profile, availability=availability, version=VERSION, at=now.isoformat(), session=session, inputs=inputs, rows=rows,
                  books=book_report(state, session), results=results[-250:], total=len(results),
                  pending=pending, failures=len(errors), query=symbol,
                  overdue=overdue, scorecard=scorecard(results),
                  chain=state[-1]["hash"] if state else None)
    report["gaps"] = audit_history(state, PILOT)[1]
    publication_guard(report)
    accepted = publish(out, report, state, render(report), PILOT, daily)
    counts = dict(accepted=accepted, gaps=len(report["gaps"]), session=session, companies=len(rows), scored=sum(r["score"] is not None for r in rows),
                  series=sum(bool(r["technical"]) for r in rows), filings=sum(bool(r["filings"]) for r in rows),
                  ready=sum(not r["sectorView"]["waiting"] for r in rows),
                  valued=sum(any(m["ratioPct"] is not None for m in r["sectorView"]["metrics"])
                             for r in rows),
                  cards=len(rows), aiResearch=sum(r["card"]["aiResearch"] for r in rows),
                  sourced=sum(r["card"]["sourced"] for r in rows),
                  focus=sum(bool(r["focus"]) for r in rows), forecasts=sum(len(r["forecasts"]) for r in rows),
                  completed=report["total"], overdue=report["overdue"])
    counts["warnings"] = quality_warnings(report)
    if os.getenv("GITHUB_ACTIONS") == "true" and daily and counts["warnings"]:
        print("::warning::ATLAS kapsamı " + json.dumps(counts["warnings"]))
    print(json.dumps(counts))
    return counts


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, default=Path("build/inputs"))
    cli.add_argument("--out", type=Path, default=Path("build/atlas"))
    cli.add_argument("--prior", type=Path)
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--events", type=Path, help="Kaynaklı olay üstverisi dizini (JSON)")
    cli.add_argument("--region", default="US")
    cli.add_argument("--currency", default="USD")
    cli.add_argument("--symbol", type=str.upper)
    args = cli.parse_args()
    if args.live:
        raise SystemExit(BLOCKED)
    if args.symbol and args.out == Path("build/atlas"):
        args.out = Path("build/query")
    result = run(args.root, args.out, args.live, args.symbol, args.prior,
                 region=args.region, currency=args.currency, events=args.events)
    if args.live and (result["overdue"] or result["forecasts"] < result["companies"]*4):
        raise SystemExit("Eksik gözlem veya tahmin. Ayrıntılar Atlas ekranında.")
