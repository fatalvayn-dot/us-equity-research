"""Isolated synthetic acceptance exercise. No access to provider, repository or production state."""
import argparse
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO
import json
from math import sin
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from scripts.atlas_intake import capture
from scripts import atlas_pilot as pilot
from scripts.atlas_acceptance import history, publication_guard
from scripts.atlas_bundle import inspect_bundle
from scripts.atlas_model import digest, trading
from scripts.atlas_outcomes import reconcile
from scripts import atlas_sector
from equity_research.fields import SPECS
from equity_research.transport import Response
from types import SimpleNamespace
from scripts.daily_research_r import SecReader

FIRST = "2026-12-16"
SECOND = "2026-12-17"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def documents(url,accept):
    if accept=="text/html":
        body = b"Item 1. Business We generate revenue from subscription fees. Item 1A. Risk Factors"
    else:
        cik = url.split("CIK")[-1][:10]
        recent = dict(form=["8-K","10-K"],filingDate=["2026-12-15","2026-02-01"],
                      accessionNumber=[cik+"-26-000002",cik+"-26-000001"],
                      primaryDocument=["sample.htm","annual.htm"],items=["1.01",""])
        body = json.dumps(dict(cik=cik,filings=dict(recent=recent))).encode()
    return SimpleNamespace(body=body)


def profiles(rows, session, *, measure=None):
    """Exercise the production mapper, fiscal selection, share dates and receipt."""
    now = datetime.fromisoformat(session+"T22:00:00+00:00")

    def company(url):
        if measure:
            return measure("facts", fixture, url)
        return fixture(url)

    def fixture(url):
        cik = url.split("CIK")[-1][:10]
        facts = {}
        for key, value in dict(net_income=6,operating_cash_flow=9,capital_expenditure=3,revenue=80).items():
            fact = dict(start="2025-01-01",end="2025-12-31",filed="2026-02-01",
                        form="10-K",val=value,accn=cik+"-26-000001")
            facts[SPECS[key].tag] = dict(units=dict(USD=[fact]))
        for tag in ("Assets", "StockholdersEquity"):
            instant = dict(end="2025-12-31", filed="2026-02-01", form="10-K",
                           val=8, accn=cik+"-26-000001")
            facts[tag] = dict(units=dict(USD=[instant]))
        shares = dict(end="2026-09-30",filed="2026-10-15",form="10-Q",
                      val=100,accn=cik+"-26-000003")
        dei = dict(EntityCommonStockSharesOutstanding=dict(units=dict(shares=[shares])))
        obj = dict(cik=cik,entityName="SIM",facts={"us-gaap":facts,"dei":dei})
        return Response(url,json.dumps(obj).encode(),now),None

    def basis(symbols,session,mode):
        def chunk(batch):
            return {s:{session:(Decimal(1),)} for s in batch}
        if not measure:
            return chunk(symbols)
        return {s: v for i in range(0, len(symbols), 20)
                for s, v in measure("iex", chunk, symbols[i:i+20]).items()}

    proof = dict(price=dict(value=Decimal(1)),disclosed_shares=dict(value=100))
    with patch.object(atlas_sector,"valuation_operand",return_value=(proof,None)), \
            patch.object(atlas_sector,"datetime",wraps=datetime) as clock:
        clock.now.return_value=now
        atlas_sector.enrich(rows,session,basis,SimpleNamespace(get=company))


def labels(report):
    """Count forbidden dictionary keys in addition to the production field allowlist."""
    if isinstance(report,dict):
        return sum(bool(re.search(r"(?i)price|quote|^close$|^open$|^raw|response|^bars$|secret|token|^payload$|^volume$", k))
                   + labels(v) for k,v in report.items())
    if isinstance(report,list):
        return sum(labels(v) for v in report)
    return 0


def rehearse(count, screen=None):
    require(count in (25,100), "Desteklenmeyen deney boyutu.")
    started = perf_counter()
    sectors = list(pilot.GROUPS)
    universe = {f"SIM{i:03}":sectors[i%len(sectors)] for i in range(count)}
    members = {s:str(8000000000+i) for i,s in enumerate(universe)}
    scores = {c:dict(session=FIRST,score=60+i%38,coverage_pct=90,confidence="Orta",
                     ranking_eligible=True,run_id=None if i%9==0 else i+1,reasons=[])
              for i,c in enumerate(members.values())}
    dates = [str(date.fromisoformat(SECOND)-timedelta(days=i)) for i in range(760,-1,-1)]
    dates = [d for d in dates if date.fromisoformat(d).weekday()<5]
    data = {s:{day:1+(.0004*(i%5)+.0001)*j+.012*sin(j/5+i) for j,day in enumerate(dates)}
            for i,s in enumerate([*members,"SPY"])}
    marker = {"scores":digest(scores),"forward":digest(members)}
    evidence = []
    for kind,topic,scope,host in [("news","demand","SIM001","www.reuters.com"),
                                  ("macro","policy","US","www.federalreserve.gov")]:
        item = dict(title="never-copy-title", categories=[], url="https://"+host+"/synthetic.htm",
                    published_at_utc="2026-12-15T18:00:00Z")
        evidence.append(dict(kind=kind,topic=topic,scope=scope,
                             news=dict(status="ok",items=[item,item],source_sha256=digest(item),
                                       retrieved_at_utc="2026-12-15T18:01:00Z")))
    partial = True

    def collected(symbols, session, **kwargs):
        subset = {s:series for s,series in data.items() if s in symbols}
        if partial:
            del subset["SIM000"]
        return subset, {}, {}, 0

    with TemporaryDirectory() as tmp, patch.dict(os.environ, clear=True,
            SEC_USER_AGENT="synthetic",ALPACA_API_KEY_ID="synthetic"), \
            patch("socket.socket.connect",side_effect=AssertionError("Network prohibited")), \
            patch.object(pilot,"PILOT",universe),patch.object(pilot,"VERSION","synthetic"), \
            patch.object(pilot,"datetime",wraps=datetime) as clock, \
            patch.object(pilot,"sources",return_value=(members,scores,{},marker)), \
            patch.object(SecReader,"get",side_effect=documents), patch.object(pilot,"enrich",profiles), \
            patch.object(pilot,"collect_bars",side_effect=collected),redirect_stdout(StringIO()):
        root = Path(tmp)
        out = root/"daily"
        index = root/"atlas-intake.json"
        index.write_text(json.dumps(capture(evidence,datetime(2026,12,15,19,tzinfo=timezone.utc))))
        clock.now.return_value = datetime(2026,12,17,4,50,tzinfo=timezone.utc)
        try:
            pilot.run(root,out,live=True)
        except ValueError as exc:
            require("Eksik tahmin sayısı 4." in str(exc), "Beklenmedik red nedeni.")
        else:
            raise ValueError("Eksik seans kabul edildi.")
        require(not out.exists(), "Kısmi rapor yayımlandı.")
        partial = False
        complete_start = perf_counter()
        total = pilot.run(root,out,live=True)
        elapsed = perf_counter()-complete_start
        require(total["accepted"] == count*4, "Hatalı kabul sayısı.")
        require(inspect_bundle(out,universe,FIRST)==count*4,"İlk kayıt geçersiz.")
        original = (out/"state.json").read_bytes()
        query = pilot.run(root,root/"query",live=True,symbol="SIM001")
        require((out/"state.json").read_bytes()==original, "Sorgu günlük defteri değiştirdi.")
        clock.now.return_value += timedelta(days=1)
        pilot.run(root,out,live=True)
        require(inspect_bundle(out,universe,SECOND)==count*4,"İkinci kayıt geçersiz.")
        report = json.loads((out/"atlas.json").read_bytes())
        require(report["availability"]["accepted"]==2 and report["availability"]["duplicates"]==2
                and len(report["rows"][1]["context"]["signals"])==2
                and len(report["rows"][0]["context"]["signals"])==1
                and "never-copy-title" not in (out/"Atlas.html").read_text(), "Olay aktarımı tutarsız.")
        state = json.loads((out/"state.json").read_bytes())
        require(total["ready"]==count and len(report["sectorCoverage"])==7
                and sum(r["ready"] for r in report["sectorCoverage"])==count
                and all(r["sectorView"]["shareRef"] for r in report["rows"]), "Sektör kapsamı eksik.")
        require(total["cards"]==count and total["sourced"]==sum(bool(s["run_id"]) for s in scores.values())
                and total["aiResearch"]==0 and all(
                    r["businessProof"] and "abonelik" in r["card"]["business"]
                    and r["card"]["eventRefs"] and r["card"]["riskNote"] and r["card"]["counterpoint"]
                    and r["card"]["evidence"]==r["filings"][0]["accession"]
                    and r["card"]["fundamentals"] for r in report["rows"]), "Kart kanıtı eksik.")
        require(state[0] == json.loads(original)[0],"İlk kayıt değişti.")
        require(all(r["action"]!="AL" for r in report["rows"]), "Teyitsiz AL.")
        require(report["pending"]==count*8,"İki günlük kayıt sayısı yanlış.")
        if screen is not None:
            dest = Path(screen)
            if dest.suffix != ".html" or dest.exists():
                raise ValueError("Deney ekranı yeni bir HTML dosyası olmalı.")
            dest.write_text((out/"Atlas.html").read_text(encoding="utf-8"),encoding="utf-8")
        future = trading(FIRST,128)
        simulated = {s:dict.fromkeys(future,1) for s in data}
        for i in (5,21,63,126,127):
            today = future[i]
            pilot.settle(state,simulated,today)
            head = state[-1]["hash"]
            pilot.settle(state,simulated,today)
            require(state[-1]["hash"]==head,"Çift vade kaydı.")
            history(state,universe)
            pending,late,realized = reconcile(state,today)
            require(not late and pending+len(realized)==count*8,"Vade tutarsızlığı.")
        require(not pending,"Açık vade kaldı.")
        require(all(b["phase"]=="Kapandı" for b in pilot.book_report(state,today)),
                "Sanal sepet kapanmadı.")
        publication_guard([state,report])
        forbidden = labels([state,report])
        require(not forbidden,"Yayım dışı alan.")
        return dict(mode="synthetic",companies=count,cards=total["cards"],sourced=total["sourced"],
                    aiResearch=total["aiResearch"],forecasts=total["accepted"],
                    pending=report["pending"],blocked=(count-1)*4,completed=len(realized),
                    sectorProfiles=len({r["sector"] for r in report["rows"]
                                        if r["sectorView"]["basisStatus"]=="Tam"}),
                    query=query["companies"],forbidden=forbidden,
                    scanMs=round(1000*elapsed),totalMs=round(1000*(perf_counter()-started)))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--companies", type=int,choices=[25,100],default=25)
    cli.add_argument("--screen",type=Path)
    args=cli.parse_args()
    print(json.dumps(rehearse(args.companies,args.screen)))
