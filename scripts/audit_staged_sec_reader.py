"""Replay #275 and literal aliases against identical locally retained SEC bytes."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, date, timedelta, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.companyfacts import SecCompanyFacts, companyfacts_url
from equity_research.fields import SPECS
from equity_research.models import FactRequest
from equity_research.preliminary import preliminary_score
from equity_research.providers import ProviderFailure
from equity_research.staged_sec_review import (
    COMPONENT_FIELDS, DIAGNOSTIC_CONCEPTS, REVIEW_CONCEPTS, quarter_score, review_tags
)
from equity_research.transport import Response

ZERO = frozenset("AAON ANVS APRE AVXL COHU DUK SGRY TCX TJX VRNS XEL".split())
MAPPING = frozenset("CLX SENEA EIKN OFRM".split())
NEW = frozenset(("AADX ACCV ADBT ADRX ATTO AVEX BRUN BRVE CBRS CSQR CTY DPC FRVO IAM INIO ITG "
                 "JMKE KLRA LFTO LIME LYNX MAIR PBLS QNT REF SPCX STDN XE").split())
ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def cohort(root):
    base = root / "docs/evidence"
    selected = read(base / "us-500-research-milestone-2026-12-05.json")["candidates"]
    for n in range(7, 13):
        path, = base.glob(f"us500-google-frontier-pass{n:02d}-*.json")
        selected += read(path)["accepted"]
    if len(selected) != len({r["issuer_id"] for r in selected}) or len(selected) != 714:
        raise ValueError("expected exact 714-issuer baseline")
    return selected


def bulk_scorer(root, at):
    # Load only the actual existing CLI scorer definitions, not its archive
    # processing/persistence side effects. It already accepted string CIK.
    path = root / "scripts/score_us_bulk_research_preliminary.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    allowed = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
               or isinstance(n, ast.FunctionDef) and n.name in {"compact", "score"}
               or isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "fields" for t in n.targets)]
    ns = {"now": at}
    exec(compile(ast.Module(body=allowed, type_ignores=[]), str(path), "exec"), ns)
    return ns["score"]


class Raw:
    def __init__(self, raw):
        self.raw = raw

    def read(self, _):
        return self.raw


def brevity(result):
    return dict(score_type=result.get("score_type"), score=result.get("total_score"),
                components=result.get("observed_component_count"), confidence=result.get("confidence"),
                reason=result.get("reason"), components_observed=sorted(result.get("used_weights", {})))


def aliases(row, response, payload, baseline):
    # Preserve original field/concept and denominator scope. Never overwrite a
    # reported exact total, or pretend total net sales are ex-tax contract revenue.
    start, end = baseline.get("annual_start"), baseline.get("annual_end")
    current = dict(baseline.get("fact_evidence", {}))
    if not start or not end or current.get("revenue_total") or current.get("revenue"):
        return baseline, {}
    applied = {}
    for field in REVIEW_CONCEPTS:
        for tag in review_tags(field, row["issuer_id"]):
            req = FactRequest(row["issuer_id"], field, start, end, "USD", "currency",
                              "us-gaap:" + tag, response.retrieved_at)
            try:
                fact = SecCompanyFacts(None)._extract(req, tag, response, payload)
            except ProviderFailure:
                break
            if fact is not None:
                current[field] = {k: getattr(fact, k) for k in ("issuer_id", "value", "period_start",
                                  "period_end", "currency", "accounting_definition", "filing_accession", "filed_on")}
                applied[field] = current[field]
                break
    if not applied:
        return baseline, {}
    case = dict(row, fields=[dict(query={"field": key}, state="collected", fact=val) for key, val in current.items()],
                financial_assessment={"unresolved_checks": ["full_financial_risk_review_not_run"]},
                scope_status="research_candidate")
    score = preliminary_score(case, None, None)
    return dict(baseline, score_type=score["score_type"], total_score=score["total_score"],
                used_weights=score["used_weights"], confidence=score["confidence"],
                observed_component_count=score["observed_component_count"], reason=score["score_status"],
                missing_fields=score["missing_fields"], fact_evidence=current), applied


def concepts(payload, result, as_of):
    """Explain ineligible components by concrete tags, currencies and contexts."""
    taxonomy = payload["facts"].get("us-gaap", {})
    current = result.get("fact_evidence", {})
    details = {}
    for component, fields in COMPONENT_FIELDS.items():
        if component in result.get("used_weights", {}):
            continue
        obs = {}
        for field in fields:
            spec = SPECS.get(field)
            if field == "prior_revenue":
                spec = SPECS["revenue"]
            if spec is None:
                obs[field] = {"state": "outside_financial_facts_replay"}
                continue
            if field in current:
                f = current[field]
                obs[field] = dict(state="input_present_component_rule_unmet",
                                  tag=f["accounting_definition"], value=f["value"], accession=f["filing_accession"])
                continue
            acc = []
            for tag in (spec.tag,) + tuple(dict.fromkeys((*review_tags(field, str(payload["cik"]).zfill(10)),
                                                          *DIAGNOSTIC_CONCEPTS.get(field, ())))):
                units = taxonomy.get(tag, {}).get("units", {})
                if not isinstance(units, dict):
                    units = {}
                current_forms, observations = Counter(), []
                for currency, entries in units.items():
                    if currency not in ("USD", "CAD", "EUR", "GBP") or not isinstance(entries, list):
                        continue
                    for r in entries:
                        try:
                            last = date.fromisoformat(r["end"])
                            available_date = date.fromisoformat(r["filed"]) + timedelta(days=1)
                            start = date.fromisoformat(r["start"]) if "start" in r else None
                        except (KeyError, ValueError, TypeError):
                            continue
                        if not 0 <= (as_of.date()-last).days <= (850 if field == "prior_revenue" else 460):
                            continue
                        if available_date > as_of.date():
                            continue
                        form = r.get("form") or "unknown"
                        current_forms[(currency, form)] += 1
                        if form in ("10-K", "10-K/A") and ((spec.instant and start is None) or
                                (not spec.instant and start and 350 <= (last-start).days <= 380)):
                            observations.append((last, start, currency, r.get("accn")))
                best = sorted(observations, key=lambda x:(x[0], x[2]), reverse=True)[:2]
                acc.append(dict(tag=tag, state="tag_missing" if not units else
                                "no_recent_context" if not current_forms else
                                "recent_context_no_supported_annual" if not best else
                                "annual_exists_check_context_scope_or_currency",
                                source_counts={f"{curr}:{form}":n for (curr,form),n in sorted(current_forms.items())},
                                newest_annual=[dict(end=x[0], start=x[1], unit=x[2], accession=x[3]) for x in best]))
            obs[field] = acc
        details[component]=obs
    return details


def latest_quarter(meta, cik, as_of):
    if not ((type(meta.get("cik")) is int and meta["cik"] == int(cik)) or
            (type(meta.get("cik")) is str and meta["cik"] == cik)):
        raise ValueError("submissions issuer identity differs")
    form = meta["filings"]["recent"]
    keys = ("form", "reportDate", "filingDate", "accessionNumber", "primaryDocument", "isXBRL")
    q = [dict(zip(keys, vs)) for vs in zip(*(form[k] for k in keys))
         if vs[0] in ("10-Q", "10-Q/A") and date.fromisoformat(vs[2]) < as_of.date()]
    q.sort(key=lambda r:(r["reportDate"], r["filingDate"]), reverse=True)
    if not q:
        return None
    out=q[0]
    out["official_filing"]="https://www.sec.gov/Archives/edgar/data/{}/{}/{}".format(
        int(cik), out["accessionNumber"].replace("-", ""), out["primaryDocument"])
    return out


def load_cached(source, kind, cik):
    p = source / f"{kind}-{cik}.meta"
    input_meta = read(p) if p.exists() else {"status": None, "error": "not_retrieved"}
    if input_meta.get("status") != 200 or "sha256" not in input_meta:
        return input_meta, None
    raw = (source / f"{kind}-{cik}.json").read_bytes()
    if sha256(raw).hexdigest() != input_meta["sha256"]:
        raise ValueError("cached body hash differs")
    return input_meta, raw


def replay_partition(root, source, at, selected):
    if at > datetime.now(timezone.utc):
        raise ValueError("replay cannot use a future analysis clock")
    cutoff = at
    score = bulk_scorer(root, cutoff)
    stage = read(root / "data/analyst/us-forward-scored-input.json")
    archived = {r["symbol"]:r for r in stage["scores"]}
    one = {r["symbol"] for r in stage["scores"] if r["confidence"] == "very_low"}
    assert len(one) == 117
    records, quarter, detailed = [], [], []
    for r in selected:
        symbol,cik=r["symbol"],r["issuer_id"]
        meta, raw = load_cached(source, "facts", cik)
        rec=dict(symbol=symbol, issuer_id=cik, companyfacts=dict(meta),
                 research_only=True, investment_approved=False)
        if raw is None:
            rec["state"] = "source_unavailable"
        else:
            retrieved_at = datetime.fromisoformat(meta["retrieved_at"])
            if retrieved_at > cutoff:
                raise ValueError("replay clock must follow completed SEC collection")
            response = Response(companyfacts_url(cik), raw, cutoff)
            try:
                _,payload = SecCompanyFacts._parse(response,cik)
            except ProviderFailure:
                rec["state"] = "production_reader_rejected"
            else:
                baseline = score(r, Raw(raw))
                improved, used = aliases(r,response,payload,baseline)
                encoded = payload["cik"]
                numeric = type(encoded) is int
                padded = type(encoded) is str and len(encoded) == 10
                rejected = dict(score_type="reader_rejected", score=None, components=0)
                pre = brevity(baseline) if numeric else dict(rejected,
                     reason="old_strict_reader_rejected_string_cik")
                after_275 = brevity(baseline) if numeric or padded else dict(rejected,
                     reason="pr275_rejected_exact_unpadded_string_cik")
                rec.update(state="same_bytes_replayed", raw_cik_type="int" if numeric else
                           "padded_str" if padded else "unpadded_str",
                           strict_before=pre, strict_after=after_275, exact_encoding_after=brevity(baseline),
                           frozen_reference={k:archived[symbol][k] for k in ("score","score_type","confidence","coverage_pct")}
                           if symbol in archived else None,
                           bulk_same_bytes_unchanged_by_pr275=True,
                           alias_after=brevity(improved), aliases_used=used)
                if symbol in one | ZERO | MAPPING:
                    detailed.append(dict(symbol=symbol, issuer_id=cik,
                        group="zero" if symbol in ZERO else "exhibit" if symbol in MAPPING else "very_low",
                        annual_start=improved.get("annual_start"), annual_end=improved.get("annual_end"),
                        current_components=sorted(improved.get("used_weights", {})),
                        concepts=concepts(payload, improved, cutoff)))
        if symbol in NEW:
            sub_meta, sub_raw = load_cached(source, "submissions", cik)
            report = latest_quarter(json.loads(sub_raw), cik, cutoff) if sub_raw else None
            qr = dict(symbol=symbol, issuer_id=cik, submissions=sub_meta, filing=report,
                      reason="10_q_not_found" if sub_raw else "submissions_missing",
                      retry_not_before=(cutoff.date()+timedelta(days=7)).isoformat())
            if report:
                qr["reason"] = ("10_q_without_xbrl" if report["isXBRL"] != 1 else
                                "companyfacts_reader_rejected" if rec["state"] == "production_reader_rejected" else
                                "companyfacts_missing")
                if rec["state"] == "same_bytes_replayed" and report["isXBRL"] == 1:
                    qr.update(quarter_score(cik, symbol, response, payload, report["accessionNumber"], report["reportDate"]))
            quarter.append(qr)
        records.append(rec)
    return records, quarter, detailed


def _part(task):
    return replay_partition(*task)


def run(root, source, at, workers=1):
    selected = cohort(root)
    chunk = (len(selected)+workers-1)//workers
    tasks = [(root, source, at, selected[i:i+chunk]) for i in range(0,len(selected),chunk)]
    if workers == 1:
        results = map(_part,tasks)
    else:
        with ProcessPoolExecutor(max_workers=workers) as workers_pool:
            results = list(workers_pool.map(_part,tasks))
    records, quarter, detailed = (list() for _ in range(3))
    for r,q,d in results:
        records.extend(r)
        quarter.extend(q)
        detailed.extend(d)
    changes = [r for r in records if r["state"]=="same_bytes_replayed" and
               (r["strict_before"]["score"],r["strict_before"]["components"]) !=
               (r["strict_after"]["score"],r["strict_after"]["components"])]
    aliases_changed = [r for r in records if r.get("aliases_used") and
               (r["exact_encoding_after"]["score"],r["exact_encoding_after"]["components"]) !=
               (r["alias_after"]["score"],r["alias_after"]["components"])]
    format_changed = [r for r in records if r.get("raw_cik_type")=="unpadded_str" and
               (r["strict_after"]["score"],r["strict_after"]["components"]) !=
               (r["exact_encoding_after"]["score"],r["exact_encoding_after"]["components"])]
    return dict(cutoff=at, mode="research_only_not_frozen_input", expected=714,
                status_counts=Counter(r["state"] for r in records),
                strict_cik_gate_accepted_by_type=Counter(r["raw_cik_type"] for r in records if "raw_cik_type" in r),
                strict_score_or_components_changed=[r["symbol"] for r in changes],
                alias_score_or_components_changed=[r["symbol"] for r in aliases_changed],
                exact_encoding_score_or_components_changed=[r["symbol"] for r in format_changed],
                quarter_status=Counter(r["reason"] for r in quarter), quarter=quarter,
                concept_diagnostics=detailed, issuers=records)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True, help="Separate staging path, not a production input")
    cli.add_argument("--as-of", type=datetime.fromisoformat, required=True)
    cli.add_argument("--summary", type=Path, help="Optional compact machine-readable summary")
    cli.add_argument("--workers", type=int, choices=range(1,9), default=1, help="Local CPU only; no network requests")
    args=cli.parse_args()
    paths = [p.resolve() for p in (args.output, args.summary) if p is not None]
    if (args.as_of.tzinfo is None or any(p.is_relative_to(ROOT / "data") for p in paths)
            or len(set(paths)) != len(paths)):
        cli.error("timezone-aware cutoff and separate staging files required")
    report = run(ROOT, args.source, args.as_of, args.workers)
    brief = {k:v for k,v in report.items() if k not in ("issuers","quarter","concept_diagnostics")}
    print(json.dumps(brief, default=str))
    raw = (json.dumps(report, default=str, ensure_ascii=False, separators=(",",":"))+"\n").encode("utf-8")
    result = gzip.compress(raw, mtime=0) if args.output.suffix == ".gz" else raw
    args.output.write_bytes(result)
    if args.summary:
        brief.update(detail_sha256=sha256(result).hexdigest(), detail_file=args.output.name,
                     diagnosed_count=len(report["concept_diagnostics"]),
                     annual_alias_insertions=sum(bool(r.get("aliases_used")) for r in report["issuers"]),
                     quarters_with_10_q=sum(r["filing"] is not None for r in report["quarter"]))
        args.summary.write_text(json.dumps(brief, default=str, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
