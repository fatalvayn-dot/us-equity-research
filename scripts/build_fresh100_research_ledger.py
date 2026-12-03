"""Build a dated, non-advisory research ledger from an existing Fresh100 artifact."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from equity_research import advice_ledger as ledger


PENDING_FLAGS = {"alcohol_activity_screen_pending", "participation_screen_pending"}


def _json_cell(value, field, expected):
    parsed = json.loads(value)
    if not isinstance(parsed, expected):
        raise ValueError(field + " has the wrong JSON type")
    return parsed


def build(artifact_zip, output, *, run_id, artifact_id, artifact_digest,
          commit_sha, cohort_sha256, recorded_at):
    recorded_at = datetime.fromisoformat(recorded_at)
    if recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
        raise ValueError("recorded_at must include a timezone")
    artifact_zip = Path(artifact_zip)
    raw_artifact = artifact_zip.read_bytes()
    actual_digest = "sha256:" + hashlib.sha256(raw_artifact).hexdigest()
    if actual_digest != artifact_digest:
        raise ValueError("downloaded artifact digest does not match GitHub metadata")
    with zipfile.ZipFile(io.BytesIO(raw_artifact)) as archive:
        csv_bytes = archive.read("scoring/companies.csv")
        report = json.loads(gzip.decompress(archive.read("scoring/report.json.gz")))
    expected_summary = report["summary"]
    if (expected_summary.get("candidates") != 100 or
            expected_summary.get("full_score_companies") != 8 or
            expected_summary.get("preliminary_score_companies") != 92 or
            expected_summary.get("excluded_companies") != 0 or
            report.get("mvp_accepted") is not False):
        raise ValueError("artifact report does not match the accepted Fresh100 cohort")
    if report.get("hundred_active_common_shares_accepted") is not False:
        raise ValueError("artifact must not claim the full MVP acceptance gate")
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
    if len(rows) != 100:
        raise ValueError("expected exactly 100 CSV records")
    identities = [(row.get("symbol"), row.get("issuer_id")) for row in rows]
    if any(not symbol or not issuer for symbol, issuer in identities) or len(set(identities)) != 100:
        raise ValueError("100 distinct symbol and issuer identities required")
    if len({symbol for symbol, _ in identities}) != 100 or len({issuer for _, issuer in identities}) != 100:
        raise ValueError("symbol and issuer IDs must each be unique")
    counts = Counter(row.get("score_type") for row in rows)
    if counts != Counter({"full": 8, "preliminary": 92}):
        raise ValueError("CSV score types disagree with the accepted report")

    source = {
        "run_id": int(run_id), "artifact_id": int(artifact_id),
        "artifact_digest": artifact_digest, "commit_sha": commit_sha,
        "report_as_of": report["as_of"], "model_version": report["model_version"],
        "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "cohort_sha256": cohort_sha256,
        "source_artifact_url": f"https://github.com/fatalvayn-dot/us-equity-research/actions/runs/{run_id}",
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.stat().st_size:
        raise ValueError("refusing to overwrite an existing ledger")
    temporary = output.with_suffix(output.suffix + ".building")
    temporary.unlink(missing_ok=True)
    risk_counts = Counter()
    try:
        for index, row in enumerate(rows, 1):
            missing = _json_cell(row["missing_fields"], "missing_fields", list)
            risks = _json_cell(row["risk_flags"], "risk_flags", list)
            weights = _json_cell(row["used_weights"], "used_weights", dict)
            if not PENDING_FLAGS.issubset(set(risks)):
                raise ValueError(row["symbol"] + " lacks explicit pending screening flags")
            if row.get("hard_exclusion"):
                raise ValueError(row["symbol"] + " is excluded and cannot enter the research ledger")
            risk_counts.update(risks)
            ledger.record_research_snapshot(
                temporary, record_id=f"F100-{run_id}-{index:03d}-{row['symbol']}",
                recorded_at=recorded_at, symbol=row["symbol"], issuer_id=row["issuer_id"],
                score_type=row["score_type"], score=row["total_score"],
                coverage_pct=row["data_coverage_pct"], confidence=row["confidence"],
                model_version=row["model_version"], missing_fields=missing,
                risk_flags=risks, used_weights=weights,
                research_disposition="katilim_uygunlugu_bekliyor",
                deferral_reason="Katılım ve alkol faaliyeti taraması doğrulanmadı; yatırım kararı ertelendi.",
                source=source)
        snapshot = ledger.read(temporary)
        head = ledger.verify_chain(snapshot)
        if len(snapshot) != 100 or len({r["symbol"] for r in snapshot}) != 100:
            raise ValueError("ledger verification did not yield 100 unique companies")
        if any(r["investment_decision"] is not None or r["investment_approved"] or r["investment_order"] for r in snapshot):
            raise ValueError("research snapshots must not imply investment approval or orders")
        temporary.replace(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return {
        "ledger": str(output), "records": len(snapshot), "unique_symbols": len({r["symbol"] for r in snapshot}),
        "score_types": dict(counts), "pending_participation_and_alcohol": 100,
        "investment_approved": 0, "orders": 0, "risk_flag_counts": dict(sorted(risk_counts.items())),
        "csv_sha256": source["csv_sha256"], "cohort_sha256": cohort_sha256,
        "artifact_digest": artifact_digest, "chain_head_sha256": head,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-zip", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--artifact-id", required=True, type=int)
    parser.add_argument("--artifact-digest", required=True)
    parser.add_argument("--commit-sha", required=True)
    parser.add_argument("--cohort-sha256", required=True)
    parser.add_argument("--recorded-at", required=True)
    args = parser.parse_args(argv)
    result = build(args.artifact_zip, args.output, run_id=args.run_id,
                   artifact_id=args.artifact_id, artifact_digest=args.artifact_digest,
                   commit_sha=args.commit_sha, cohort_sha256=args.cohort_sha256,
                   recorded_at=args.recorded_at)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        sys.exit(1)
