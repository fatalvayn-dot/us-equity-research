from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import atlas_pilot as pilot, atlas_sector as sector


class SipGuard(unittest.TestCase):
    def test_schedule_command_stops_before_sources_even_with_flags(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root/"state.json"
            state.write_bytes(b"immutable")
            env = dict(PYTHONPATH="src:.", PYTHONDONTWRITEBYTECODE="1",
                       ATLAS_SIP_APPROVED="true", ALPACA_API_KEY_ID="fixture")
            result = subprocess.run([sys.executable, "-m", "scripts.atlas_pilot", "--live",
                                     "--root", str(root), "--out", str(root)],
                                    env=env, capture_output=True, text=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ATLAS_SIP_UNVERIFIED", result.stderr)
            self.assertEqual(list(root.iterdir()), [state])
            self.assertEqual(state.read_bytes(), b"immutable")
            self.assertEqual(result.stdout, "")

    def test_price_and_both_valuation_routes_make_zero_calls(self):
        with patch("scripts.forward_alpaca.fetch") as request, patch("socket.socket.connect") as network:
            with self.assertRaisesRegex(PermissionError, "ATLAS_SIP_UNVERIFIED"):
                pilot.collect_bars(["SPY"], "2026-12-21")
            for mode in ("raw", "split"):
                with self.assertRaisesRegex(PermissionError, "ATLAS_SIP_UNVERIFIED"):
                    sector.market_basis(["SPY"], "2026-12-21", mode)
            request.assert_not_called()
            network.assert_not_called()
