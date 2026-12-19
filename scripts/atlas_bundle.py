"""Stage and re-read a complete Atlas bundle before replacing any output."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.atlas_acceptance import accept, publication_guard
from scripts.score_ledger import loads

NAMES = ("Atlas.html", "atlas.json", "state.json")


def inspect_bundle(directory, symbols, session):
    report = loads((directory/"atlas.json").read_bytes())
    state = loads((directory/"state.json").read_bytes())
    page = (directory/"Atlas.html").read_text(encoding="utf-8")
    marker = '<script type="application/json" id="data">'
    if page.count(marker) != 1 or loads(page.split(marker)[1].split("</script>")[0]) != report:
        raise ValueError("Ekran ve rapor aynı pakete ait değil.")
    return accept(report, state, symbols, session)


def isolate(out, prior, daily):
    if out.is_symlink() or any((out/n).is_symlink() for n in NAMES):
        raise ValueError("Sembolik bağlantıya çıktı yazılamaz.")
    old = out/"state.json"
    if old.exists() and old.stat().st_size:
        data = loads(old.read_bytes())
        if data and (not daily or (prior and old.resolve() != prior.resolve())):
            raise ValueError("Arşivli günlük defter başka kipte kullanılamaz.")
        if daily and data:
            return old
    if not daily and prior:
        raise ValueError("Tek şirket ve çevrimdışı rapor ayrı dizin gerektirir.")
    return prior


def publish(out, report, state, html, symbols, daily):
    publication_guard([report,state])
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as directory:
        stage = Path(directory)
        for name, obj in (("atlas.json",report),("state.json",state)):
            (stage/name).write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False),
                                    encoding="utf-8")
        (stage/"Atlas.html").write_text(html, encoding="utf-8")
        if daily:
            inspect_bundle(stage, symbols, report["session"])
        # A handled I/O error restores the complete previous version.
        backups, installed = [], []
        try:
            for name in NAMES:
                if (out/name).exists():
                    (out/name).replace(stage/(name+".old"))
                    backups.append(name)
                (stage/name).replace(out/name)
                installed.append(name)
            return inspect_bundle(out, symbols, report["session"]) if daily else 0
        except Exception:
            for name in installed:
                (out/name).unlink(missing_ok=True)
            for name in backups:
                (stage/(name+".old")).replace(out/name)
            raise
