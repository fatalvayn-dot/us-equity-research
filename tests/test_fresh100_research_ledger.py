import csv
import gzip
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from equity_research.advice_ledger import read, verify_chain
from scripts.build_fresh100_research_ledger import build


class Fresh100ResearchLedgerTests(unittest.TestCase):
    def make_artifact(self, root, count=100):
        csv_io = io.StringIO()
        fields = ['symbol', 'issuer_id', 'score_type', 'total_score', 'data_coverage_pct',
                  'confidence', 'model_version', 'missing_fields', 'risk_flags', 'used_weights', 'hard_exclusion']
        writer = csv.DictWriter(csv_io, fieldnames=fields)
        writer.writeheader()
        for i in range(count):
            writer.writerow(dict(symbol=f'T{i:03d}', issuer_id=f'{i + 1:010d}',
                score_type='full' if i < 8 else 'preliminary', total_score='50.5',
                data_coverage_pct='40', confidence='low', model_version='test-v1',
                missing_fields='["revenue"]',
                risk_flags='["participation_screen_pending", "alcohol_activity_screen_pending"]',
                used_weights='{"risk":"100"}', hard_exclusion=''))
        report = dict(as_of='2026-12-03T08:53:38.581728+00:00', model_version='test-v1',
            summary=dict(candidates=100, full_score_companies=8, preliminary_score_companies=92, excluded_companies=0),
            mvp_accepted=False, hundred_active_common_shares_accepted=False)
        path = Path(root) / 'artifact.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('scoring/companies.csv', csv_io.getvalue().encode())
            archive.writestr('scoring/report.json.gz', gzip.compress(json.dumps(report).encode(), mtime=0))
        digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
        return path, digest

    def test_builds_100_unique_hash_chained_non_advisory_rows(self):
        with tempfile.TemporaryDirectory() as root:
            archive, digest = self.make_artifact(root)
            output = Path(root) / 'ledger.jsonl'
            result = build(archive, output, run_id=47063947786, artifact_id=15700838071,
                artifact_digest=digest, commit_sha='a' * 40, cohort_sha256='b' * 64,
                recorded_at='2026-12-03T11:51:27+00:00')
            rows = read(output)
            self.assertEqual(len(rows), 100)
            self.assertEqual(len({row['symbol'] for row in rows}), 100)
            self.assertEqual(verify_chain(rows), result['chain_head_sha256'])
            self.assertEqual(result['score_types'], {'full': 8, 'preliminary': 92})
            self.assertEqual(result['pending_participation_and_alcohol'], 100)
            self.assertTrue(all(row['investment_decision'] is None for row in rows))
            self.assertTrue(all(row['investment_approved'] is False for row in rows))
            self.assertTrue(all(row['investment_order'] is False for row in rows))
            self.assertTrue(all(row['participation_status'] == 'pending' for row in rows))
            self.assertTrue(all(row['alcohol_screen_status'] == 'pending' for row in rows))
            self.assertTrue(all(row['research_decision'] == 'inceleme_ertelendi' for row in rows))

    def test_rejects_duplicate_or_unscreened_input(self):
        for mutation in ('duplicate', 'missing-risk'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as root:
                archive, _ = self.make_artifact(root)
                with zipfile.ZipFile(archive) as source:
                    csv_bytes = source.read('scoring/companies.csv')
                    report_bytes = source.read('scoring/report.json.gz')
                text = csv_bytes.decode()
                lines = text.splitlines()
                if mutation == 'duplicate':
                    lines[2] = lines[1]
                else:
                    lines[1] = lines[1].replace('participation_screen_pending', 'screen_not_run')
                new_csv = ('\n'.join(lines) + '\n').encode()
                with zipfile.ZipFile(archive, 'w') as target:
                    target.writestr('scoring/companies.csv', new_csv)
                    target.writestr('scoring/report.json.gz', report_bytes)
                digest = 'sha256:' + hashlib.sha256(archive.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):
                    build(archive, Path(root) / 'ledger.jsonl', run_id=47063947786,
                        artifact_id=15700838071, artifact_digest=digest, commit_sha='a' * 40,
                        cohort_sha256='b' * 64, recorded_at='2026-12-03T11:51:27+00:00')


if __name__ == '__main__':
    unittest.main()
