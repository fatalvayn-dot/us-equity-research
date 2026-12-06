"""Verify latest closing proof against the bytes actually staged for persistence."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from equity_research.forward_closing import (
    MARKET_SOURCES, OBSERVATION_BASIS, PENDING_PRICE_RULE, close_for, closing_deadline,
    closing_session_state, iso_day, read, utc,
)
from equity_research.forward_score_policy import KNOWN_FLAG, VERSION as SCORE_VERSION
from equity_research.forward_universe import ENTRY_KEY, EVIDENCE_DATE_KEY, VERSION_KEY


def verify(journal, proof, *, append_prefix=b"", dry_run=False, require_market_telemetry=False, historical_replay=False):
    expected_mode = "historical_replay" if historical_replay else ("dry_run" if dry_run else "live")
    if proof.get("status") not in ("BAŞARILI", "KISMİ") or proof.get("mode") != expected_mode:
        raise ValueError("proof mode or status disagrees with target lane")
    rows, current = read(journal)
    if not current.startswith(append_prefix):
        raise ValueError("journal prefix changed")
    prefix_count = len(append_prefix.splitlines())
    fresh = rows[prefix_count:]
    is_completion = proof.get("event_type") == "closing_completion"
    matches = [row for row in fresh if row.get("run_id") == proof.get("run_id")
               and row.get("session") == proof.get("session")]
    if not matches or len(matches) != len(fresh) or any(row.get("investment_order") is True for row in matches):
        raise ValueError("no matching new safe events")
    for k, count, hashes in (("shadow_prediction", "new_shadow_count", "shadow_hashes"),
                             ("score_snapshot", "score_snapshot_count", "snapshot_hashes")):
        actual = [row["hash"] for row in matches if row["kind"] == k]
        expected_empty = is_completion and k == "score_snapshot"
        if (bool(actual) == expected_empty or actual != proof.get(hashes) or len(actual) != proof.get(count)):
            raise ValueError(f"no matching new journal evidence: {k}")
    if historical_replay:
        replay = proof.get("historical_replay") or {}
        if (dry_run or prefix_count or proof.get("session") != "2026-12-04"
                or proof.get("decision_count") != 0 or proof.get("event_type") != "closing_run"
                or replay.get("clock_utc") != "2026-12-04T23:00:00+00:00"
                or replay.get("not_live_or_backtest_evidence") is not True
                or replay.get("score_input_sha256") != proof.get("evren_manifest_sha256")
                or not utc(replay["clock_utc"]) < utc(replay["real_retrieved_at_utc"])
                or any(row.get("historical_replay") != replay or "observation_close" in row
                       or row.get("kohort_uygun") is True for row in fresh)):
            raise ValueError("historical replay segregation, provenance or redaction failed")
    new_shadows = [row for row in matches if row["kind"] == "shadow_prediction"]
    marker_type = "closing_completion" if is_completion else "closing_run"
    markers = [row for row in matches if row["kind"] == marker_type]
    if is_completion:
        previous = _verify_completion_context(rows[:prefix_count], fresh, proof, markers, new_shadows, dry_run)
        shadows = list(previous.values()) + new_shadows
    else:
        shadows = new_shadows
    targets = proof.get("shadow_universe_symbols")
    seen = [row.get("symbol") for row in shadows]
    if (not isinstance(targets, list) or not targets or
            any(not isinstance(s, str) or not s for s in targets + seen) or
            len(set(targets)) != len(targets) or len(set(seen)) != len(seen) or
            not set(seen) <= set(targets) or "SPY" not in targets or
            type(proof.get("observed_shadow_count")) is not int or
            type(proof.get("target_shadow_count")) is not int or
            (len(seen), len(targets)) != (proof["observed_shadow_count"], proof["target_shadow_count"])):
        raise ValueError("observed/target counts disagree with durable records")
    # Older receipts predate provider telemetry; a new receipt that has it
    # must bind per-symbol provenance to the sealed predictions.
    if require_market_telemetry or "market_source_by_symbol" in proof or "market_provider_http_counts" in proof:
        sources, counts = proof.get("market_source_by_symbol"), proof.get("market_provider_http_counts")
        if (dry_run or not isinstance(sources, dict) or
                sources != {r["symbol"]: r.get("source") for r in shadows}):
            raise ValueError("market provider source map disagrees with sealed predictions")
        if (not isinstance(counts, dict) or not counts or not set(counts) <= MARKET_SOURCES
                or any(not isinstance(x, dict) or not {"429", "403"} <= set(x)
                       or any(not isinstance(k,str) or len(k)!=3 or not k.isascii() or not k.isdecimal()
                              or not 100 <= int(k) <= 599 or type(v) is not int or v < 0
                              for k,v in x.items()) for x in counts.values())
                or any(r.get("source") not in counts for r in new_shadows)):
            raise ValueError("market provider HTTP telemetry malformed")
    try:
        pct = Decimal(str(proof.get("shadow_coverage_pct")))
    except InvalidOperation as exc:
        raise ValueError("coverage percentage is invalid") from exc
    expected = Decimal(len(seen)) * 100 / len(targets)
    if (not pct.is_finite() or abs(pct - expected) > Decimal("0.01") or
            proof["status"] != ("KISMİ" if len(seen) * 10 < len(targets) * 9 else "BAŞARILI")):
        raise ValueError("coverage percentage or threshold status disagrees with durable records")
    if require_market_telemetry and (len(markers) != 1 or any(
            proof.get(key) != markers[0].get(key) for key in
            ("market_source_by_symbol", "market_provider_http_counts", "market_yahoo_retry_not_before_utc", "market_price_basis_by_symbol"))):
        raise ValueError("market provider telemetry was not sealed by the closing marker")
    if any(r.get("source")=="alpaca_sip_daily" and "observation_close" in r for r in new_shadows):
        raise ValueError("Alpaca raw market data must not be published in the journal")
    if require_market_telemetry:
        bases = proof.get("market_price_basis_by_symbol")
        if (not isinstance(bases, dict)
                or bases != {r["symbol"]: r.get("observation_close_basis") for r in shadows
                             if "observation_close_basis" in r}
                or any(not bases.get(r["symbol"]) or bases[r["symbol"]] != OBSERVATION_BASIS.get(r["source"])
                       for r in new_shadows)):
            raise ValueError("market price basis disagrees with sealed predictions")
        if "market_yahoo_retry_not_before_utc" not in proof or "market_yahoo_retry_not_before_utc" not in markers[0]:
            raise ValueError("market provider cooldown telemetry is missing")
        if proof["market_yahoo_retry_not_before_utc"] is not None:
            utc(proof["market_yahoo_retry_not_before_utc"])
    if not is_completion and (VERSION_KEY in proof or any(VERSION_KEY in row for row in matches)):
        version = proof.get(VERSION_KEY)
        if (type(version) is not int or version < 1 or len(markers) != 1 or
                markers[0].get(VERSION_KEY) != version or
                markers[0].get("evren_manifest_sha256") != proof.get("evren_manifest_sha256")):
            raise ValueError("closing universe version disagrees with durable marker")
        snapshots = [row for row in matches if row["kind"] == "score_snapshot"]
        session = iso_day(proof["session"], "closing session")
        if (len(snapshots) != len(targets)-1 or {row.get("symbol") for row in snapshots} != set(targets)-{"SPY"} or
                any(row.get(VERSION_KEY) != version or iso_day(row.get(ENTRY_KEY), "universe entry") > (
                    utc(proof["historical_replay"]["v1_universe_effective_at"]).date() if historical_replay else session)
                    for row in snapshots + shadows)):
            raise ValueError("version-date membership is missing or inconsistent")
    if SCORE_VERSION in proof:
        snapshots = [r for r in matches if r["kind"] == "score_snapshot"]
        affected = sorted(r["symbol"] for r in snapshots if r.get(KNOWN_FLAG) is True)
        if (len(markers) != 1 or any(proof.get(k) != markers[0].get(k) for k in
                (SCORE_VERSION, "puan_girişi_kanıt_sha256", "v1_bilinen_eşleme_farkı_semboller"))
                or affected != proof.get("v1_bilinen_eşleme_farkı_semboller")
                or len(affected) != proof.get("v1_bilinen_eşleme_farkı_sayı")
                or any(r.get(SCORE_VERSION) != proof[SCORE_VERSION] or type(r.get(KNOWN_FLAG)) is not bool
                       or r.get("puan_girişi_kanıt_sha256") != proof["puan_girişi_kanıt_sha256"]
                       or ((r[KNOWN_FLAG] or r.get("kohort_geçiş_kaydı")) and r.get("kohort_uygun") is not False)
                       for r in snapshots)):
            raise ValueError("score input version, audited exclusions, or transition cohort gate disagree")
    if "döngüsel_v1_araştırma_varyantı_sayı" in proof:
        overlays = [r["döngüsel_v1_araştırma_varyantı"] for r in matches
                    if r["kind"] == "score_snapshot" and "döngüsel_v1_araştırma_varyantı" in r]
        if (len(overlays) != proof["döngüsel_v1_araştırma_varyantı_sayı"]
                or len(markers) != 1 or len(overlays) != markers[0].get("döngüsel_v1_araştırma_varyantı_sayı")
                or any(r.get("decision_eligible") is not False or r.get("forward_success_eligible") is not False
                       or r.get("research_only") is not True for r in overlays)):
            raise ValueError("cyclical diagnostics fail required proof fields")
    if any(type(row.get("decision_weight")) is not int or row["decision_weight"] != 0 for row in shadows):
        raise ValueError("shadow weight must remain zero")
    if sum(row.get("direction") == "kararsiz" for row in shadows) != proof.get("undecided_count"):
        raise ValueError("undecided count disagrees with durable records")
    if not rows or rows[-1]["hash"] != proof.get("journal_head"):
        raise ValueError("journal head hash mismatch")
    if sum(row["kind"] == "decision" for row in matches) != proof.get("decision_count"):
        raise ValueError("decision count disagrees with durable records")
    if not dry_run and proof.get("event_type") == "closing_run":
        missing = sorted(set(targets) - set(seen))
        if (len(markers) != 1 or fresh[-1] != markers[0]
                or any(r["kind"] not in {"shadow_prediction", "score_snapshot", "decision"} for r in fresh[:-1])
                or proof.get("missing_shadow_symbols") != missing
                or proof.get("missing_shadow_count") != len(missing)
                or proof.get("session_complete") is not (not missing)
                or proof.get("session_completed_run_id") != (None if missing else proof.get("run_id"))
                or any(markers[0].get(key) != proof.get(key) for key in
                       ("event_type", "shadow_universe_symbols", "missing_shadow_count",
                        "session_complete", "session_completed_run_id"))):
            raise ValueError("initial closing completeness disagrees with durable records")
    return len(fresh)



def _verify_completion_context(prior, fresh, proof, markers, new_shadows, dry_run):
    if (dry_run or len(markers) != 1 or fresh[-1] != markers[0]
            or any(r["kind"] != "shadow_prediction" for r in fresh[:-1])
            or proof["decision_count"] != 0 or proof["score_snapshot_count"] != 0
            or proof.get("score_snapshot_hashes") != []):
        raise ValueError("completion must append only new shadows and one closing_completion marker")
    marker = markers[0]
    state = closing_session_state(prior, proof["session"])
    if state is None:
        raise ValueError("completion absent initial closing")
    initial, latest, targets, snapshots, original_shadows = state
    day = iso_day(proof["session"], "closing session")
    publish = utc(proof["published_at_utc"])
    close = close_for(day)
    if close is None or not max(close, utc(latest["published_at_utc"])) < publish < closing_deadline(day):
        raise ValueError("completion publication outside the same-session window")
    added = [r["symbol"] for r in new_shadows]
    if len(set(added)) != len(added) or not set(added) <= set(targets) - original_shadows.keys():
        raise ValueError("completion attempted original or out-of-universe observations")
    if any(r.get("run_id") == proof.get("run_id") for r in prior):
        raise ValueError("completion reused a prior run identifier")
    frozen = {r["symbol"]: r for r in snapshots}
    for row in new_shadows:
        if (row.get("published_at_utc") != proof["published_at_utc"]
                or row.get("entry_rule") != PENDING_PRICE_RULE or row.get("entry_price_status") != "pending"
                or row.get("investment_order") is not False or row.get(VERSION_KEY) != initial.get(VERSION_KEY)
                or iso_day(row.get(ENTRY_KEY), "completion universe entry") > day
                or (row["symbol"] in frozen and any(row.get(key) != frozen[row["symbol"]].get(key)
                                                    for key in (ENTRY_KEY, EVIDENCE_DATE_KEY)))):
            raise ValueError("completion time, entry rule or frozen membership is not sealed")
    missing = sorted(set(targets) - set(added) - original_shadows.keys())
    expected = {
        "shadow_universe_symbols": targets, "initial_run_id": initial["run_id"], "initial_closing_hash": initial["hash"],
        "previous_closing_hash": latest["hash"], "completion_run_id": proof["run_id"],
        "prior_observed_shadow_count": len(original_shadows),
        "missing_shadow_symbols": missing, "missing_shadow_count": len(missing), "session_complete": not missing,
        "session_completed_run_id": None if missing else proof["run_id"],
        "new_undecided_count": sum(r.get("direction") == "kararsiz" for r in new_shadows), VERSION_KEY: initial.get(VERSION_KEY),
        "evren_manifest_sha256": initial.get("evren_manifest_sha256"), "regular_close_utc": close.isoformat(),
    }
    if (any(marker.get(k) != value or proof.get(k) != value for k, value in expected.items())
            or any(proof.get(k) != marker.get(k) for k in ("status", "published_at_utc", "data_sha256",
                       "observed_shadow_count", "target_shadow_count", "shadow_coverage_pct", "undecided_count",
                       "new_shadow_count", "score_snapshot_count", "decision_count"))):
        raise ValueError("completion does not bind the initial and cumulative sealed closing state")
    if "market_provider_http_counts" in proof:
        sources = {r["symbol"]: r["source"] for r in new_shadows}
        bases = {r["symbol"]: r["observation_close_basis"] for r in new_shadows if "observation_close_basis" in r}
        if (proof.get("attempt_market_source_by_symbol") != sources
                or marker.get("attempt_market_source_by_symbol") != sources
                or proof.get("attempt_market_price_basis_by_symbol") != bases
                or marker.get("attempt_market_price_basis_by_symbol") != bases):
            raise ValueError("completion attempt sources do not match new sealed observations")
    return original_shadows

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--journal", type=Path, required=True)
    ap.add_argument("--proof", type=Path, required=True)
    ap.add_argument("--prior", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--require-market-telemetry", action="store_true")
    ap.add_argument("--historical-replay", action="store_true")
    args = ap.parse_args()
    count = verify(args.journal, json.loads(args.proof.read_bytes()),
                   append_prefix=args.prior.read_bytes() if args.prior else b"",
                   dry_run=args.dry_run, require_market_telemetry=args.require_market_telemetry,
                   historical_replay=args.historical_replay)
    print(f"{count} append-only events verified")


if __name__ == "__main__":
    main()
