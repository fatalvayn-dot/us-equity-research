"""Select only a lineage-compatible checkpoint published after the Fresh100 cutover."""
import argparse
from datetime import datetime
import json
import os
import re

from scripts.live_checkpoint import api, require_first_attempt

CUTOVER = "2026-12-07T10:45:00Z"
WORKFLOW = "valuation-live.yml"
STATE = "valuation-source-state"
# All prior legacy runs are outside the new continuation chain.


def select(current, requested="", *, fetch=api):
    data = fetch(f"actions/workflows/{WORKFLOW}/runs?branch=main&created=%3E%3D{CUTOVER}&per_page=100")
    if not isinstance(data.get("workflow_runs"), list) or data.get("total_count", -1) < 0:
        raise ValueError("Değerleme run listesi doğrulanamadı")
    runs = data["workflow_runs"]
    # The API returns newest first; never reach across an incomplete page to boot.
    for run in runs:
        run_id = run["id"]
        if (run_id == current or run.get("head_branch") != "main"
                or run.get("event") not in {"push", "schedule", "workflow_run", "workflow_dispatch"}
                or run.get("status") != "completed"):
            continue
        artifacts = fetch(f"actions/runs/{run_id}/artifacts?per_page=100")
        if len(artifacts["artifacts"]) != artifacts["total_count"]:
            raise ValueError(f"Devam paketi listesi eksik ({run_id}); eski duruma dönülmedi.")
        states = [item for item in artifacts["artifacts"] if item["name"] == STATE]
        if not states:
            continue  # Only a completed, published package can change the checkpoint.
        a = states[0]
        match = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
        if (len(states) != 1 or a.get("expired") is not False or not match
                or run.get("conclusion") != "success"):
            raise ValueError(f"Son devam paketi doğrulanamadı ({run_id}); eski duruma dönülmedi.")
        if requested and requested != str(run_id):
            raise ValueError(f"İstenen paket son doğrulanabilir paket değil ({run_id}); eski duruma dönülmedi.")
        return dict(run_id=run_id, artifact_id=a["id"], digest=match[1],
                    published_day=datetime.fromisoformat(a["created_at"]).date().isoformat())
    if len(runs) != data["total_count"] or requested:
        raise ValueError("İstenen devam zinciri doğrulanamadı; eski duruma dönülmedi.")
    return {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requested", default="")
    args = parser.parse_args()
    require_first_attempt()
    print(json.dumps(select(int(os.environ["GITHUB_RUN_ID"]), args.requested)))


if __name__ == "__main__":
    main()
