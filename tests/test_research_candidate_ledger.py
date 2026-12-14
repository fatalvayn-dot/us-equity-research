import copy
import unittest
from datetime import datetime,timezone,date,timedelta
from decimal import Decimal as D
from scripts import research_candidate_ledger as m

NOW=datetime(2026,12,14,12,tzinfo=timezone.utc)
def fixture():
    pool=[{"symbol":"X"+str(i),"issuer_id":str(i).zfill(10),"score":90-i,"confidence":"Orta","coverage_pct":80,
           "fcf_percentile":None,"participation":"BELİRSİZ","model":"fresh100-common-core-preliminary-v3",
           "map_version":"literal-v3-legacy","score_session":"2026-12-11"} for i in range(1,21)]
    return {"schema":m.INPUT_SCHEMA,"generated_at":"2026-12-14T11:00:00+00:00","report_sha256":"a"*64,
            "reference_session":"2026-12-11","percentile_scope":"daily","scored_universe":20,
            "daily_scored":20,"ranked":[x["issuer_id"] for x in pool[:10]],"pool":pool}
class CandidateTests(unittest.TestCase):
    def test_deterministic_groups_and_exclusions(self):
        s=fixture();known={s["pool"][0]["issuer_id"]}
        a=m.select(s,NOW,[],lambda x:x["issuer_id"] not in known)
        self.assertEqual([len(a[k]) for k in ("aday","kontrol")],[5,5])
        self.assertEqual(a,m.select(s,NOW,[],lambda x:x["issuer_id"] not in known))
        self.assertNotIn(s["pool"][0],a["aday"]+a["kontrol"])
        self.assertEqual(len({x["issuer_id"] for rows in a.values() for x in rows}),10)
    def test_cooldown_and_hash_chain(self):
        s=fixture();members={x["issuer_id"]:x["symbol"] for x in s["pool"]}
        events=[];m.append_registration(events,s,101,NOW,lambda _:True,members)
        self.assertEqual(len(events[0]["rows"]),10)
        records,results,head=m.verify(events,members)
        self.assertEqual(len(records),10);self.assertFalse(results)
        self.assertEqual(records[0]["entry_session"],"2026-12-14")
        self.assertEqual(records[0]["due_session"],"2027-01-14")
        self.assertFalse(m.append_registration(events,s,101,NOW,lambda _:True,members))
        chosen=m.select(s,NOW+timedelta(days=1),records,lambda _:True)
        self.assertFalse({x["issuer_id"] for x in records}&{x["issuer_id"] for v in chosen.values() for x in v})
        bad=copy.deepcopy(events);bad[0]["rows"][0]["score"]=1
        with self.assertRaises(ValueError):m.verify(bad,members)
    def test_maturity_exact_both_metrics_and_missing(self):
        s=fixture();members={x["issuer_id"]:x["symbol"] for x in s["pool"]}
        events=[];m.append_registration(events,s,101,NOW,lambda _:True,members)
        row=events[0]["rows"][0];e,d=row["entry_session"],row["due_session"]
        after=datetime(2027,1,15,1,tzinfo=timezone.utc)
        result=m.evaluate(row,{e:D(100),d:D(105)},{e:D(100),d:D(105)},after)
        self.assertFalse(result["primary_hit"]);self.assertTrue(result["secondary_hit"])
        result=m.evaluate(row,{e:D(100),d:D("104.999999")},{e:D(100),d:D(104)},after)
        self.assertTrue(result["primary_hit"]);self.assertFalse(result["secondary_hit"])
        result=m.evaluate(row,{e:D(100)},{e:D(100),d:D(105)},after)
        self.assertIsNone(result["primary_hit"]);self.assertIsNone(result["absolute_return_pct"])
        self.assertIsNone(m.evaluate(row,{}, {},NOW))
    def test_publication_guard(self):
        s=fixture();members={x["issuer_id"]:x["symbol"] for x in s["pool"]}
        m.validate_input(s,members)
        for k in ("price","target_price","fair_value","volume","market_cap","provider_response"):
            bad=copy.deepcopy(s);bad["pool"][0][k]=12
            with self.assertRaises(ValueError):m.validate_input(bad,members)
    def test_summary_does_not_count_missing(self):
        summary=m.summary([{"record_type":"aday"},{"record_type":"kontrol"}],
            [{"record_type":"aday","verification":"EKSİK","primary_hit":None,"relative_return_pct":None},
             {"record_type":"kontrol","verification":"DOĞRULANDI","primary_hit":True,"relative_return_pct":"2.0"}])
        self.assertEqual(summary["aday"]["verified"],0)
        self.assertEqual(summary["kontrol"]["primary_success_pct"],100.0)
        self.assertEqual(summary["interpretation"],"anlamlı değil")
if __name__=="__main__":unittest.main()
