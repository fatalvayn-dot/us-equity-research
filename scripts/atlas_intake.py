"""Pipe an authorized RSS digest batch through stdin. Emit only filtered receipts."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

from equity_research.forward_closing import digest, utc
from scripts.atlas_context import classify, KEYS
from scripts.score_ledger import loads

LIMIT = 2_000_000
HASH = re.compile("[0-9a-f]{64}")


def capture(batches, now):
    """news is market_radar_pilot.news_digest's result. No network or persistent payload."""
    if not isinstance(batches,list) or len(batches)>200:
        raise ValueError("Geçersiz kaynak sayısı.")
    now = utc(now)
    data = dict(channels=[], receipts=[], invalid=0, unavailable=0)
    for batch in batches:
        try:
            feed, kind, topic, scope = (batch[k] for k in ("news","kind","topic","scope"))
            if kind not in ("macro","news") or not isinstance(feed,dict):
                raise ValueError
            if feed.get("status") != "ok":
                data["unavailable"] += 1
                continue
            retrieved = utc(feed["retrieved_at_utc"])
            items, fingerprint = feed["items"], feed["source_sha256"]
            if (retrieved>now or not HASH.fullmatch(fingerprint) or not isinstance(items,list)
                    or len(items)>30 or not isinstance(scope,str)
                    or not re.fullmatch(r"(?:[A-Z][A-Z0-9.-]{0,11}|sector:[a-zA-ZÇĞİÖŞÜçğıöşü ]{1,40})",scope)):
                raise ValueError
        except (KeyError,TypeError,ValueError,OverflowError):
            data["invalid"] += 1
            continue
        if kind not in data["channels"]:
            data["channels"].append(kind)
        for item in items:
            try:
                event = dict(kind=kind, topic=topic, scope=scope, url=item["url"],
                             published=utc(item["published_at_utc"]).isoformat(), seen=now.isoformat())
                # Reject undated, future-dated or unapproved locators before serialization.
                status,_ = classify(event,now,{scope},set())
                if status=="invalid" or utc(event["published"])>retrieved:
                    raise ValueError
            except (KeyError,TypeError,ValueError,OverflowError):
                data["invalid"] += 1
                continue
            data["receipts"].append(dict(event, feedHash=fingerprint, retrieved=retrieved.isoformat()))
    result = dict(data, evidence=digest(data))
    if len(data["receipts"])>2000 or len(json.dumps(result).encode())>LIMIT:
        raise ValueError("Kayıt sınırı aşıldı.")
    return result


def read_intake(path):
    src = Path(path)
    if src.is_symlink():
        raise ValueError("Kaynak bağlantısı reddedildi.")
    if not src.exists():
        return None
    if not src.is_file() or src.stat().st_size>LIMIT:
        raise ValueError("Geçersiz kaynak dosyası.")
    data = loads(src.read_bytes())
    if (not isinstance(data,dict) or set(data)!={"channels","receipts","invalid","unavailable","evidence"}
            or data.pop("evidence")!=digest(data)
            or any(type(data[k]) is not int or data[k]<0 for k in ("invalid","unavailable"))
            or not isinstance(data["channels"],list)
            or any(k not in ("news","macro") for k in data["channels"])
            or not isinstance(data["receipts"],list) or len(data["receipts"])>2000):
        raise ValueError("Kaynak bütünlüğü doğrulanamadı.")
    for r in data["receipts"]:
        if (not isinstance(r,dict) or set(r)!=KEYS|{"feedHash","retrieved"}
                or not all(isinstance(v,str) for v in r.values()) or not HASH.fullmatch(r["feedHash"])
                or r["kind"] not in data["channels"]
                or not utc(r["published"])<=utc(r["retrieved"])<=utc(r["seen"])):
            raise ValueError("Kaynak zamanı veya izi tutarsız.")
    return data


if __name__=="__main__":
    try:
        raw = sys.stdin.buffer.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError
        print(json.dumps(capture(loads(raw), datetime.now(timezone.utc))))
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise SystemExit("Kaynak paketi okunamadı.") from None
