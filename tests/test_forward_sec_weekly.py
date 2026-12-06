import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.us_forward_sec_weekly import (
    CHECKS, CRITICAL, canonical, compare, cumulative, digest, metrics, pick, verify,
    verify_data, wilson95,
)


def issuer(n):
    return dict(issuer_id=f"{n:010d}",symbol=f"T{n:02d}",sector=f"sector_{n%10}")


def sample(week="2026-12-14",cutoff="2026-12-13",skip=()):
    rows=[issuer(i) for i in range(1,61)]
    return pick(week,cutoff,rows,rows,set(skip))


def reference(plan):
    ref=dict(schema="sec-risk-weekly-reference-v1",week=plan["week"],
             risk_as_of=plan["risk_as_of"],rows=[])
    for r in plan["rows"]:
        labels={k:dict(state="unknown",note="No signed evidence") for k in CHECKS}
        labels["late_filing"]=dict(state="clear",note="Trailing evidence reviewed",
                                   sources=["https://data.sec.gov/submissions/CIK0000000002.json"])
        ref["rows"].append(dict(r,checks=labels))
    ref["rows"][0]["checks"]["share_classes"]=dict(state="flagged",note="Classes A and B",
        sources=["https://www.sec.gov/Archives/edgar/data/20/123456789/file.htm"])
    return ref


class WeeklyTest(unittest.TestCase):
    def test_fixed_sampling_disjoint_by_issuer_including_aliases(self):
        rows=[issuer(i) for i in range(1,61)]+[dict(issuer(1),symbol="ZZZZ")]
        r=pick("2026-12-07","2026-12-06",rows,rows,set())
        self.assertEqual(r,pick(r["week"],r["risk_as_of"],list(reversed(rows)),rows,set()))
        got={x["issuer_id"] for x in r["rows"]}
        nxt=sample(skip=got)
        self.assertFalse(got & {x["issuer_id"] for x in nxt["rows"]})
        self.assertEqual(len({x["sector"] for x in nxt["rows"]}),10)

    def test_no_fabricated_coverage(self):
        rows=[issuer(i) for i in range(1,61)]
        with self.assertRaisesRegex(ValueError,"exhausted"):
            pick("2026-12-07","2026-12-06",rows,rows,{r["issuer_id"] for r in rows[:41]})
        rows=[dict(r,sector="one") for r in rows]
        with self.assertRaisesRegex(ValueError,"sector"):
            pick("2026-12-07","2026-12-06",rows,rows,set())

    def test_precommit_hash_rejects_mutation_and_invalid_labels(self):
        plan=sample()
        ref=reference(plan)
        raw=canonical(ref)
        self.assertEqual(verify_data(plan,raw,digest(raw)),ref)
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            verify_data(plan,raw+b"\n",digest(raw))
        ref["rows"][0]["checks"]["late_filing"]["sources"]=["https://sec.gov.example/pretending"]
        raw=canonical(ref)
        with self.assertRaisesRegex(ValueError,"primary SEC"):
            verify_data(plan,raw,digest(raw))

    def test_git_requires_strict_ancestor_and_matching_snapshot(self):
        plan=sample()
        raw=canonical(reference(plan))
        docs={"plan.json":canonical(plan),"reference.json":raw,"reference.sha256":digest(raw).encode()}
        git_calls=[]
        def fake_git(*args):
            git_calls.append(args)
            return docs[args[-1].rsplit("/",1)[-1]] if args[0]=="show" else b""
        def fake_file(path):
            return docs[path.name]
        prior,run="1"*40,"2"*40
        with patch("scripts.us_forward_sec_weekly.git",fake_git),patch.object(Path,"read_bytes",fake_file):
            with self.assertRaisesRegex(ValueError,"distinct"):
                verify(plan["week"],prior,prior)
            doc,hash_=verify(plan["week"],prior,run)
            self.assertEqual(hash_,digest(raw))
            self.assertEqual(doc,reference(plan))
        self.assertIn(("merge-base","--is-ancestor",prior,run),git_calls)

    def test_wilson_and_unknown_denominators(self):
        ref=reference(sample())
        auto={r["symbol"]:{} for r in ref["rows"]}
        row=ref["rows"][0]
        auto[row["symbol"]]["share_classes"]={"state":"flagged"}
        auto[row["symbol"]]["late_filing"]={"state":"flagged"}
        auto[row["symbol"]]["trading_halt"]={"state":"flagged"}  # reference unknown
        counts,_=compare(ref,auto)
        self.assertEqual(metrics(counts["info"])["recall"]["numerator"],1)
        self.assertEqual(metrics(counts["critical"])["false_positive"]["denominator"],1)
        self.assertEqual(metrics(counts["critical"])["negative_unresolved"]["numerator"],19)
        self.assertAlmostEqual(wilson95(1,1)[0],.20654931437723745)
        self.assertIsNone(wilson95(0,0))

    def test_cumulative_keeps_versions_and_rejects_repeated_issuers(self):
        def receipt(plan,d):
            r=reference(plan)
            auto={row["symbol"]:{} for row in r["rows"]}
            counts,_=compare(r,auto)
            return dict(schema="sec-risk-weekly-receipt-v1",week=plan["week"],
                        reference_commit="1"*40,run_commit="2"*40,reference_sha256="3"*64,
                        detector_sha256=d*64,issuer_ids=[x["issuer_id"] for x in plan["rows"]],counts=counts)
        one=sample()
        first=receipt(one,"a")
        later=sample("2026-12-21","2026-12-20",[x["issuer_id"] for x in one["rows"]])
        second=receipt(later,"b")
        r=cumulative([first,second])
        self.assertEqual(r["issuers"],40)
        self.assertEqual(r["totals_all_versions"]["all"]["reference_positives"],2)
        self.assertEqual(len(r["by_detector"]),2)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            cumulative([first,dict(second,issuer_ids=first["issuer_ids"])])


if __name__=="__main__":
    unittest.main()
