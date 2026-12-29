from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from scripts import atlas_core_iex as gate, atlas_shadow_run as runner, atlas_scale as scale
from scripts.atlas_shadow_fixture import Sample
from scripts.atlas_shadow_iex import sessions


def pair():
    ids = {s: row[0] for s, row in scale.manifest().items() if s in scale.CORE}
    records = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i, day in enumerate(("2026-12-28", "2026-12-29")):
            sample = Sample(day)
            now = sample.now()
            proof = dict(session=day, run=i+1, source=gate.SOURCE, mode="observed",
                         event="schedule", status="success", private=True, authorized=True,
                         namespace="atlas-25-iex", durable=True, membersDigest=gate.digest(ids),
                         prior=records[-1]["digest"] if records else "0"*64,
                         firstSeen=now.isoformat(), lastSeen=now.isoformat(),
                         calendarDigest=gate.digest(sessions(day)))
            bars = {s: dict.fromkeys(sample.days, 1.) for s in [*ids, "SPY"]}
            inputs = dict(scores=gate.digest(sample.scores), forward=gate.digest(proof))
            with patch.object(scale.pilot, "VERSION", gate.VERSION), patch.object(
                    scale.pilot, "sources", return_value=(ids, sample.scores, {}, inputs)), patch.object(
                    scale.pilot, "collect_bars", return_value=(bars, {}, {}, 0)), patch.object(
                    scale.pilot, "datetime") as clock, patch.dict(scale.os.environ,
                    SEC_USER_AGENT="fixture", clear=True), patch.object(scale.CardReader, "get",
                    side_effect=scale.lab.documents), patch("socket.socket.connect", side_effect=AssertionError):
                clock.now.return_value = now
                scale.pilot.run(root, root/"out", live=True)
            report, state = [scale.loads((root/"out"/n).read_bytes()) for n in ("atlas.json", "state.json")]
            fingerprint = gate.digest([report, state])
            records.append(dict(report=report, state=state, proof=proof,
                                stored=(now+timedelta(seconds=1)).isoformat(),
                                reopened=(now+timedelta(seconds=2)).isoformat(),
                                digest=fingerprint, readDigest=fingerprint))
    return records


class CoreAdmission(TestCase):
    def test_pair_structure_cannot_authorize_client(self):
        records = pair()
        target = "2026-12-30"
        self.assertEqual(gate.validate_pair(records, target), gate.digest(records))
        host = Mock()
        for batch in (records, records[:1], [], records[::-1]):
            host.iex_core_pair.return_value = batch
            with self.assertRaises(ValueError):
                runner.observe(target, enabled=True, observer=host)
        host.authorized_headers.assert_not_called()
        host.verified_inputs.assert_not_called()
        host.private_checkpoint.assert_not_called()
        for change in (dict(mode="synthetic"), dict(private=False), dict(source="alpaca_sip_daily"),
                       dict(status="skipped"), dict(run=1), dict(durable=False)):
            with patch.dict(records[1]["proof"], change), self.assertRaises(ValueError):
                gate.validate_pair(records, target)
        records[1]["readDigest"] = "changed"
        with self.assertRaises(ValueError):
            gate.validate_pair(records, target)

    def test_iex_share_proof(self):
        day = scale.date(2026,12,28)
        raw = {str(day): (Decimal(1),)}
        proof = dict(price=dict(value=Decimal(1), source="alpaca_sip_daily"),
                     disclosed_shares=dict(value=10, source="sec_edgar"))
        args = (None,None,None,None,day,raw,{}, {})
        with patch.object(gate, "valuation_operand", return_value=(proof,None)):
            with self.assertRaises(ValueError):
                gate.iex_operand(*args, source="alpaca_sip_daily")
            self.assertEqual(gate.iex_operand(*args, source=gate.SOURCE)[0]["price"]["source"], gate.SOURCE)
            proof["disclosed_shares"]["source"] = "unknown"
            self.assertIsNone(gate.iex_operand(*args, source=gate.SOURCE)[0])
            proof["disclosed_shares"]["source"] = "sec_edgar"
            proof["price"]["value"] = Decimal(2)
            self.assertIsNone(gate.iex_operand(*args, source=gate.SOURCE)[0])
