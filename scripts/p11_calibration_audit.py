"""P11: read-only calibration audit.

Three independent jobs, all emitting derived counters only:
1. activity scanner calibration on named companies (why a term was accepted or rejected),
2. raw-market-field audit of every reachable git blob (field names and counts, never values),
3. an independent SEC-only composition check of AMAT debt (percentages of liabilities/assets).

No prices, share counts, market values, volumes or provider payloads are read or written here.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic
import gzip
import json
import os
import re
import subprocess
import sys

from scripts import estimated_shariah as e
from scripts import rotating_preliminary_v3 as r
from scripts.daily_research_r import url_for

VERSION = "p11-calibration-audit-v2"
CONTROL = ["BF.B", "TAP", "STZ", "MO", "PM", "MGM", "LVS", "WYNN", "CZR", "DKNG", "JPM", "BAC", "MET",
           "PRU", "AIG", "DIS", "NFLX", "OMC", "IPG", "HRL", "TSN"]
REVIEW9 = ["STZ", "TGT", "HRL", "AAPL", "WELL", "MGM", "PPC", "DRI", "TXRH"]
UNVERIFIED11 = ["LNG", "RRC", "CAH", "HON", "EIX", "FCX", "VLO", "DVN", "PSX", "FANG", "XOM"]
CLEAN_CONTROL = ["AMAT", "ISRG", "APH", "MU", "NBIX"]
CORE14 = ("BF.B", "TAP", "STZ", "MO", "PM", "MGM", "LVS", "WYNN", "CZR", "DKNG", "HRL", "TSN", "JPM", "BAC")
UNKNOWN_LIMIT = 3
STRONG = ("pork", "alcohol", "tobacco", "gambling")
GROUPS = (("control21", CONTROL), ("review9", REVIEW9), ("unverified11", UNVERIFIED11),
          ("clean_control5", CLEAN_CONTROL))
FORBIDDEN_KEYS = {"price", "prices", "close", "open", "high", "low", "volume", "market_cap", "marketcap",
                  "target_price", "fair_value", "vwap", "adj_close", "last_price", "bid", "ask", "shares",
                  "shares_outstanding", "provider_response"}

RAW_KEYS = re.compile(rb'"(?:close|open|high|low|price|prices|volume|market_?cap|target_?price|fair_?value|'
                      rb'vwap|adj_?close|last_?price|bid|ask)"\s*:\s*-?\d', re.I)
RAW_BARS = re.compile(rb'"[ochlv]"\s*:\s*-?\d+\.\d+')
TEXT_SUFFIX = (".json", ".jsonl", ".csv", ".txt", ".md", ".yml", ".yaml", ".gz", ".tsv", ".log")
MAX_BLOB = 8_000_000
DEBT_TAGS = ("LongTermDebtCurrent", "LongTermDebtNoncurrent", "ShortTermBorrowings")


def guard(value, path="root"):
    """Reject any forbidden key anywhere in the payload."""
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_KEYS:
                raise ValueError("forbidden key at " + path)
            guard(item, path + "." + str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            guard(item, path + "[" + str(index) + "]")


def explain(html):
    """Replay estimated_shariah.scan and record why each matched term was kept or dropped."""
    text, section_reason = e.section_details(html)
    if not text.strip():
        count, contexts = e.item_one_contexts(html)
        return {"section_found": False, "section_reason": section_reason, "scan_state": "unknown",
                "item_one_heading_count": count, "item_one_contexts": contexts,
                "reasons": {}, "strong_raw": {}, "accepted": [], "rejected_examples": []}
    reasons = Counter()
    strong_raw = Counter()
    accepted = []
    rejected = []
    for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text):
        for cat, pat in e.WORDS.items():
            for m in re.finditer(pat, sentence, re.I | re.S):
                if cat in STRONG:
                    strong_raw[cat] += 1
                reason = e.term_rejection(cat, sentence, m)
                word = m.group(0).lower()
                reasons[cat + ":" + (reason or "accepted")] += 1
                words = sentence.split()
                idx = len(sentence[:m.start()].split())
                excerpt = e.safe_excerpt(" ".join(words[max(0, idx - 12):idx + 12]))[:200]
                if reason is None:
                    accepted.append({"category": cat, "keyword": word, "excerpt": excerpt})
                elif cat in STRONG and len(rejected) < 4:
                    rejected.append({"category": cat, "keyword": word, "reason": reason, "excerpt": excerpt})
    state = e.scan(html)[0]
    return {"section_found": True, "section_reason": section_reason, "scan_state": state, "reasons": dict(sorted(reasons.items())),
            "strong_raw": dict(strong_raw), "accepted": accepted[:3], "rejected_examples": rejected}


def ticker_map(sec):
    response, error = sec.get("https://www.sec.gov/files/company_tickers.json")
    if not response:
        raise RuntimeError("ticker_map_unavailable")
    payload = json.loads(response.body.decode("utf-8"))
    out = {}
    for row in payload.values():
        out[str(row["ticker"]).upper()] = "%010d" % int(row["cik_str"])
    return out


def latest_10k(sec, cik):
    response, error = sec.get("https://data.sec.gov/submissions/CIK" + cik + ".json")
    if not response:
        return None, "submissions_unavailable"
    recent = json.loads(response.body.decode("utf-8"))["filings"]["recent"]
    choices = [(report, filed, acc, doc) for form, acc, filed, report, doc in zip(
        recent["form"], recent["accessionNumber"], recent["filingDate"], recent["reportDate"],
        recent["primaryDocument"]) if form == "10-K"]
    if not choices:
        return None, "no_10k_in_recent"
    return max(choices), None


def audit_company(sec, symbol, cik):
    row = {"symbol": symbol, "cik": cik}
    pick, error = latest_10k(sec, cik)
    if error:
        row["error"] = error
        return row
    report, filed, accession, doc = pick
    url = url_for(cik, accession, doc)
    response, error = sec.get(url, "text/html")
    if not response:
        row["error"] = "document_unavailable"
        return row
    html = response.body.decode("utf-8", errors="replace")
    state, old_words, hits, _ = e.scan(html)
    row.update({"accession": accession, "period_end": report, "filed": filed, "url": url,
                "sha256": sha256(response.body).hexdigest(), "scan_state": state,
                "old_keywords": old_words, "hits": hits, "explain": explain(html)})
    return row


def activity_audit(sec):
    tickers = ticker_map(sec)
    rows = []
    for group, symbols in GROUPS:
        for symbol in symbols:
            cik = tickers.get(symbol.upper().replace(".", "-"))
            if cik is None:
                rows.append({"group": group, "symbol": symbol, "error": "ticker_not_in_sec_map"})
                continue
            row = audit_company(sec, symbol, cik)
            row["group"] = group
            rows.append(row)
    return rows


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", str(repo), *args], input=data, check=True,
                          capture_output=True).stdout


def blobs_and_paths(repo):
    """All reachable blobs with one example path each (history, not just branch tips)."""
    listing = git(repo, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines()
    named = {}
    for line in listing:
        sha, _, path = line.partition(" ")
        if path and len(sha) == 40:
            named.setdefault(sha, path)
    shas = "\n".join(named).encode()
    check = git(repo, "cat-file", "--batch-check", data=shas + b"\n").decode().splitlines()
    blobs = {}
    for line in check:
        sha, kind, size = line.split()
        if kind == "blob":
            blobs[sha] = (named[sha], int(size))
    return blobs


def tip_blobs(repo):
    tips = set()
    refs = git(repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").decode().split()
    for ref in refs:
        for line in git(repo, "ls-tree", "-r", ref).decode("utf-8", "replace").splitlines():
            tips.add(line.split()[2])
    return tips, refs


def blob_bytes(repo, sha):
    data = git(repo, "cat-file", "blob", sha)
    return data


def git_audit(repo):
    blobs = blobs_and_paths(repo)
    tips, refs = tip_blobs(repo)
    findings = []
    hit_shas = set()
    scanned = 0
    skipped = 0
    for sha, (path, size) in sorted(blobs.items(), key=lambda kv: kv[1][0]):
        if not path.lower().endswith(TEXT_SUFFIX) or size > MAX_BLOB:
            skipped += 1
            continue
        data = blob_bytes(repo, sha)
        if path.lower().endswith(".gz"):
            try:
                data = gzip.decompress(data)[:MAX_BLOB * 4]
            except (OSError, EOFError):
                skipped += 1
                continue
        scanned += 1
        keyed = len(RAW_KEYS.findall(data))
        bars = len(RAW_BARS.findall(data))
        if keyed or bars:
            hit_shas.add(sha)
            findings.append({"path": path, "blob": sha[:12], "named_fields": keyed, "bar_fields": bars,
                             "in_branch_tip": sha in tips})
    tip_hits = [f for f in findings if f["in_branch_tip"]]
    groups = group_git_findings(repo, refs, hit_shas)
    return {"refs_scanned": len(refs), "blobs_total": len(blobs), "blobs_scanned": scanned,
            "blobs_skipped": skipped, "blobs_with_hits": len(findings), "tip_blobs_with_hits": len(tip_hits),
            "findings": findings[:200], "branch_groups": groups}


def group_git_findings(repo, refs, hit_shas):
    groups = {}
    for ref in refs:
        # Count distinct reachable hit blobs per ref and directory, not occurrences.
        # Ref memberships overlap; totals across refs must not be added.
        for line in git(repo, "rev-list", "--objects", ref).decode("utf-8", "replace").splitlines():
            sha, _, path = line.partition(" ")
            if sha not in hit_shas or not path:
                continue
            top = path.split("/", 1)[0] + "/**" if "/" in path else "(root)/*"
            kind = ("radar_prediction_ledger" if ref.endswith("/radar-ledger") else
                    "fixture" if re.search(r"(?:^|/)(?:tests?|fixtures?)(?:/|$)", path, re.I) else "other")
            groups.setdefault((ref, top, kind), set()).add(sha)
    return [{"branch": ref, "path_pattern": top, "blob_count": len(shas), "kind": kind}
            for (ref, top, kind), shas in sorted(groups.items())]


def acceptance(rows):
    by_group = {(x["group"], x["symbol"]): x.get("scan_state", "error") for x in rows}
    core_misses = [s for s in CORE14 if by_group.get(("control21", s)) != "match"]
    clean_misses = [s for s in CLEAN_CONTROL if by_group.get(("clean_control5", s)) != "clean"]
    unknown = [s for s in UNVERIFIED11 if by_group.get(("unverified11", s)) not in ("match", "clean")]
    return {"core14": list(CORE14), "clean5": list(CLEAN_CONTROL), "core_misses": core_misses,
            "clean_misses": clean_misses, "unknown_symbols": unknown, "unknown_count": len(unknown),
            "unknown_limit": UNKNOWN_LIMIT,
            "passed": not core_misses and not clean_misses and len(unknown) <= UNKNOWN_LIMIT}


def pct(a, b):
    if a is None or not b:
        return None
    return round(a / b * 100, 4)


def debt_composition(facts):
    """SEC-only second path: components as percent of liabilities and assets (no absolute amounts)."""
    taxonomy = facts["facts"]["us-gaap"]

    def series(tag):
        rows = taxonomy.get(tag, {}).get("units", {}).get("USD", [])
        return [x for x in rows if x.get("form") == "10-K" and "start" not in x]

    liabilities = series("Liabilities")
    if not liabilities:
        return {"error": "liabilities_missing"}
    end = max(x["end"] for x in liabilities)

    def at(tag):
        values = [x["val"] for x in series(tag) if x["end"] == end]
        return values[-1] if values else None

    total_liab, total_assets = at("Liabilities"), at("Assets")
    parts = {tag: at(tag) for tag in DEBT_TAGS}
    present = {k: v for k, v in parts.items() if v is not None}
    debt = sum(present.values()) if present else None
    return {"period_end": end, "components_present": sorted(present), "components_missing": sorted(set(DEBT_TAGS) - set(present)),
            "component_pct_of_liabilities": {k: pct(v, total_liab) for k, v in present.items()},
            "debt_sum_pct_of_liabilities": pct(debt, total_liab), "debt_sum_pct_of_assets": pct(debt, total_assets),
            "note": "denominator (36-month average market capitalisation) is not reproduced here"}


def amat_check(sec):
    response, error = sec.get("https://data.sec.gov/api/xbrl/companyfacts/CIK0000006951.json")
    if not response:
        return {"error": "companyfacts_unavailable"}
    return debt_composition(json.loads(response.body.decode("utf-8")))


def summary_lines(payload):
    rows = payload["activity"]
    lines = ["P11 calibration audit " + VERSION, ""]
    for group, _ in GROUPS:
        counts = Counter(x.get("scan_state", "error") for x in rows if x["group"] == group)
        lines.append("- " + group + ": " + ", ".join(k + "=" + str(v) for k, v in sorted(counts.items())))
    miss = [x["symbol"] for x in rows if x["group"] == "control21" and x.get("scan_state") == "clean"]
    lines.append("- control21 clean (possible misses): " + (", ".join(miss) or "none"))
    git_part = payload["git"]
    lines.append("- git blobs scanned=%d, with hits=%d, hits at branch tips=%d" % (
        git_part["blobs_scanned"], git_part["blobs_with_hits"], git_part["tip_blobs_with_hits"]))
    check = payload["acceptance"]
    lines.append("- acceptance: core=%d/14, clean=%d/5, unknown=%d (limit=%d), passed=%s" % (
        14-len(check["core_misses"]), 5-len(check["clean_misses"]), check["unknown_count"],
        check["unknown_limit"], check["passed"]))
    lines.append("- git groups: reachable memberships overlap; counts not additive")
    for row in git_part["branch_groups"]:
        lines.append("  - %s | %s | %d | %s" % (row["branch"], row["path_pattern"], row["blob_count"], row["kind"]))
    return lines


def main(argv):
    out = Path(argv[1]) if len(argv) > 1 else Path(os.environ.get("RUNNER_TEMP", ".")) / "p11-calibration-audit.json"
    repo = Path(os.environ.get("GITHUB_WORKSPACE", "."))
    sec = r.SecBudget(os.getenv("SEC_USER_AGENT"), monotonic() + 3000)
    payload = {"version": VERSION, "activity": activity_audit(sec), "git": git_audit(repo), "amat_debt_check": amat_check(sec),
               "sec_get": sec.count}
    payload["acceptance"] = acceptance(payload["activity"])
    guard(payload)
    payload["forbidden_key_count"] = 0
    guard(payload)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    summary = "\n".join(summary_lines(payload))
    print(summary)
    target = os.getenv("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(summary + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
