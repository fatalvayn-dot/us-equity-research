"""All health-check tests use fixtures, no external provider calls."""
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from scripts import dependency_health_check as health

NOW = datetime(2026,12,11,12,tzinfo=timezone.utc)
ENV = {"ALPACA_API_KEY_ID":"fixture-key", "ALPACA_API_SECRET_KEY":"fixture-secret",
       "SEC_USER_AGENT":"fixture-agent private@example.invalid", "GH_TOKEN":"fixture-token"}


class DependencyHealthTests(unittest.TestCase):
    def test_frozen_roster_has_exact_667_targets(self):
        roster = health.frozen_roster(NOW)
        self.assertEqual(len(roster),667)
        self.assertEqual(roster, sorted(set(roster)))
        self.assertIn("SPY",roster)

    def test_alpaca_all_targets_and_receipts_without_raw_prices_or_secrets(self):
        roster = sorted(["SPY"]+[f"T{i:03}" for i in range(666)])
        def collector(symbols, session, **kw):
            self.assertEqual(symbols,roster)
            self.assertEqual(session,"2026-12-10")
            self.assertEqual(kw["credentials"],("fixture-key","fixture-secret"))
            kw["receipts"].append({"batch_index":1,"symbols":symbols[:50],"http_status":200,
                "validated":False,"validation_failed":True,"error_code":"ALPACA_GECERSIZ_FIYAT",
                "exception_type":"InvalidResponse","error_message":"fixture-secret",
                "body_prefix":"private@example.invalid","request_index":1,"page_index":1,"split_depth":0})
            bars = {s:{session:987654.32, **{f"past{i}":1 for i in range(21)}} for s in symbols}
            return bars,{symbols[0]:"ALPACA_GECERSIZ_FIYAT"},{"200":13,"401":0,"403":0,"429":0},2.0
        result = health.alpaca_check(NOW,ENV,roster_loader=lambda _:roster,collector=collector)
        self.assertEqual(result["status"],"HATA")
        e=result["evidence"]
        self.assertEqual(e["requested_count"],667)
        self.assertEqual(e["successful_count"],666)
        self.assertEqual(e["pending_symbols"],{roster[0]:"ALPACA_GECERSIZ_FIYAT"})
        self.assertEqual(e["failed_batch_indices"],[1])
        self.assertEqual(e["batch_receipts"][0]["http_status"],200)
        dumped=json.dumps(result)
        for secret in ("fixture-key","fixture-secret","private@example.invalid","987654.32"):
            self.assertNotIn(secret,dumped)

    def test_alpaca_missing_credentials_never_calls_provider(self):
        r=health.alpaca_check(NOW,{},roster_loader=lambda _:self.fail("roster"),
                             collector=lambda *a,**k:self.fail("network"))
        self.assertEqual(r["status"],"YAPILAMADI")

    def test_sec_five_identity_and_expected_keys(self):
        calls=[]
        def get(url, headers, **kw):
            calls.append(url)
            self.assertEqual(headers["User-Agent"],ENV["SEC_USER_AGENT"])
            cik=int(url.rsplit("CIK",1)[1].split(".")[0])
            return 200,json.dumps({"cik":cik,"entityName":"fixture-agent private@example.invalid",
                                  "facts":{"us-gaap":{"Revenue":{}},"dei":{}}}).encode(),None,False
        r=health.sec_check(ENV,get=get,wait=lambda _:None)
        self.assertEqual(r["status"],"ÇALIŞIYOR")
        self.assertEqual(len(calls),5)
        self.assertEqual(r["evidence"]["successful_count"],5)
        self.assertTrue(all(x["http_status"]==200 and x["response_bytes"]>0 for x in r["evidence"]["rows"]))
        self.assertNotIn("private@example.invalid",json.dumps(r))

    def test_sec_429_stops_without_retry_or_exposing_header(self):
        calls=[]
        def get(*a,**kw):
            calls.append(True)
            return 429,b"fixture-secret","120",False
        r=health.sec_check(ENV,get=get,wait=lambda _:None)
        self.assertEqual(r["status"],"HATA")
        self.assertEqual(len(calls),1)
        self.assertEqual(r["evidence"]["rows"][0]["http_status"],429)
        self.assertEqual(r["evidence"]["rows"][0]["retry_after_seconds"],120)
        self.assertEqual(r["evidence"]["rows"][1]["status"],"YAPILAMADI")
        self.assertNotIn("fixture-secret",json.dumps(r))

    def test_sec_invalid_shape_and_transport_are_distinct(self):
        calls=[]
        def get(*a,**kw):
            calls.append(True)
            if len(calls)==1:
                return 200,b'{"facts":{}}',None,False
            raise URLError("fixture-secret")
        r=health.sec_check(ENV,get=get,wait=lambda _:None)
        self.assertEqual(r["status"],"HATA")
        self.assertEqual(r["evidence"]["rows"][0]["error_type"],"INVALID_COMPANYFACTS")
        self.assertEqual(r["evidence"]["rows"][1]["error_type"],"URLError")
        self.assertNotIn("fixture-secret",json.dumps(r))

    def test_yahoo_requires_both_flags_and_stops_on_rate_limit(self):
        for env in ({},{"US_FORWARD_ENABLE_YAHOO_FALLBACK":"true"},{"US_FORWARD_VOLUME_AUTHORIZED":"true"}):
            r=health.yahoo_check(NOW,env,get=lambda *a,**kw:self.fail("network"))
            self.assertEqual(r["status"],"YAPILAMADI")
        calls=[]
        def get(symbol, session, **kw):
            calls.append(symbol)
            raise HTTPError("https://example.invalid",429,"fixture-secret",None,io.BytesIO(b"fixture-secret"))
        r=health.yahoo_check(NOW,{"US_FORWARD_ENABLE_YAHOO_FALLBACK":"true",
                                  "US_FORWARD_VOLUME_AUTHORIZED":"true"},get=get,wait=lambda _:None)
        self.assertEqual(r["status"],"HATA")
        self.assertEqual(len(calls),1)
        self.assertEqual(r["evidence"]["rows"][0]["http_status"],429)
        self.assertNotIn("fixture-secret",json.dumps(r))

    def test_secret_status_only_names_and_presence(self):
        s=health.secret_check(ENV)
        self.assertEqual(s["evidence"]["ALPACA_API_KEY_ID"],"tanımlı")
        self.assertEqual(health.secret_check({})["evidence"]["SEC_USER_AGENT"],"tanımsız")
        for secret in ENV.values():
            self.assertNotIn(secret,json.dumps(s,ensure_ascii=False))

    def test_artifact_roundtrip_hash_and_missing_download(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"health-report.json"; q=Path(d)/"download.json"
            p.write_bytes(b'{"fixture":1}'); q.write_bytes(p.read_bytes())
            self.assertEqual(health.artifact_check(p,q,"success","success")["status"],"ÇALIŞIYOR")
            q.write_bytes(b"changed")
            self.assertEqual(health.artifact_check(p,q,"success","success")["status"],"HATA")
            self.assertEqual(health.artifact_check(p,q,"failure","skipped")["status"],"HATA")

    def test_issue_read_does_not_claim_write_permission(self):
        calls=[]
        def get(url, headers, **kw):
            calls.append(url)
            self.assertEqual(headers["Authorization"],"Bearer fixture-token")
            return 200,b'[{"body":"fixture-secret"}]',None,False
        rows=health.issue_check(ENV,get=get)
        self.assertEqual(len(calls),1)
        self.assertEqual(rows[0]["status"],"ÇALIŞIYOR")
        self.assertEqual(rows[1]["status"],"YAPILAMADI")
        self.assertNotIn("fixture-secret",json.dumps(rows))

    def test_live_ledger_read_does_not_push(self):
        sha="a"*40
        calls=[]
        def git(*args,**kw):
            calls.append(args)
            if args[0]=="ls-remote": return 0,(sha+"\trefs/heads/us-forward-ledger\n").encode()
            if args[0]=="fetch": return 0,b""
            if args[0]=="rev-parse": return 0,sha.encode()
            if args[0]=="show": return 0,b'{"secret":"fixture-secret"}\n{}\n'
            self.fail(args)
        r=health.live_ledger_check(git=git)
        self.assertEqual(r["status"],"ÇALIŞIYOR")
        self.assertEqual(r["evidence"]["line_count"],2)
        self.assertEqual(r["evidence"]["commit"],sha)
        self.assertFalse(any(x[0]=="push" for x in calls))
        self.assertNotIn("fixture-secret",json.dumps(r))

    def test_dryrun_push_is_only_to_fixed_isolated_ref(self):
        old="a"*40; new="b"*40; tree="c"*40; blob="d"*40
        calls=[]; pushed=False; written=None
        def git(*args,**kw):
            nonlocal pushed,written
            calls.append(args)
            if args[0]=="ls-remote":
                return 0,((new if pushed else old)+"\trefs/heads/us-forward-ledger-dryrun\n").encode()
            if args[0]=="fetch": return 0,b""
            if args[0]=="rev-parse": return 0,(new if pushed else old).encode()
            if args[0]=="ls-tree": return 0,b""
            if args[0] in ("read-tree","update-index"): return 0,b""
            if args[0]=="hash-object":
                written=kw["data"]; return 0,blob.encode()
            if args[0]=="write-tree": return 0,tree.encode()
            if args[0]=="commit-tree": return 0,new.encode()
            if args[0]=="push":
                self.assertEqual(args,("push","origin",new+":refs/heads/us-forward-ledger-dryrun"))
                pushed=True; return 0,b""
            if args[0]=="show": return 0,written
            self.fail(args)
        r=health.dryrun_check("123","1",git=git)
        self.assertEqual(r["status"],"ÇALIŞIYOR")
        self.assertEqual(r["evidence"]["commit"],new)
        self.assertEqual(sum(x[0]=="push" for x in calls),1)
        self.assertEqual(sum(x[0]=="commit-tree" for x in calls),1)
        self.assertFalse(any("refs/heads/us-forward-ledger" in x for x in calls))
        self.assertEqual(health.dryrun_check("../bad","1",git=lambda *a,**k:self.fail("git"))["status"],"YAPILAMADI")

    def test_blocked_report_does_not_invoke_any_checks(self):
        with patch.object(health,"alpaca_check",side_effect=AssertionError("network")), \
             patch.object(health,"sec_check",side_effect=AssertionError("network")), \
             patch.object(health,"yahoo_check",side_effect=AssertionError("network")), \
             patch.object(health,"live_ledger_check",side_effect=AssertionError("git")), \
             patch.object(health,"issue_check",side_effect=AssertionError("network")):
            result=health.build_report(NOW,ENV,gate_ok=False,dryrun=None)
        self.assertTrue(all(x["status"]=="YAPILAMADI" for x in result["components"]))

    def test_workflow_manual_only_and_permission_boundary(self):
        text=Path(".github/workflows/dependency-health-check.yml").read_text()
        self.assertIn("on:\n  workflow_dispatch:",text)
        self.assertNotIn("schedule:",text)
        self.assertNotIn("pull_request:",text)
        self.assertEqual(text.count("contents: write"),1)
        self.assertNotIn("issues: write",text)
        self.assertNotIn("actions: write",text)
        self.assertNotIn("OPENROUTER",text)
        self.assertIn("overwrite: true",text)
        self.assertIn("refs/heads/main",text)


    def test_gate_requires_main_and_merged_pr304(self):
        env={"GITHUB_REF":"refs/heads/main","GITHUB_REPOSITORY":health.REPO}
        def git(*args):
            self.assertEqual(args,("merge-base","--is-ancestor",health.PR304,"HEAD"))
            return 0,b""
        self.assertTrue(health.gate_check(env,git=git))
        self.assertFalse(health.gate_check(dict(env,GITHUB_REF="refs/heads/other"),
                                         git=lambda *a:self.fail("git")))
        self.assertFalse(health.gate_check(env,git=lambda *a:(1,b"fixture-secret")))
        with patch.object(health,"compatible",return_value=False):
            self.assertFalse(health.gate_check(env,git=lambda *a:self.fail("git")))

    def test_cross_job_result_never_replays_arbitrary_fields(self):
        candidate={"component":"İzole prova defteri","status":"ÇALIŞIYOR",
                   "test":"fixture-secret","impact":"private@example.invalid",
                   "evidence":{"commit":"a"*40,"marker_path":"health-checks/1-1.json",
                               "readback_verified":True,"extra":"fixture-token"}}
        parsed=health.parse_dryrun_result(json.dumps(candidate))
        self.assertEqual(parsed["status"],"ÇALIŞIYOR")
        for secret in ("fixture-secret","private@example.invalid","fixture-token"):
            self.assertNotIn(secret,json.dumps(parsed))
        candidate["evidence"]["commit"]="fixture-secret"
        self.assertIsNone(health.parse_dryrun_result(json.dumps(candidate)))

    def test_actual_local_git_dryrun_one_commit_preserves_live_and_existing_files(self):
        import os, subprocess
        with TemporaryDirectory() as d:
            remote=Path(d)/"remote.git"; work=Path(d)/"work"
            def run(*args, cwd=None, data=None, extra=None):
                return subprocess.run(["git",*args],cwd=cwd,input=data,
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                    env=dict(os.environ,**(extra or {})),timeout=20,check=True).stdout
            run("init","--bare",str(remote))
            run("init",str(work))
            run("config","user.name","Fixture",cwd=work)
            run("config","user.email","fixture@example.invalid",cwd=work)
            (work/"journal.jsonl").write_text("{}\n")
            (work/"existing.txt").write_text("preserve me")
            run("add",".",cwd=work)
            run("commit","-m","fixture",cwd=work)
            base=run("rev-parse","HEAD",cwd=work).decode().strip()
            run("remote","add","origin",str(remote),cwd=work)
            run("push","origin",base+":"+health.DRY,base+":"+health.LIVE,cwd=work)
            def git(*args,data=None,env=None):
                result=subprocess.run(["git",*args],cwd=work,input=data,
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                    env=dict(os.environ,**(env or {})),timeout=20,check=False)
                return result.returncode,result.stdout
            r=health.dryrun_check("123","1",git=git)
            self.assertEqual(r["status"],"ÇALIŞIYOR",r)
            head=r["evidence"]["commit"]
            self.assertEqual(run("rev-parse",health.LIVE,cwd=remote).decode().strip(),base)
            self.assertEqual(run("rev-parse",health.DRY+"^",cwd=remote).decode().strip(),base)
            self.assertEqual(run("diff-tree","--no-commit-id","--name-only","-r",head,cwd=remote).decode().strip(),
                             "health-checks/123-1.json")
            self.assertEqual(health.live_ledger_check(git=git)["evidence"]["line_count"],1)
            self.assertEqual(health.dryrun_check("123","1",git=git)["status"],"YAPILAMADI")
            self.assertEqual(run("rev-parse",health.DRY,cwd=remote).decode().strip(),head)

    def test_yahoo_success_runs_all_five_without_exposing_prices(self):
        calls=[]; pauses=[]
        def get(symbol,session,**kw):
            calls.append(symbol)
            return {"symbol":symbol,"as_of":session,"source":"yahoo_chart_daily","close":987654.32}
        r=health.yahoo_check(NOW,{"US_FORWARD_ENABLE_YAHOO_FALLBACK":"true",
                                  "US_FORWARD_VOLUME_AUTHORIZED":"true"},get=get,wait=pauses.append)
        self.assertEqual(r["status"],"ÇALIŞIYOR")
        self.assertEqual(calls,list(health.YAHOO))
        self.assertTrue(all(p>=1 for p in pauses))
        self.assertNotIn("987654.32",json.dumps(r))
