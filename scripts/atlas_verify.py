"""Read-only bundle audit. Only counters and stable codes are printed."""
import argparse
import json
from pathlib import Path


def warnings(report):
    rows = report["rows"]
    issues = {
        "HISTORY_GAP": len(report["gaps"]),
        "STALE_SCORE": sum(not r["fresh"] for r in rows),
        "CARD_GAP": sum(not r.get("card",{}).get("sourced") for r in rows),
        "VALUE_WAIT": sum(r.get("sectorView",{}).get("waiting",False) for r in rows),
        "VALUE_GAP": sum(not any(m["ratioPct"] is not None for m in r.get("sectorView",{}).get("metrics",[]))
                         for r in rows),
        "MODEL_GAP": sum(not r["focus"] for r in rows),
        "ENTRY_GAP": sum(b.get("phase") == "Giriş verisi eksik" for b in report["books"]),
        "EXIT_GAP": sum(b.get("phase") == "Çıkış verisi eksik" for b in report["books"]),
        "EVENT_REJECTED": report.get("availability",{}).get("rejected",0),
        "OVERDUE": report["overdue"],
    }
    for item in ("news", "macro"):
        issues[item.upper()+"_OFFLINE"] = sum(
            r.get("context",{}).get(item+"Status","Kaynak bağlı değil") == "Kaynak bağlı değil" for r in rows)
    return {k:n for k,n in issues.items() if n}


def audit(path, session):
    from scripts.atlas_bundle import inspect_bundle, NAMES
    from scripts.atlas_pilot import PILOT, render
    from scripts.atlas_restore import check_seed
    from scripts.score_ledger import loads
    from scripts.atlas_books import book_report

    if path.is_symlink() or any((path/n).is_symlink() for n in NAMES):
        raise ValueError("Bağlantı kabul edilmiyor.")
    state = loads((path/"state.json").read_bytes())
    check_seed(state)
    from scripts.atlas_acceptance import history
    n = inspect_bundle(path, PILOT, session)
    report = loads((path/"atlas.json").read_bytes())
    if report["version"] == "atlas-2":
        if report["books"] != book_report(state,session):
            raise ValueError("Sepet mutabakatı başarısız.")
        if render(report) != (path/"Atlas.html").read_text(encoding="utf-8"):
            raise ValueError("Ekran sürümü uyuşmuyor.")
    elif report["version"] != "atlas-1":
        raise ValueError("Üretim sürümü doğrulanmadı.")
    report["gaps"] = history(state,PILOT)[1]
    return dict(status="RECORD_VERIFIED", session=session, records=n, pending=report["pending"],
                completed=report["total"], warnings=warnings(report))


def main(argv=None):
    cli = argparse.ArgumentParser()
    cli.add_argument("--package",type=Path,required=True)
    cli.add_argument("--session",required=True)
    args = cli.parse_args(argv)
    try:
        print(json.dumps(audit(args.package,args.session),allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError, ArithmeticError, AttributeError, IndexError):
        print('{"status":"REJECTED","records":0}')
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
