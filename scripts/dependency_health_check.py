"""Manual-only dependency diagnostics. No orders, live ledger writes or raw provider data."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from http.client import HTTPException
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from scripts import forward_alpaca as alpaca
from scripts.forward_closing import fetch_market_observation
from scripts.forward_score_input import load_score_input
from scripts.us_forward_volume_probe import SCORES, UNIVERSE, V1_SCORE_SHA, V1_UNIVERSE_SHA, TARGET
from scripts.us_market_data_probe import completed_session, NoRedirect
from equity_research.forward_universe import load as load_universe

REPO = "fatalvayn-dot/us-equity-research"
PR304 = "e212d8594ee42c8d7fe25e2bccfc01a793788828"
LIVE = "refs/heads/us-forward-ledger"
DRY = "refs/heads/us-forward-ledger-dryrun"
SECRET_NAMES = ("ALPACA_API_KEY_ID", "ALPACA_API_SECRET_KEY", "SEC_USER_AGENT", "GH_TOKEN")
SEC = {"AAPL":"0000320193", "MSFT":"0000789019", "RIGL":"0001034842",
       "EOG":"0000821189", "IBM":"0000051143"}
YAHOO = ("SPY", "AAPL", "MSFT", "EOG", "IBM")
OK, FAIL, SKIP = "ÇALIŞIYOR", "HATA", "YAPILAMADI"
STOP_HTTP = {401, 403, 429}
MAX_BODY = 32 * 1024 * 1024
ALPACA_CODES = frozenset(("ALPACA_AG", "ALPACA_JSON", "ALPACA_ISTENMEYEN_SEMBOL",
    "ALPACA_GECERSIZ_FIYAT", "ALPACA_TEKRAR_VERI", "ALPACA_SAYFALAMA", "ALPACA_BOYUT_ASIMI",
    "ALPACA_BUTCE_BITTI", "ALPACA_INVALID_OR_TRANSPORT", "ALPACA_TIME_BUDGET",
    "ALPACA_MISSING_SECRETS", "ALPACA_SIP_DELAY_WINDOW", "ALPACA_TARGET_BAR_MISSING",
    "ALPACA_SHORT_HISTORY"))
EXCEPTION_NAMES = frozenset(("HTTPError", "URLError", "TimeoutError", "OSError", "HTTPException",
    "InvalidResponse", "JSONDecodeError", "UnicodeDecodeError", "UnicodeError",
    "ValueError", "TypeError", "KeyError", "AttributeError", "OverflowError",
    "ConnectionResetError", "ConnectionRefusedError", "RemoteDisconnected",
    "IncompleteRead", "SSLError", "gaierror", "AssertionError", "RuntimeError",
    "FileNotFoundError", "TimeoutExpired"))


def row(component, test, status, evidence, impact):
    return dict(component=component, test=test, status=status, evidence=evidence, impact=impact)


def error_type(exc):
    name = type(exc).__name__
    return name if name in EXCEPTION_NAMES else "OtherError"


def safe_code(value):
    if isinstance(value, str) and (value in ALPACA_CODES or re.fullmatch(r"ALPACA_HTTP_[1-5][0-9]{2}", value)):
        return value
    return "ALPACA_UNKNOWN_ERROR"


def http_code(value):
    return value if type(value) is int and 100 <= value <= 599 else None


def count_value(value):
    return value if type(value) is int and 0 <= value <= 10**9 else None


def frozen_roster(now):
    scored = load_score_input(SCORES)
    if scored["manifest_sha256"] != V1_SCORE_SHA or sha256(UNIVERSE.read_bytes()).hexdigest() != V1_UNIVERSE_SHA:
        raise ValueError("frozen input mismatch")
    universe = load_universe(UNIVERSE, scored["manifest_sha256"], scored["scores"], at=now)
    roster = sorted(universe["members"])
    if len(roster) != TARGET or "SPY" not in roster or universe["version"] != 1:
        raise ValueError("frozen roster mismatch")
    return roster


def compatible():
    return alpaca.BATCH == 50 and "receipts" in inspect.signature(alpaca.collect_bars).parameters


def gate_check(env,*,git=None):
    if env.get("GITHUB_REF")!="refs/heads/main" or env.get("GITHUB_REPOSITORY")!=REPO or not compatible():
        return False
    try:
        return (git or git_call)("merge-base","--is-ancestor",PR304,"HEAD")[0]==0
    except Exception:
        return False


def safe_receipt(receipt, allowed):
    # No free-form strings from a provider, even if a downstream sanitizer
    # considers them harmless. Numeric and enumerated receipt evidence only.
    return {**{k:count_value(receipt.get(k)) for k in
               ("batch_index", "split_depth", "page_index", "request_index")},
            "symbols":[s for s in receipt.get("symbols", ()) if isinstance(s,str) and s in allowed],
            "http_status":http_code(receipt.get("http_status")),
            "validated":receipt.get("validated") is True,
            "validation_failed":receipt.get("validation_failed") is True,
            "error_code":safe_code(receipt["error_code"]) if receipt.get("error_code") else None,
            "exception_type":receipt.get("exception_type") if receipt.get("exception_type") in EXCEPTION_NAMES
                else ("OtherError" if receipt.get("exception_type") else None)}


def alpaca_check(now, env, *, roster_loader=frozen_roster, collector=None):
    component, test, impact = "Alpaca SIP", "667 sembol / 50'lik batch", "Seans kaydı"
    creds = tuple(env.get(k) for k in SECRET_NAMES[:2])
    if not compatible():
        return row(component,test,SKIP,{"reason":"PR304_MISSING"},impact)
    if not all(creds):
        return row(component,test,SKIP,{"reason":"ALPACA_CREDENTIALS_MISSING"},impact)
    try:
        roster = roster_loader(now)
        if len(roster) != 667 or roster != sorted(set(roster)) or "SPY" not in roster:
            raise ValueError("invalid roster")
        session = completed_session(now)[0].isoformat()
        receipts = []
        bars, errors, counts, elapsed = (collector or alpaca.collect_bars)(
            roster,session,total_budget=180,credentials=creds,receipts=receipts)
        pending = {}
        for symbol in roster:
            series = bars.get(symbol,{})
            if symbol in errors:
                pending[symbol] = safe_code(errors[symbol])
            elif session not in series:
                pending[symbol] = "ALPACA_TARGET_BAR_MISSING"
            elif len(series) < 22:
                pending[symbol] = "ALPACA_SHORT_HISTORY"
        safe = [safe_receipt(x,set(roster)) for x in receipts]
        covered = len(roster)-len(pending)
        evidence = {"session":session,"requested_count":len(roster),"successful_count":covered,
                    "coverage_pct":round(100*covered/len(roster),2),"spy_ok":"SPY" not in pending,
                    "batch_size":50,"request_count":len(safe),
                    "http_counts":{k:v for k,v in counts.items() if isinstance(k,str)
                                    and re.fullmatch(r"[1-5][0-9]{2}",k) and count_value(v) is not None},
                    "invalid_response_count":sum(x["validation_failed"] for x in safe),
                    "failed_batch_indices":sorted({x["batch_index"] for x in safe
                        if x["error_code"] and x["batch_index"] is not None}),
                    "unresolved_batch_indices":sorted({i//50+1 for i,s in enumerate(roster) if s in pending}),
                    "pending_symbols":pending,"batch_receipts":safe}
        return row(component,test,OK if not pending else FAIL,evidence,impact)
    except Exception as exc:
        return row(component,test,FAIL,{"error_type":error_type(exc)},impact)


def get_http(url, headers, *, timeout=15, limit=MAX_BODY):
    request = Request(url,headers=headers,method="GET")
    try:
        response = build_opener(NoRedirect()).open(request,timeout=timeout)
    except HTTPError as exc:
        response = exc
    with response:
        status = response.code
        raw = response.read(limit+1)
        return status,raw[:limit],response.headers.get("Retry-After"),len(raw)>limit


def retry_seconds(value, now=None):
    if not value:
        return None
    try:
        if re.fullmatch(r"[0-9]{1,7}",value):
            return int(value)
        due = parsedate_to_datetime(value)
        if due.tzinfo is not None:
            seconds = (due-(now or datetime.now(timezone.utc))).total_seconds()
            return max(0,min(604800,round(seconds)))
    except (ValueError,TypeError,OverflowError):
        pass
    return None


def sec_check(env, *, get=get_http, wait=sleep):
    component,test,impact = "SEC EDGAR/XBRL", "5 companyfacts GET", "Puan / finansal veri"
    if not env.get("SEC_USER_AGENT"):
        return row(component,test,SKIP,{"reason":"SEC_USER_AGENT_MISSING"},impact)
    results, halted = [], None
    for symbol,cik in SEC.items():
        item = {"symbol":symbol,"http_status":None,"response_bytes":None,"status":FAIL}
        if halted:
            results.append(dict(item,status=SKIP,reason="PROVIDER_HALTED",blocked_by=halted))
            continue
        try:
            code,raw,retry,oversize = get("https://data.sec.gov/api/xbrl/companyfacts/CIK"+cik+".json",
                {"User-Agent":env["SEC_USER_AGENT"],"Accept":"application/json"},timeout=15,limit=MAX_BODY)
            item.update(http_status=http_code(code),response_bytes=len(raw),size_capped=bool(oversize),
                        retry_after_present=bool(retry),retry_after_seconds=retry_seconds(retry))
            if code in STOP_HTTP:
                halted=code
            if code != 200:
                item["error_type"]="HTTPError"
            elif oversize:
                item["error_type"]="BODY_LIMIT"
            else:
                try:
                    obj=json.loads(raw)
                    if not isinstance(obj,dict):
                        raise ValueError("object")
                    facts=obj.get("facts")
                    keys={"cik":str(obj.get("cik","")).zfill(10)==cik,
                          "entityName":isinstance(obj.get("entityName"),str) and bool(obj["entityName"]),
                          "facts":isinstance(facts,dict),
                          "us-gaap":isinstance(facts,dict) and isinstance(facts.get("us-gaap"),dict)
                              and bool(facts["us-gaap"]),
                          "dei":isinstance(facts,dict) and isinstance(facts.get("dei"),dict)}
                    item["expected_keys"]=keys
                    if all(keys[k] for k in ("cik","entityName","facts","us-gaap")):
                        item["status"]=OK
                    else:
                        item["error_type"]="INVALID_COMPANYFACTS"
                except (ValueError,TypeError,UnicodeError):
                    item["error_type"]="INVALID_COMPANYFACTS"
        except Exception as exc:
            item["error_type"]=error_type(exc)
        results.append(item)
        if not halted:
            wait(1)
    good=sum(x["status"]==OK for x in results)
    return row(component,test,OK if good==5 else FAIL,{"requested_count":5,"successful_count":good,
        "rows":results,"pace_seconds":1,"retries":0,"halt_http":halted,
        "rate_limit_behavior":"stop_on_401_403_429_no_forced_limit"},impact)


def yahoo_check(now,env,*,get=fetch_market_observation,wait=sleep):
    component,test,impact="Yahoo yedeği","5 sembol / üretim doğrulayıcısı","Seans yedeği"
    if not all(env.get(k)=="true" for k in ("US_FORWARD_ENABLE_YAHOO_FALLBACK","US_FORWARD_VOLUME_AUTHORIZED")):
        return row(component,test,SKIP,{"reason":"kapalı, denenmedi"},impact)
    try:
        session=completed_session(now)[0].isoformat()
    except Exception as exc:
        return row(component,test,FAIL,{"error_type":error_type(exc)},impact)
    results,halted=[],None
    for symbol in YAHOO:
        item={"symbol":symbol,"status":FAIL,"http_status":None}
        if halted:
            results.append(dict(item,status=SKIP,reason="PROVIDER_HALTED",blocked_by=halted))
            continue
        try:
            result=get(symbol,session,timeout=12)
            if result.get("symbol")==symbol and result.get("as_of")==session and result.get("source")=="yahoo_chart_daily":
                item.update(status=OK,http_status=200)
            else:
                item["error_type"]="INVALID_OBSERVATION"
        except HTTPError as exc:
            code=http_code(exc.code)
            item.update(http_status=code,error_type="HTTPError")
            if code in STOP_HTTP:
                halted=code
            exc.close()
        except Exception as exc:
            item["error_type"]=error_type(exc)
        results.append(item)
        if not halted:
            wait(1)
    good=sum(x["status"]==OK for x in results)
    return row(component,test,OK if good==5 else FAIL,
        {"session":session,"requested_count":5,"successful_count":good,"rows":results,
         "halt_http":halted,"retries":0,"pace_seconds":1},impact)


def secret_check(env):
    states={name:"tanımlı" if env.get(name) else "tanımsız" for name in SECRET_NAMES}
    return row("Kimlik bilgileri","Yalnız ad ve varlık",OK if all(env.get(k) for k in SECRET_NAMES) else SKIP,
               states,"Bağlantı yetkisi")


def git_call(*args,data=None,env=None):
    settings=dict(os.environ,GIT_TERMINAL_PROMPT="0",GIT_TRACE="0",GIT_TRACE_CURL="0",
                  GIT_CURL_VERBOSE="0",GIT_TRACE_PACKET="0",GIT_TRACE2="0",GIT_TRACE2_EVENT="0",
                  GIT_TRACE2_PERF="0")
    # Git only needs checkout\'s scoped credential configuration, not provider keys.
    for name in SECRET_NAMES:
        settings.pop(name,None)
    settings.update(env or {})
    result=subprocess.run(["git",*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          env=settings,timeout=45,check=False)
    return result.returncode,result.stdout


class GitFailure(RuntimeError):
    pass


def git_ok(git,stage,*args,**kw):
    code,out=git(*args,**kw)
    if code:
        raise GitFailure(stage)
    return out


def sha_value(raw):
    value=raw.decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}",value):
        raise GitFailure("invalid_sha")
    return value


def remote_head(git,ref):
    code,out=git("ls-remote","--exit-code","--heads","origin",ref)
    if code==2:
        return None
    if code:
        raise GitFailure("ls_remote")
    fields=out.decode("ascii").strip().split()
    if len(fields)!=2 or fields[1]!=ref:
        raise GitFailure("unexpected_ref")
    return sha_value(fields[0].encode())


def fetched_head(git,ref):
    git_ok(git,"fetch","fetch","--no-tags","--depth=1","origin",ref)
    return sha_value(git_ok(git,"rev_parse","rev-parse","FETCH_HEAD"))


def live_ledger_check(*,git=git_call):
    component,test,impact="Canlı defter","Salt okunur ref ve journal satır sayısı","Seans kaydı"
    try:
        head=remote_head(git,LIVE)
        if head is None:
            return row(component,test,FAIL,{"exists":False},impact)
        fetched=fetched_head(git,LIVE)
        raw=git_ok(git,"read_journal","show",fetched+":journal.jsonl")
        return row(component,test,OK,{"exists":True,"commit":fetched,
            "line_count":sum(bool(x.strip()) for x in raw.splitlines()),"head_changed_during_read":head!=fetched},impact)
    except Exception as exc:
        return row(component,test,FAIL,{"error_type":"GitFailure" if isinstance(exc,GitFailure) else error_type(exc)},impact)


def dryrun_check(run_id,attempt,*,git=git_call):
    component,test,impact="İzole prova defteri","Tek commit / geri okuma","Kayıt yazma yetkisi"
    if not all(isinstance(v,str) and re.fullmatch(r"[0-9]{1,20}",v) for v in (run_id,attempt)):
        return row(component,test,SKIP,{"reason":"INVALID_RUN_ID"},impact)
    commit=None
    try:
        prior=remote_head(git,DRY)
        if prior is None:
            return row(component,test,SKIP,{"reason":"DRYRUN_BRANCH_MISSING"},impact)
        base=fetched_head(git,DRY)
        if base!=prior:
            raise GitFailure("concurrent_change")
        path=f"health-checks/{run_id}-{attempt}.json"
        if git_ok(git,"check_marker","ls-tree",base,"--",path):
            return row(component,test,SKIP,{"reason":"MARKER_ALREADY_EXISTS"},impact)
        data=(json.dumps({"kind":"dependency_health_check","run_id":run_id,"attempt":attempt},sort_keys=True)+"\n").encode()
        with TemporaryDirectory() as d:
            env={"GIT_INDEX_FILE":str(Path(d)/"index"),"GIT_AUTHOR_NAME":"health-check-bot",
                 "GIT_AUTHOR_EMAIL":"health-check-bot@users.noreply.github.com",
                 "GIT_COMMITTER_NAME":"health-check-bot",
                 "GIT_COMMITTER_EMAIL":"health-check-bot@users.noreply.github.com"}
            git_ok(git,"read_tree","read-tree",base,env=env)
            blob=sha_value(git_ok(git,"hash_marker","hash-object","-w","--stdin",data=data,env=env))
            git_ok(git,"add_marker","update-index","--add","--cacheinfo",f"100644,{blob},{path}",env=env)
            tree=sha_value(git_ok(git,"write_tree","write-tree",env=env))
            commit=sha_value(git_ok(git,"commit_tree","commit-tree",tree,"-p",base,
                                    "-m",f"health: isolated probe {run_id}-{attempt}",env=env))
        # Hard-coded destination; no caller-supplied ref, force, or second push.
        git_ok(git,"push_dryrun","push","origin",commit+":"+DRY)
        if remote_head(git,DRY)!=commit or fetched_head(git,DRY)!=commit:
            raise GitFailure("readback_ref")
        if git_ok(git,"readback_marker","show",commit+":"+path)!=data:
            raise GitFailure("readback_content")
        return row(component,test,OK,{"commit":commit,"marker_path":path,"readback_verified":True},impact)
    except Exception as exc:
        return row(component,test,FAIL,{"error_type":"GitFailure" if isinstance(exc,GitFailure) else error_type(exc),
                   "commit":commit,"readback_verified":False},impact)


def issue_check(env,*,get=get_http):
    component,test,impact="Issue okuma","GitHub issues GET","Hata bildirimi"
    write=row("Issue yazma yetkisi","Yalnız okuma ile değerlendirme",SKIP,
              {"reason":"GET proves read only; no issue created"},"Hata bildirimi")
    if not env.get("GH_TOKEN"):
        return [row(component,test,SKIP,{"reason":"GH_TOKEN_MISSING"},impact),write]
    try:
        code,raw,_,oversize=get("https://api.github.com/repos/"+REPO+"/issues?per_page=1",
            {"Authorization":"Bearer "+env["GH_TOKEN"],"Accept":"application/vnd.github+json",
             "User-Agent":"dependency-health-check"},timeout=15,limit=256_000)
        valid=code==200 and not oversize and isinstance(json.loads(raw),list)
        return [row(component,test,OK if valid else FAIL,{"http_status":http_code(code)},impact),write]
    except Exception as exc:
        return [row(component,test,FAIL,{"error_type":error_type(exc)},impact),write]


def artifact_check(original,download,upload_status,download_status):
    component,test,impact="Artifact","Yükle / indir / SHA256 karşılaştır","Kanıt ve rapor"
    try:
        if upload_status!="success" or download_status!="success":
            return row(component,test,FAIL,{"upload_ok":upload_status=="success",
                       "download_ok":download_status=="success"},impact)
        a,b=Path(original).read_bytes(),Path(download).read_bytes()
        same=sha256(a).digest()==sha256(b).digest()
        return row(component,test,OK if same else FAIL,{"upload_ok":True,"download_ok":True,
            "sha256_match":same,"bytes":len(a)},impact)
    except OSError:
        return row(component,test,FAIL,{"error_type":"OSError"},impact)


def blocked_components():
    return [row(c,t,SKIP,{"reason":"PR304_OR_MAIN_GATE_FAILED"},i) for c,t,i in (
        ("Alpaca SIP","667 sembol","Seans kaydı"),("SEC EDGAR/XBRL","5 companyfacts GET","Puan"),
        ("Yahoo yedeği","5 sembol","Seans yedeği"),("Canlı defter","Salt okunur","Seans kaydı"),
        ("İzole prova defteri","Tek commit / geri okuma","Kayıt yazma yetkisi"),
        ("Issue okuma","GET","Hata bildirimi"),("Issue yazma yetkisi","Yalnız okuma","Hata bildirimi"),
        ("Kimlik bilgileri","Ad ve varlık","Bağlantı yetkisi"))]


def parse_dryrun_result(raw):
    """Reconstruct only the fixed fields permitted across the job boundary."""
    try:
        value=json.loads(raw or "null")
        if not isinstance(value,dict) or value.get("component")!="İzole prova defteri":
            return None
        status=value.get("status")
        if status not in (OK,FAIL,SKIP):
            return None
        e=value.get("evidence")
        if not isinstance(e,dict):
            return None
        commit=e.get("commit")
        commit=commit if isinstance(commit,str) and re.fullmatch(r"[0-9a-f]{40}",commit) else None
        marker=e.get("marker_path")
        marker=marker if isinstance(marker,str) and re.fullmatch(r"health-checks/[0-9]{1,20}-[0-9]{1,20}\.json",marker) else None
        if status==OK:
            if not commit or not marker or e.get("readback_verified") is not True:
                return None
            evidence={"commit":commit,"marker_path":marker,"readback_verified":True}
        elif status==FAIL:
            kind=e.get("error_type")
            evidence={"error_type":kind if isinstance(kind,str) and kind in EXCEPTION_NAMES | {"GitFailure"} else "OtherError",
                      "commit":commit,"readback_verified":False}
        else:
            reason=e.get("reason")
            evidence={"reason":reason if reason in ("INVALID_RUN_ID","DRYRUN_BRANCH_MISSING","MARKER_ALREADY_EXISTS") else "DRYRUN_JOB_NO_RESULT"}
        return row("İzole prova defteri","Tek commit / geri okuma",status,evidence,"Kayıt yazma yetkisi")
    except (ValueError,TypeError):
        return None


def build_report(now,env,*,gate_ok,dryrun):
    if not gate_ok:
        components=blocked_components()
    else:
        components=[alpaca_check(now,env),sec_check(env),yahoo_check(now,env),live_ledger_check(),
                    dryrun or row("İzole prova defteri","Tek commit / geri okuma",SKIP,
                                  {"reason":"DRYRUN_JOB_NO_RESULT"},"Kayıt yazma yetkisi"),
                    *issue_check(env),secret_check(env)]
    return {"schema":"dependency-health-check-v1","checked_at_utc":now.isoformat(),
            "gate_ok":bool(gate_ok),"live_journal_writes":0,"orders":0,"llm_calls":0,"components":components}


def evidence_summary(e):
    # Fixed structured evidence; no raw response body, headers, or exception text.
    if "requested_count" in e:
        value=f'{e.get("successful_count",0)}/{e["requested_count"]}'
        if "http_counts" in e:
            value+="; HTTP "+json.dumps(e["http_counts"],sort_keys=True)
        if "pending_symbols" in e:
            value+="; eksik hata dağılımı="+json.dumps(dict(Counter(e["pending_symbols"].values())),sort_keys=True)
            value+="; hatalı batch="+json.dumps(e["failed_batch_indices"])+", eksik batch="+json.dumps(e["unresolved_batch_indices"])
        if "rows" in e:
            value+="; "+", ".join(f'{r["symbol"]}:{r.get("http_status") or "-"} / {r.get("error_type") or r.get("reason") or r["status"]}' for r in e["rows"])
        return value
    if "line_count" in e:
        return f'{e["line_count"]} satır; {e["commit"]}'
    if "commit" in e:
        return f'commit={e["commit"]}; geri okuma={e.get("readback_verified")}'
    if "sha256_match" in e:
        return f'SHA256 eşleşti={e["sha256_match"]}; {e["bytes"]} byte'
    return json.dumps(e,ensure_ascii=False,sort_keys=True)


def write_json(path,doc):
    Path(path).write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("gate","dryrun","report","finalize","status"))
    parser.add_argument("--out",type=Path,default=Path("health-report.json"))
    parser.add_argument("--download",type=Path)
    args=parser.parse_args()
    env=os.environ
    if args.mode=="gate":
        if not gate_check(env):
            print("PR304_OR_MAIN_GATE_FAILED")
            return 1
        return 0
    if args.mode=="dryrun":
        # The workflow gate already checks the ancestry. Reject a direct CLI
        # invocation in a different repository or on a different ref as well.
        if env.get("GITHUB_REF")!="refs/heads/main" or env.get("GITHUB_REPOSITORY")!=REPO:
            return 1
        result=dryrun_check(env.get("GITHUB_RUN_ID"),env.get("GITHUB_RUN_ATTEMPT"))
        with Path(env["GITHUB_OUTPUT"]).open("a",encoding="utf-8") as out:
            out.write("result="+json.dumps(result,ensure_ascii=True,separators=(",",":"))+"\n")
        return 0
    if args.mode=="report":
        gate=env.get("HEALTH_GATE")=="success"
        dryrun=parse_dryrun_result(env.get("DRYRUN_RESULT"))
        write_json(args.out,build_report(datetime.now(timezone.utc),env,gate_ok=gate,dryrun=dryrun))
        return 0
    if args.mode=="finalize":
        report=json.loads(args.out.read_text(encoding="utf-8"))
        if report["gate_ok"]:
            result=artifact_check(args.out,args.download,env.get("UPLOAD_RESULT"),env.get("DOWNLOAD_RESULT"))
        else:
            result=row("Artifact","Yükle / indir",SKIP,{"reason":"PR304_OR_MAIN_GATE_FAILED"},"Kanıt ve rapor")
        report["components"].append(result)
        write_json(args.out,report)
        with Path(env["GITHUB_STEP_SUMMARY"]).open("a",encoding="utf-8") as out:
            out.write("## Bağımlılık sağlık raporu\n\n| Bileşen | Test | Sonuç | Kanıt | Etki |\n|---|---|---|---|---|\n")
            for r in report["components"]:
                values=[r["component"],r["test"],r["status"],evidence_summary(r["evidence"]),r["impact"]]
                out.write("| "+" | ".join(str(x).replace("|","/").replace("\n"," ") for x in values)+" |\n")
        return 0
    report=json.loads(args.out.read_text(encoding="utf-8"))
    return int(not report["gate_ok"] or any(x["status"]==FAIL for x in report["components"]))


if __name__=="__main__":
    raise SystemExit(main())
