"""Read-only Atlas view of the verified rotating ledger, without extra market calls."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from equity_research.sector_policy import definite_primary_activity_exclusion, excluded_banking_or_insurance
from scripts import estimated_shariah, research_candidate_ledger as journal
from scripts import rotating_preliminary_v3 as rotation, score_ledger as ledger
from scripts.atlas_pilot import PILOT
from scripts.atlas_routing import ACTIVITY, CHECKS, routes
from scripts.atlas_scale import manifest
from scripts.atlas_sector import FIELDS, LABELS, PROFILES
from scripts.daily_research_r import latest
from scripts.sp_shariah_screen import registry
from scripts.us_market_data_probe import session_lag

LABELS = {**LABELS, "operating_income":"Faaliyet kârı"}
MISSING = {
    "alcohol_activity":"alkollü içecek üretimi", "financial_policy":"finans sektörü filtresi",
    "sic_conflict":"sektör kodu değişti",
    "sec_unavailable": "SEC erişimi", "sec_invalid": "SEC doğrulaması",
    "annual_period_missing": "yıllık dönem", "financial_strength_missing": "finansal güç",
    "growth_missing": "büyüme", "cash_flow_missing": "nakit akışı",
    "profitability_missing": "kârlılık", "valuation_missing": "değerleme",
    "risk_missing": "risk", "runtime_budget": "süre", "market_reference_missing": "referans seans",
    "market_short_history": "kısa seri", "share_class_unverified": "pay sınıfı",
    "split_basis_unverified": "bölünme düzeltmesi", "market_unavailable": "piyasa verisi",
    "model_missing": "sektör profili", "registry_missing": "dışlama listesi",
    "financial_review_pending": "mali inceleme", "alternative_concept": "alternatif muhasebe tanımı",
    "annual_unverified": "yıllık alan teyidi", "screen_conflict": "katılım kaydı",
}
ISSUES = {"classifications":"Tarihli SEC sektör kaydı kullanılamadı","manifest_100":"100 şirket listesi doğrulanamadı",
          "registry":"Dışlama listesi doğrulanamadı", "screening":"Katılım belgesi doğrulanamadı",
          "journal":"Sonuç defteri doğrulanamadı"}
STATES = {"current":"son seans", "prior":"önceki seans", "missing":"kayıt yok",
          "conflict":"kayıt tutarsız", "excluded":"kapsam dışı"}
BAD = (ValueError, TypeError, AttributeError, KeyError, IndexError, ArithmeticError, OSError)


def screens(rows, members, day, codes):
    status = {}
    for item in rows:
        cik = item.get("issuer_id") if isinstance(item, dict) else None
        if not isinstance(cik, str) or cik not in members:
            continue
        try:
            estimated_shariah.validate_row(item)
            if (members[cik] != item["symbol"] or
                    item["reference_session"] != day):
                raise ValueError("participation identity or date")
            sic = (item["sic"] or {}).get("code")
            if sic:
                codes[cik] = sic
            if (item["status"] == "UYGUNSUZ" or definite_primary_activity_exclusion(sic)
                    or excluded_banking_or_insurance(sic)):
                status[cik] = "uygunsuz"
            elif cik in status:
                raise ValueError("duplicate screen")
            else:
                status[cik] = "tahmini" if item["status"] == "TAHMİNİ UYGUN" else "belirsiz"
        except BAD:
            if status.get(cik) != "uygunsuz":
                status[cik] = "teyitsiz"
    return status


def research_row(symbol, cik, sector, row, session, now, part, excluded, route, current_sic):
    # Never copy arbitrary source fields, exception messages or proposal outputs.
    family = route.get("family")
    mismatch = bool(current_sic and route and current_sic!=route["sic"])
    if mismatch or part=="teyitsiz":
        family = None
    result = dict(symbol=symbol, issuer_id=cik, sector=sector, score=None, coverage=None, count=None,
                  industry=route.get("industry"), sic=route.get("sic"), family=family,
                  source=route.get("evidence"), policy_hold=route.get("hold"),
                  session=None, lag=None, confidence=None, deep_score=None, decision="BEKLE",
                  participation=part, state="missing", blockers=[], sector_gaps=[], run_id=None)
    hold = "alcohol_activity" if (cik,symbol) in ACTIVITY else route.get("hold")
    if hold:
        return dict(result,state="excluded",decision="KAPSAM DIŞI",blockers=[hold],policy_hold=hold)
    if (excluded is not None and cik in excluded) or part == "uygunsuz":
        return dict(result, state="excluded", participation="uygunsuz", decision="KAPSAM DIŞI")
    if row is None:
        return result
    try:
        if not set(row) <= ledger.ROW_KEYS | ledger.EXTRA_KEYS | ledger.MAP_EXTRA:
            raise ValueError("unexpected input")
        rotation.validate_row({k:v for k,v in row.items() if k in ledger.ROW_KEYS | ledger.MAP_EXTRA}, {symbol})
        stamp = ledger.stamp(row["run_started_at"])
        day = ledger.day(row["session"])
        lag = session_lag(day, session)
        close = rotation.close_for(day)
        if (row["issuer_id"] != cik or row["model"] != rotation.PRELIMINARY_MODEL_VERSION
                or not ledger.positive(row["run_id"]) or not ledger.HEX.fullmatch(row["hash"])
                or lag is None or close is None or stamp > now or stamp < close+timedelta(minutes=16)):
            raise ValueError("identity or time")
        reasons = set(row["reasons"])
        gaps = []
        if mismatch:
            reasons.add("sic_conflict")
        if sector not in PROFILES and not family:
            reasons.add("model_missing")
        elif ("input_map_version" not in row or any(k.startswith("sec_") for k in reasons)
              or reasons & {"runtime_budget", "annual_period_missing"}):
            reasons.add("annual_unverified")
        else:
            required = {f for metric in PROFILES.get(sector,()) for f in FIELDS[metric]}
            required.update(CHECKS.get(family,()))
            gaps = sorted(f for f in required if "annual_missing_"+f in reasons)
            if any(x["field"] in required for x in row["input_map_receipts"]):
                reasons.add("alternative_concept")
        if excluded is None:
            reasons.add("registry_missing")
        if part == "teyitsiz":
            reasons.add("screen_conflict")
        return dict(result, score=row["score"], coverage=row["coverage_pct"],
                    count=row["component_count"], confidence=row["confidence"],
                    session=day.isoformat(), lag=lag, state="prior" if lag else "current",
                    run_id=row["run_id"], sector_gaps=gaps,
                    blockers=[key for key in MISSING if key in reasons])
    except BAD:
        return dict(result, state="conflict")


def summarize(rows):
    return dict(size=len(rows),
                observed=sum(r["state"] in ("current","prior") for r in rows),
                scored=sum(r["score"] is not None for r in rows),
                current=sum(r["state"]=="current" and r["score"] is not None for r in rows),
                complete=sum(r["count"]==6 for r in rows),
                sector=sum(r["sector"] is not None or r["family"] is not None for r in rows),
                classified=sum(r["industry"] is not None for r in rows),
                models=sum(r["family"] is not None for r in rows),
                excluded=sum(r["state"]=="excluded" for r in rows),
                conflicts=sum(r["state"]=="conflict" for r in rows))


def build(data, members, now, screening=(), events=None):
    """Accept latest() from a verified ledger only. Never substitute an older score."""
    session, _ = rotation.completed_session(now-timedelta(minutes=16))
    by_symbol = {s:c for c,s in members.items()}
    if len(by_symbol)!=666 or len(members)!=666 or not PILOT.keys() <= by_symbol.keys():
        raise ValueError("universe identity")
    issues = []
    groups = [list(PILOT)]
    profiles = dict(PILOT)
    try:
        roster = manifest()
        if len(roster)!=100 or any(by_symbol.get(s)!=item[0] for s,item in roster.items()):
            raise ValueError("manifest conflict")
        profiles.update({s:item[1] for s,item in roster.items()})
        groups.append(list(roster))
    except BAD:
        issues.append("manifest_100")
    groups.append(sorted(by_symbol))
    try:
        excluded = registry()
    except BAD:
        excluded = None
        issues.append("registry")
    try:
        routing = routes(members,now)
    except BAD:
        routing = {}
        issues.append("classifications")
    codes = {}
    part = screens(screening, members, session.isoformat(),codes)
    if "teyitsiz" in part.values():
        issues.append("screening")
    rows = {s:research_row(s,c,profiles.get(s),data.get(c),session,now,
                           part.get(c,"incelenmedi"),excluded,routing.get(s,{}),codes.get(c))
            for s,c in sorted(by_symbol.items())}
    stats = [dict(summarize([rows[s] for s in group]),
                  recorded=sum(by_symbol[s] in data for s in group))
             for group in groups]
    outcomes = None
    if events is not None:
        try:
            records, results, _ = journal.verify(events,members)
            if any(ledger.stamp(e["created_at"]) > now for e in events):
                raise ValueError("future journal")
            done = {x["decision_hash"] for x in results}
            due = min((r["due_session"] for r in records if r["hash"] not in done), default=None)
            outcomes = dict(journal.summary(records,results), due=due)
        except BAD:
            issues.append("journal")
    return dict(session=session.isoformat(), generated=now.astimezone(timezone.utc).isoformat(),
                rows=rows, cohorts=stats, issues=issues, outcomes=outcomes)


def number(x):
    if x is None:
        return "—"
    return f"{x:.2f}".replace(".",",")


def render(view, full=False, *, screening_attached=True):
    rows = view["rows"]
    lines = ["", "## ATLAS araştırma durumu", "",
             f"Referans seans {view['session']}. Rapor zamanı {view['generated']} (UTC).",
             "Ön puanlar doğrulanan son tarama kaydından gelir. Son denemede puan yoksa eski puan taşınmaz.",
             "Gruplar iç içedir. SPY yalnız karşılaştırma için kullanılır.", "",
             "| Şirket | Kaynak kaydı | Filtre sonrası ön puan | Son seansta puan | 6 bileşen | Sektör profili | Dışlanan | Tutarsız |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for item in view["cohorts"]:
        lines.append("| "+" | ".join(str(item[k]) for k in
            ("size","recorded","scored","current","complete","sector","excluded","conflicts"))+" |")
    all_stats = view["cohorts"][-1]
    if all_stats["classified"]:
        lines += ["", f'6 Aralık 2026 tarihli SEC sınıflandırması {all_stats["classified"]} şirketle eşleşti. '
                  f'{all_stats["models"]} şirkette sektör modeli için doğrudan kod eşleşmesi var. '
                  'Elle incelenmiş sektör istisnaları otomatik modele aktarılmadı.']
    for row in rows.values():
        if row["policy_hold"]:
            reason = MISSING[row["policy_hold"]]
            label = f'{row["symbol"]} · {reason}'
            lines.append(f'- [{label}]({row["source"]})' if row["source"] else "- "+label)
    parts = Counter(r["participation"] for r in rows.values())
    summary = "Katılım sonuçları bu rapora aktarılmadı. Aynı seansın günlük araştırma raporuna bakın."
    if screening_attached:
        summary = "Katılım taramasında durum dağılımı " + ", ".join(f"{key} ({n})" for key,n in sorted(parts.items())) + "."
    lines += ["", summary,
              "Derin puan ve yatırım onayı için ek kanıt gerekiyor. Tahmini uygunluk onay sayılmaz.",
              "Sektör profili, ilgili yıllık mali alanları kontrol etmek için kullanılır. Ön puan modeli değişmedi."]
    for issue in view["issues"]:
        lines.append(ISSUES[issue]+".")
    if (out := view["outcomes"]) is not None:
        lines += ["", "### İleriye dönük izleme", "",
                  "| Grup | Kayıt | Doğrulanan | Eksik sonuç | Bekleyen |",
                  "|---|---:|---:|---:|---:|"]
        for group in journal.TYPES:
            x = out[group]
            lines.append(f"| {group.capitalize()} | {x['registered']} | {x['verified']} | {x['missing']} | {x['pending']} |")
        if out["due"]:
            lines += ["", f"Bekleyen ilk ölçümün seans tarihi {out['due']}."]
    title = "Şirket ayrıntıları" if full else "25 şirketlik pilot"
    lines += ["", "### "+title, "",
              "| Sembol | SEC sektörü | Profil | Puan seansı | Ön puan | Tamlık (%) | Güven | Katılım | Durum | Eksikler ve kontroller |",
              "|---|---|---|---|---:|---:|---|---|---|---|"]
    for s in (rows if full else PILOT):
        r=rows[s]
        notes = [STATES[r["state"]]]
        notes.extend(LABELS[k] for k in r["sector_gaps"])
        notes.extend(MISSING[k] for k in r["blockers"])
        day = "—" if r["run_id"] is None else (
            f"[{r['session']}](https://github.com/{rotation.REPO}/actions/runs/{r['run_id']})")
        lines.append("| "+" | ".join((s, r["industry"] or "—", r["sector"] or r["family"] or "—", day, number(r["score"]),
                            number(r["coverage"]), r["confidence"] or "—",
                            r["participation"] if screening_attached or r["participation"] != "incelenmedi" else "veri aktarılmadı",
                            r["decision"], ", ".join(notes)))+" |")
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger",type=Path,required=True)
    parser.add_argument("--journal",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--full",action="store_true")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    members = rotation.frozen_members(now)
    batches = ledger.read_batches(args.ledger,members)
    if not batches:
        raise ValueError("Ön puan defteri boş")
    events = None
    journal_unavailable = False
    if args.journal:
        try:
            events = journal.read_events(args.journal,members)
        except BAD:
            journal_unavailable = True
    view = build(latest(batches),members,now,events=events)
    if journal_unavailable:
        view["issues"].append("journal")
    with args.output.open("x",encoding="utf-8") as out:
        out.write(render(view,args.full,screening_attached=False))
    print(ledger.canonical(dict(session=view["session"],cohorts=view["cohorts"],issues=view["issues"])))


if __name__=="__main__":
    main()
