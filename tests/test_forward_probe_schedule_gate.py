import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProbeScheduleGateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        tools = {
            "python": "#!/bin/bash\necho 2026-12-07\n",
            "gh": """#!/bin/bash
set -eu
case "$1" in
  api)
    [[ "$*" == *branch=main* && "$*" == *status=success* &&
       "$*" == *'created=>=2026-12-07T21:35:00Z'* ]] || exit 9
    printf '%s\\n' 900 901
    ;;
  run)
    [[ "$3" == 901 && "$*" == *'--name us-market-data-probe'* ]] || exit 9
    cp "$RECEIPT" "${@: -1}/market-probe.json"
    ;;
  *) exit 9 ;;
esac
""",
        }
        for name, body in tools.items():
            path = self.root / name
            path.write_text(body)
            path.chmod(0o755)
        self.proof = dict(mode="sample", status="pass", expected_session="2026-12-07",
                          requested_count=13, successful_count=12, journal_writes=0,
                          market_source_by_symbol={"SPY": "alpaca_sip_daily"})

    def gate(self, **patch):
        path = self.root / "receipt.json"
        path.write_text(json.dumps(self.proof | patch))
        env = os.environ | dict(PATH=f"{self.root}:{os.environ['PATH']}", RECEIPT=str(path),
                                GITHUB_REPOSITORY="owner/repo", GITHUB_RUN_ID="900")
        return subprocess.run(["bash", str(ROOT / "scripts/forward_probe_schedule_gate.sh"),
                               "us-market-data-probe.yml", "us-market-data-probe",
                               "market-probe.json", "sample", "2026-12-07T21:35:00Z", "13"],
                              env=env, text=True, capture_output=True, check=False)

    def test_success_skips_and_ignores_current_run(self):
        result = self.gate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "901")

    def test_missing_or_wrong_evidence_never_skips(self):
        for patch in ({"expected_session": "2026-12-04"}, {"mode": "volume"}, {"status": "fail"},
                      {"requested_count": 667}, {"successful_count": 11},
                      {"market_source_by_symbol": {}}, {"journal_writes": 1}):
            with self.subTest(patch=patch):
                result = self.gate(**patch)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
