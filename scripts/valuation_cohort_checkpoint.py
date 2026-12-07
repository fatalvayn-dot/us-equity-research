"""Seal and reconstruct a valuation checkpoint only from its exact financial cohort."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil

from equity_research.batch import BatchStore
from equity_research.evidence_bundle import read_bundle
from equity_research.response_archive import ResponseArchive
from scripts.verify_score_input_cohort import _identities
from scripts.verify_valuation_state import verify as inspect

SIZE = 100
SOURCE_RUN = 46611758147


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, row):
    path.write_text(json.dumps(row, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def rows(data, label):
    return _identities(data.get("companies", []), label)


def pairing(candidates, finance, report):
    sets = {
        "aday": rows(candidates, "Aday listesi"),
        "finansal": rows(finance, "Finansal paket"),
        "degerleme": rows(report, "Değerleme raporu"),
        "devam_plani": rows(report.get("candidate_plan", {}), "Devam planı"),
    }
    expected = sets["aday"]
    matches = {k: len(expected & v) for k, v in sets.items() if k != "aday"}
    counts = {k: len(v) for k, v in sets.items()}
    if len(expected) != SIZE or any(x != expected for x in sets.values()):
        raise ValueError(
            f"Kohort uyuşmazlığı; eski duruma dönülmedi: {json.dumps({'sayilar': counts, 'adayla_eslesme': matches, 'hepsi_eslesen': len(set.intersection(*sets.values()))}, ensure_ascii=False)}"
        )
    return dict(companies=SIZE, cohort_match=True, counts=counts, matches=matches)


def receipt(candidates, finance, state, source_run):
    result = pairing(read(candidates), read(finance), read(state / "report.json"))
    if read(state / "financial-source-run.json") != {"run_id": source_run}:
        raise ValueError("Finansal kaynak run kimliği farklı; eski duruma dönülmedi.")
    return dict(schema_version=1, source_run_id=source_run, **result,
                candidate_sha256=digest(candidates), financial_batch_sha256=digest(finance),
                valuation_report_sha256=digest(state / "report.json"),
                valuation_source_manifest_sha256=digest(state / "source-bundle/manifest.json"))


def seal(candidates, finance, state, source_run, *, write_observations=None, require_observations=None):
    result = receipt(candidates, finance, state, source_run)
    count = inspect(state, write_observations=write_observations, require_observations=require_observations)
    result["verified_source_observations"] = count
    write(state / "cohort-lock.json", result)
    return result


def verify(candidates, finance, state, source_run, *, write_observations=None):
    result = receipt(candidates, finance, state, source_run)
    count = inspect(state, write_observations=write_observations)
    result["verified_source_observations"] = count
    if read(state / "cohort-lock.json") != result:
        raise ValueError("Devam paketinin kohort mührü uyuşmuyor; eski duruma dönülmedi.")
    return result


def bootstrap(candidates, finance, archive, state, source_run):
    # Bind all three sets and the original same-run handoff before writing any
    # operational state. Preserve archive timestamps and rebuild only SQLite.
    if source_run != SOURCE_RUN:
        raise ValueError("Yeniden üretim için sabitlenmemiş kaynak run; eski duruma dönülmedi.")
    check = receipt(candidates, finance, archive, source_run)
    original = read(archive / "cohort-handoff.json")
    required = ("source_run_id", "companies", "cohort_match", "candidate_sha256",
                "financial_batch_sha256", "valuation_report_sha256",
                "valuation_source_manifest_sha256")
    if (original.get("purpose") != "fresh100_same_run_score_handoff"
            or any(check[k] != original.get(k) for k in required)):
        raise ValueError("Arşiv eşleşme makbuzu uyuşmuyor; eski duruma dönülmedi.")

    state.mkdir(parents=True, exist_ok=False)
    try:
        for name in ("report.json", "financial-source-run.json"):
            shutil.copyfile(archive / name, state / name)
        shutil.copytree(archive / "source-bundle", state / "source-bundle")
        with closing(BatchStore(state / "run-lock.sqlite")):
            pass
        with closing(ResponseArchive(state / "sources.sqlite")) as db:
            for response in read_bundle(state / "source-bundle"):
                db.record(response)
        return seal(candidates, finance, state, source_run)
    except Exception:
        shutil.rmtree(state)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("bootstrap", "verify", "seal", "compare"))
    for arg in ("candidates", "finance", "state"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--source-run", type=int, default=SOURCE_RUN)
    parser.add_argument("--observations", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "compare":
            report = args.state / "report.json"
            result = pairing(read(args.candidates), read(args.finance), read(report))
        elif args.mode == "bootstrap":
            result = bootstrap(args.candidates, args.finance, args.archive, args.state, args.source_run)
        elif args.mode == "verify":
            result = verify(args.candidates, args.finance, args.state, args.source_run,
                            write_observations=args.observations)
        else:
            result = seal(args.candidates, args.finance, args.state, args.source_run,
                          require_observations=args.observations)
    except (ValueError, OSError) as exc:
        message = " ".join(str(exc).splitlines())
        print(f"::error::Değerleme kohort kapısı: {message}")
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
