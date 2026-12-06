"""Observed partial/recovery semantics with simulated Alpaca outages; no network."""
from datetime import timedelta
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from equity_research.forward_closing import closing_run, closing_deadline, read
from scripts.forward_alpaca import SOURCE
from scripts.forward_closing import collect_primary
from scripts.verify_forward_close_proof import verify
from test_forward_closing import NOW, ForwardClosingTests, score, test_universe


def scenario():
    scores=[score(),score(symbol="MSFT",issuer_id="0000789019")]
    universe=test_universe(scores)
    asked=[]
    proof_info={}
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"US_FORWARD_ENABLE_YAHOO_FALLBACK":"false"}):
        journal=Path(tmp)/"failure-sim.jsonl"
        def run(when, name, available, expected=None):
            def market(targets):
                asked.append(list(targets))
                if expected is not None and set(targets)!=set(expected):
                    raise AssertionError("completion did not isolate missing symbols")
                good = [s for s in targets if s in available]
                report = ForwardClosingTests.market_for(*good,when=when,telemetry=True)
                for f in report["forecasts"]:
                    f["source"]=SOURCE
                report["market_provider_http_counts"]={SOURCE:{"200":int(bool(good)),"429":0,"403":0,
                                                              "503":int(len(good)<len(targets))}}
                report["pending_symbols"]={s:["ALPACA_HTTP_503"] for s in targets if s not in good}
                return collect_primary(when,targets,primary=lambda *_a,**_kw:report,
                                       secondary=lambda *_a,**_kw:(_ for _ in ()).throw(AssertionError("Yahoo must stay off")))
            return closing_run(journal,when,market,run_id=name,scores=scores,universe=universe)
        out=run(NOW,"all-down",[])
        assert out["status"]=="BAŞARISIZ" and not journal.exists(),out["status"]
        proof_info["total_outage"]={"status":out["status"],"writes":0,"http":out["market_provider_http_counts"]}
        out=run(NOW+timedelta(minutes=5),"partial",["SPY"])
        assert out["status"]=="KISMİ" and out["missing_shadow_symbols"]==["AAPL","MSFT"]
        assert verify(journal,out,require_market_telemetry=True)==4
        proof_info["partial"]={"status":out["status"],"observed":1,"target":3,"missing":out["missing_shadow_symbols"]}
        prefix=journal.read_bytes()
        retry=run(NOW+timedelta(minutes=10),"still-out",[],["AAPL","MSFT"])
        assert retry["status"]=="ATLANDI" and journal.read_bytes()==prefix and retry["missing_shadow_count"]==2
        late=run(closing_deadline(NOW.date()),"late",["AAPL","MSFT"],[])
        assert late["status"]=="ATLANDI" and journal.read_bytes()==prefix and len(asked)==3
        proof_info["retry_still_out"]={"status":retry["status"],"attempted_only":asked[-1],"appended":0}
        proof_info["outside_window"]={"status":late["status"],"provider_requests":0,"appended":0}
        fixed=run(NOW+timedelta(minutes=30),"recovered",["AAPL","MSFT"],["AAPL","MSFT"])
        assert fixed["status"]=="BAŞARILI" and fixed["event_type"]=="closing_completion"
        assert fixed["session_completed_run_id"]=="recovered" and fixed["missing_shadow_count"]==0
        appended=verify(journal,fixed,append_prefix=prefix,require_market_telemetry=True)
        assert appended==3 and fixed["score_snapshot_count"]==0 and journal.read_bytes().startswith(prefix)
        proof_info["recovered"]={"status":fixed["status"],"attempted_only":asked[-1],"appended_shadows":2,
           "closing_completion":1,"snapshots_added":0,"hash_chain_verified":True,"verified_append_events":appended,
           "session_completed_run_id":fixed["session_completed_run_id"]}
        old=journal.read_bytes()
        dup=run(NOW+timedelta(minutes=45),"dup",["AAPL","SPY","MSFT"],[])
        assert dup["status"]=="DEGISIKLIK_YOK" and old==journal.read_bytes() and len(asked)==4
        proof_info["verified_duplicate"]={"status":dup["status"],"provider_requests":0}
    return dict(synthetic_provider_failure=True,**proof_info)


class AlpacaOutageTests(unittest.TestCase):
    def test_single_source_outage_and_recovery(self):
        self.assertTrue(scenario()["recovered"]["hash_chain_verified"])


if __name__=="__main__":
    print(json.dumps(scenario(),ensure_ascii=False,indent=2))
