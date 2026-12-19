"""Point-in-time metadata for research, with no provider payload or price projection."""
from datetime import date, timedelta
from pathlib import Path
import re
from urllib.parse import urlsplit

from equity_research.forward_closing import close_for, digest, utc
from scripts.score_ledger import loads

TOPICS = {"policy":"Para politikası", "inflation":"Enflasyon", "jobs":"İstihdam",
          "growth":"Ekonomik faaliyet", "budget":"Maliye politikası",
          "supply":"Tedarik", "demand":"Talep", "contract":"Sözleşme",
          "management":"Yönetim", "earnings":"Finansal sonuç", "regulation":"Düzenleme",
          "regional":"Bölgesel gelişme", "market":"Piyasa gelişmesi"}
HOSTS = {"www.federalreserve.gov":{"policy","regulation"},
         "www.bls.gov":{"jobs","inflation"}, "www.bea.gov":{"growth","inflation"},
         "home.treasury.gov":{"budget","regulation"}}
PRESS = {"www.reuters.com","apnews.com"}
KEYS = {"kind","topic","scope","published","seen","url"}


def capabilities():
    """Only reviewed calendars and native reporting currencies can become selectable."""
    return [
        dict(region="US",currency="USD",zone="America/New_York",calendar="NYSE",
             benchmark="SPY",supported=True,fx=False,blockers=[]),
        dict(region="BIST",currency="TRY",zone="Europe/Istanbul",calendar=None,
             benchmark=None,supported=False,fx=False,
             blockers=["İşlem takvimi","KAP ve şirket kimliği","Yerel kıyas","Kur ve veri hakları"]),
        dict(region="EU",currency=None,zone=None,calendar=None,benchmark=None,
             supported=False,fx=False,
             blockers=["Ülke ve borsa seçimi","Yerel takvim ve para birimi",
                       "Bildirim ve kimlik eşleştirme","Yerel kıyas","Kur ve veri hakları"]),
    ]


def market(region, currency, session):
    profile = next((p for p in capabilities() if p["region"]==region and p["supported"]),None)
    if not profile or currency!=profile["currency"]:
        raise ValueError("Yalnızca ABD ve USD destekleniyor. BIST, Avrupa ve kur dönüşümü kapalı.")
    end = close_for(date.fromisoformat(session))
    if end is None:
        raise ValueError("Kapalı borsa günü.")
    return dict(profile,cutoff=end.isoformat())


def read_sources(path):
    if path is None:
        return None
    src = Path(path)
    if not src.is_file() or src.is_symlink() or src.stat().st_size > 2_000_000:
        raise ValueError("Olay dizini yok veya boyut sınırını aşıyor.")
    events = loads(src.read_bytes())
    if not isinstance(events, list) or len(events) > 2000:
        raise ValueError("Olay dizini liste olmalıdır. Sınır 2000 kayıttır.")
    return events


def classify(event, cutoff, companies, sectors):
    if (not isinstance(event,dict) or set(event) != KEYS
            or any(not isinstance(v,str) or len(v)>512 for v in event.values())):
        return "invalid", None
    link = event["url"]
    if not re.fullmatch(r"https://[a-z0-9.]+/[a-zA-Z0-9/_~.-]+",link) or ".." in link:
        return "invalid", None
    host = urlsplit(link).netloc
    topic, kind, scope = event["topic"], event["kind"], event["scope"]
    if kind == "macro":
        if scope != "US" or topic not in HOSTS.get(host, set()):
            return "invalid", None
    elif (kind != "news" or host not in PRESS or topic not in TOPICS
          or scope not in companies | sectors | {"US"}):
        return "invalid", None
    try:
        seen, published = utc(event["seen"]), utc(event["published"])
    except (ValueError, OverflowError):
        return "invalid", None
    if seen < published:
        return "invalid", None
    if seen > cutoff:
        return "late", None
    if cutoff-published > timedelta(days=30 if kind=="macro" else 7):
        return "stale", None
    return "accepted", dict(kind=kind, scope=scope, topic=TOPICS[topic], url=link,
                            published=published.isoformat(), seen=seen.isoformat(),
                            evidence=digest(event))


def annotate(rows, session, events, intake=None):
    cutoff = utc(market("US","USD",session)["cutoff"])
    companies = {r["symbol"] for r in rows}
    sectors = {"sector:"+r["sector"] for r in rows}
    stats = dict(rejected=0, late=0, stale=0, invalid=0, duplicates=0, accepted=0)
    unique = {}
    intake = intake or dict(invalid=0,unavailable=0,receipts=[],channels=[])
    stats.update(invalid=intake["invalid"], rejected=intake["invalid"], unavailable=intake["unavailable"])
    combined = [(event,None) for event in events or []]
    for receipt in intake["receipts"]:
        combined.append(({k:receipt[k] for k in KEYS},receipt))
    for event, receipt in combined:
        status, item = classify(event,cutoff,companies,sectors)
        if item and receipt:
            item.update(feedHash=receipt["feedHash"], retrieved=receipt["retrieved"],
                        evidence=digest(receipt))
        if status != "accepted":
            stats[status] += 1
            stats["rejected"] += 1
            continue
        key = item["url"], item["scope"]
        if key in unique:
            stats["duplicates"] += 1
            if unique[key]["seen"] <= item["seen"]:
                continue
        unique[key] = item
    stats["accepted"] = len(unique)
    for row in rows:
        relevant = {"US", row["symbol"], "sector:"+row["sector"]}
        signals, labels = [], {}
        for kind in ("news","macro"):
            selected = [i for i in unique.values() if i["kind"] == kind and i["scope"] in relevant]
            status = ("Kaynak bağlı değil" if events is None and kind not in intake["channels"] else "Kayıt var" if selected
                      else "Geçerli kayıt yok" if stats["rejected"] else "Eşleşme yok")
            labels[kind+"Status"] = status
            signals.extend(sorted(selected,key=lambda i:(i["published"],i["url"]),reverse=True)[:5])
        row["context"] = dict(signals=signals, **labels)
    return stats
