"""Resume from this workflow's most recent published artifact on this branch."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess

from scripts.atlas_acceptance import accept
from scripts.atlas_pilot import PILOT
from scripts.atlas_model import verify
from scripts.score_ledger import loads
from scripts.us_market_data_probe import completed_session


def api(path):
    return loads(subprocess.check_output(["gh", "api", "repos/{owner}/{repo}/actions/"+path]))


SEED_RUN = 50103158072
SEED_HASH = "1f781cc90d3edf6d33a47c9c4c001b16bba7d41ee8a310928aaca0e1f3ded958"


def check_seed(state):
    verify(state)
    if not state or state[0]["hash"] != SEED_HASH:
        raise ValueError("İlk ileri tarihli tahmin seti doğrulanamadı.")


def restore():
    branch = os.environ["GITHUB_REF_NAME"]
    workflow = api("runs/"+os.environ["GITHUB_RUN_ID"])["workflow_id"]
    runs = api(f"workflows/{workflow}/runs?branch={branch}&per_page=100")
    for r in runs["workflow_runs"]:
        if (r["head_branch"] != branch or r["event"] not in ("push", "schedule", "workflow_dispatch")
                or r["head_repository"]["full_name"] != os.environ["GITHUB_REPOSITORY"]
                or r["status"] != "completed" or r["conclusion"] != "success"):
            continue
        artifacts = api(f"runs/{r['id']}/artifacts")["artifacts"]
        match = [a for a in artifacts if a["name"] == "atlas-us"]
        if not match:
            # Only a successful same-day skip can omit its own artifact.
            jobs = api(f"runs/{r['id']}/jobs")["jobs"]
            if any(step["name"] == "Günlük tarama" and step["conclusion"] == "skipped"
                   for job in jobs for step in job["steps"]):
                continue
            raise ValueError("Başarılı taramanın paketi eksik. Geçmiş sıfırlanmadı.")
        if len(match) != 1 or match[0]["expired"]:
            raise ValueError("Önceki pilot kaydı kullanılamıyor.")
        subprocess.run(["gh", "run", "download", str(r["id"]), "-n", "atlas-us",
                        "-D", "build/previous"], check=True)
        state = loads(Path("build/previous/state.json").read_bytes())
        check_seed(state)
        report = loads(Path("build/previous/atlas.json").read_bytes())
        source_day = completed_session(datetime.fromisoformat(r["run_started_at"]))[0].isoformat()
        accept(report, state, PILOT, source_day)
        session = completed_session(datetime.now(timezone.utc))[0].isoformat()
        if source_day > session:
            raise ValueError("Gelecek tarihli paket.")
        if source_day == session:
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                print("skip=true", file=out)
            print("Günlük tahmin zaten kayıtlı.", r["id"])
            return
        Path("build/atlas").mkdir(exist_ok=True)
        Path("build/previous/state.json").replace("build/atlas/state.json")
        return
    if runs["total_count"] >= 100:
        raise ValueError("Pilot geçmişi bulunamadı. Sıfırlama yapılmadı.")
    # First main execution carries over the original immutable pilot cohort.
    subprocess.run(["gh", "run", "download", str(SEED_RUN), "-n", "atlas-us",
                    "-D", "build/previous"], check=True)
    seed = Path("build/previous/state.json")
    state = loads(seed.read_bytes())
    check_seed(state)
    accept(loads(Path("build/previous/atlas.json").read_bytes()), state, PILOT, "2026-12-16")
    if len(state) != 1:
        raise ValueError("Beklenmeyen ilk kayıt.")
    Path("build/atlas").mkdir(exist_ok=True)
    seed.replace("build/atlas/state.json")


if __name__ == "__main__":
    restore()
