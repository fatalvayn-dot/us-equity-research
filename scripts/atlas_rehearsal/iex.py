"""Independent IEX-only rehearsal. Never trains or authorizes a client."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import json
from . import entry17
from .boundary import close_utc, LOCK, NY
from .daily import D
from .sec12 import Version, select
from .vendors import daily, evidence, require

ISSUERS = ("SLB","RE","INFO","IVZ","NCLH","CB")
FIELDS = ("Assets","StockholdersEquity","NetIncomeLoss","NetCashProvidedByUsedInOperatingActivities")
DATES_RUN = "50620298635"


def ticker(uid, d):
    if uid == "RE" and d >= "2023-07-10":
        return "EG"
    if uid == "INFO" and d >= "2022-02-28":
        return None
    return uid


def windows(year):
    days = [d for d in D if d.startswith(str(year))]
    return [days[j:j+28] for j in range(0,140,7)]


def fixture():
    bars = defaultdict(list)
    proofs = {}
    for year in (2022,2023):
        for day in sorted({d for w in windows(year) for d in w}):
            for uid in (*ISSUERS,"SPY"):
                symbol = ticker(uid,day)
                if symbol is None:
                    continue
                seen = close_utc(day)+timedelta(minutes=1)
                proofs[uid,day] = dict(key=("iex",symbol,day), observed=seen, source_at=seen, exit=seen,
                                       split=seen, dividend=seen, terminal=False)
                stamp = datetime.fromisoformat(day).replace(tzinfo=NY)
                bars[symbol].append(dict(t=stamp.isoformat(),o=1,h=1,l=1,c=1))
    return {s:dict(feed="iex",adjustment="raw",response=dict(bars={s:rows}))
            for s,rows in bars.items()}, proofs


def sec_fixture(uid, cut):
    # Synthetic accession only. Never manufacture a timestamp for a real filing.
    first = cut-timedelta(days=4)
    versions, registry = [], {}
    for tag in FIELDS:
        key = (uid,"SIM_PERIOD",tag,"USD","consolidated")
        v = Version(key,"SIM-"+uid,"",first-timedelta(days=1))
        versions.append(v)
        registry[key] = {v.accession:(v,first,first+timedelta(minutes=1),"SIM_RECEIPT")}
    return versions, registry


def verified(uid, cut, versions, registry):
    if len(versions) != 4:
        return False
    keys = {v.key for v in versions}
    if ({k[2] for k in keys} != set(FIELDS) or len({k[1] for k in keys}) != 1
            or any(k[0]!=uid or k[3:]!=("USD","consolidated") for k in keys)):
        return False
    selected = {select(k,cut,versions,registry.get(k,{})) for k in keys}
    return len(selected)==1 and None not in selected


def inspect(bars, proofs, filings):
    masks = {s:daily("iex",s,p) for s,p in bars.items()}
    summary = {}
    for year in (2022,2023):
        counts = Counter()
        bound = close_utc(windows(2023)[0][21]) if year == 2022 else LOCK
        for w in windows(year):
            cut = close_utc(w[21])
            for uid in ISSUERS:
                counts["planned"] += 1
                gaps = set()
                if ticker(uid,w[-1]) is None:
                    counts["terminal_unknown"] += 1
                    continue
                # A 21-session return ending yesterday needs 22 observations.
                # Do not silently fetch the prior year or shift this decision.
                i = D.index(w[21])
                if i < 22 or D[i-22] < w[0][:4]+"-01-01":
                    gaps.add("WARMUP")
                if not verified(uid,cut,*filings(uid,cut)):
                    gaps.add("SEC_PIT")
                history = [d for d in D[max(0,i-22):i] if d[:4] == w[0][:4]]
                for security in (uid,"SPY"):
                    for day in history+w[22:28]:
                        symbol = ticker(security,day)
                        if day not in masks.get(symbol,()):
                            gaps.add("SPY_GAP" if security=="SPY" else "BAR_GAP")
                            continue
                        gaps.update(evidence("iex",symbol,day,proofs.get((security,day)),
                                             cut if day<w[21] else bound))
                counts.update(gaps or {"fixture_paired"})
        summary[str(year)] = dict(counts)
    metadata = dict(source="iex", scope="synthetic", years=summary, horizon=5,
                    prior_date_check=DATES_RUN)
    digest = entry17.sha(entry17.encode(metadata).encode())
    receipt = entry17.run(5,coverage=digest)["receipt"]
    require(not receipt["selection"] and receipt["status"]=="REJECTED"
            and receipt["summary"]["sealed"]==[2024,2025])
    return dict(metadata, coverage_ref=digest, entry17=receipt["status"], selection=False)


def rehearse():
    return inspect(*fixture(),sec_fixture)


if __name__ == "__main__":
    print(json.dumps(rehearse(), sort_keys=True))
