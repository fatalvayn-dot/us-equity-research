"""Verify latest closing proof against the bytes actually staged for persistence."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from equity_research.forward_closing import OBSERVATION_BASIS, iso_day, read, utc
from equity_research.forward_score_policy import KNOWN_FLAG, VERSION as SCORE_VERSION
from equity_research.forward_universe import ENTRY_KEY, VERSION_KEY


def verify(journal, proof, *, append_prefix=b"", dry_run=False, require_market_telemetry=False):
    if proof.get("status") not in ("BAŞARILI", "KISMİ") or proof.get("mode") != ("dry_run" if dry_run else "live"):
        raise ValueError("proof mode or status disagrees with target lane")
    rows, current = read(journal)
    if not current.startswith(append_prefix):
        raise ValueError("journal prefix changed")
    fresh = rows[len(append_prefix.splitlines()):]
    matches = [row for row in fresh if row.get("run_id") == proof.get("run_id")
               and row.get("session") == proof.get("session")]
    if not matches or len(matches) != len(fresh) or any(row.get("investment_order") is True for row in matches):
        raise ValueError("no matching new safe events")
    for k, count, hashes in (("shadow_prediction", "new_shadow_count", "shadow_hashes"),
                             ("score_snapshot", "score_snapshot_count", "snapshot_hashes")):
        actual = [row["hash"] for row in matches if row["kind"] == k]
        if not actual or actual != proof.get(hashes) or len(actual) != proof.get(count):
            raise ValueError(f"no matching new journal evidence: {k}")
    shadows = [row for row in matches if row["kind"] == "shadow_prediction"]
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
        if (not isinstance(counts, dict) or set(counts) != {"yahoo_chart_daily", "stooq_daily"}
                or any(not isinstance(x, dict) or set(x) != {"429", "403"} or
                       any(type(v) is not int or v < 0 for v in x.values()) for x in counts.values())
                or any(v not in counts for v in sources.values())):
            raise ValueError("market provider HTTP telemetry malformed")
    try:
        pct = Decimal(str(proof.get("shadow_coverage_pct")))
    except InvalidOperation as exc:
        raise ValueError("coverage percentage is invalid") from exc
    expected = Decimal(len(seen)) * 100 / len(targets)
    if (not pct.is_finite() or abs(pct - expected) > Decimal("0.01") or
            proof["status"] != ("KISMİ" if len(seen) * 10 < len(targets) * 9 else "BAŞARILI")):
        raise ValueError("coverage percentage or threshold status disagrees with durable records")
    markers = [row for row in matches if row["kind"] == "closing_run"]
    if require_market_telemetry and (len(markers) != 1 or any(
            proof.get(key) != markers[0].get(key) for key in
            ("market_source_by_symbol", "market_provider_http_counts", "market_yahoo_retry_not_before_utc", "market_price_basis_by_symbol"))):
        raise ValueError("market provider telemetry was not sealed by the closing marker")
    if require_market_telemetry:
        bases = proof.get("market_price_basis_by_symbol")
        if (not isinstance(bases, dict)
                or bases != {r["symbol"]: r.get("observation_close_basis") for r in shadows}
                or any(bases.get(r["symbol"]) != OBSERVATION_BASIS[r["source"]] for r in shadows)):
            raise ValueError("market price basis disagrees with sealed predictions")
        if "market_yahoo_retry_not_before_utc" not in proof or "market_yahoo_retry_not_before_utc" not in markers[0]:
            raise ValueError("market provider cooldown telemetry is missing")
        if proof["market_yahoo_retry_not_before_utc"] is not None:
            utc(proof["market_yahoo_retry_not_before_utc"])
    if VERSION_KEY in proof or any(VERSION_KEY in row for row in matches):
        version = proof.get(VERSION_KEY)
        if (type(version) is not int or version < 1 or len(markers) != 1 or
                markers[0].get(VERSION_KEY) != version or
                markers[0].get("evren_manifest_sha256") != proof.get("evren_manifest_sha256")):
            raise ValueError("closing universe version disagrees with durable marker")
        snapshots = [row for row in matches if row["kind"] == "score_snapshot"]
        session = iso_day(proof["session"], "closing session")
        if (len(snapshots) != len(targets)-1 or {row.get("symbol") for row in snapshots} != set(targets)-{"SPY"} or
                any(row.get(VERSION_KEY) != version or iso_day(row.get(ENTRY_KEY), "universe entry") > session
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
    return len(fresh)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--journal", type=Path, required=True)
    ap.add_argument("--proof", type=Path, required=True)
    ap.add_argument("--prior", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--require-market-telemetry", action="store_true")
    args = ap.parse_args()
    count = verify(args.journal, json.loads(args.proof.read_bytes()),
                   append_prefix=args.prior.read_bytes() if args.prior else b"",
                   dry_run=args.dry_run, require_market_telemetry=args.require_market_telemetry)
    print(f"{count} append-only events verified")


if __name__ == "__main__":
    main()
