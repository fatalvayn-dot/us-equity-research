"""Resume from this workflow's most recent published artifact on this branch."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess

from scripts.atlas_model import verify
from scripts.score_ledger import loads
from scripts.us_market_data_probe import completed_session


def api(path):
    return loads(subprocess.check_output(["gh", "api", "repos/{owner}/{repo}/actions/"+path]))


def restore():
    branch = os.environ["GITHUB_REF_NAME"]
    workflow = api("runs/"+os.environ["GITHUB_RUN_ID"])["workflow_id"]
    runs = api(f"workflows/{workflow}/runs?branch={branch}&per_page=100")
    for r in runs["workflow_runs"]:
        if (r["head_branch"] != branch or r["event"] not in ("push", "schedule", "workflow_dispatch")
                or r["head_repository"]["full_name"] != os.environ["GITHUB_REPOSITORY"]
                or r["status"] != "completed"):
            continue
        artifacts = api(f"runs/{r['id']}/artifacts")["artifacts"]
        match = [a for a in artifacts if a["name"] == "atlas-us"]
        if not match:
            continue
        if len(match) != 1 or match[0]["expired"]:
            raise ValueError("Önceki pilot kaydı kullanılamıyor.")
        subprocess.run(["gh", "run", "download", str(r["id"]), "-n", "atlas-us",
                        "-D", "build/previous"], check=True)
        state = loads(Path("build/previous/state.json").read_bytes())
        verify(state)
        if state and state[-1]["hash"] != loads(Path("build/previous/atlas.json").read_bytes())["chain"]:
            raise ValueError("Önceki rapor ile defter uyuşmuyor.")
        session = completed_session(datetime.now(timezone.utc))[0].isoformat()
        if any(e["id"] == session for e in state) and r["conclusion"] == "success":
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                print("skip=true", file=out)
            print("Günlük tahmin zaten kayıtlı.", r["id"])
            return
        Path("build/atlas").mkdir(exist_ok=True)
        Path("build/previous/state.json").replace("build/atlas/state.json")
        return
    if runs["total_count"] >= 100:
        raise ValueError("Pilot geçmişi bulunamadı. Sıfırlama yapılmadı.")


if __name__ == "__main__":
    restore()
