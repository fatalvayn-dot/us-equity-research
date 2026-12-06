"""Versioned verified cohort membership for the live close writer."""
from datetime import datetime
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

SCHEMA = "us-forward-universe-history-v1"
VERSION_KEY = "evren_sürümü"
ENTRY_KEY = "evren_giriş_tarihi"
EVIDENCE_DATE_KEY = "evren_giriş_kanıtı"
NY = ZoneInfo("America/New_York")


def _stamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("universe effective timestamp must be timezone-aware")
    return parsed


def _identity(symbol, issuer):
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}", symbol):
        raise ValueError("invalid universe symbol")
    if not (symbol == "SPY" and issuer is None or symbol != "SPY" and
            isinstance(issuer, str) and re.fullmatch(r"[0-9]{10}", issuer)):
        raise ValueError("invalid universe issuer identity")
    return symbol, issuer


def _required(obj, name):
    value = obj.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("universe missing " + name)
    return value


def _binding(change, last, synthetic):
    verified = _stamp(change["effective_at"])
    sha = change["manifest_sha256"]
    if last and verified <= last:
        raise ValueError("universe verification must advance in time")
    if not synthetic and (not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha)):
        raise ValueError("exact score manifest SHA256 required")
    return verified, sha, _required(change, "reason"), _required(change, "evidence")


def from_history(history, manifest_sha256, scores, *, at, synthetic=False):
    if history.get("schema") != SCHEMA or not history.get("versions"):
        raise ValueError("versioned universe history is required")
    active, last = {}, None
    for version, change in enumerate(history["versions"], 1):
        if type(change["version"]) is not int or change["version"] != version:
            raise ValueError("universe versions must be consecutive")
        last, sha, reason, evidence = _binding(change, last, synthetic)
        day = last.astimezone(NY).date().isoformat()
        delta = {"version":version, "effective_at":last.isoformat(), "reason":reason,
                 "evidence":evidence, "added":[], "removed":[]}
        for side in ("removed","added"):
            if not isinstance(change[side], list):
                raise ValueError("universe change lists are required")
            for row in change[side]:
                if not isinstance(row, list) or len(row) not in (2,3):
                    raise ValueError("invalid universe change")
                symbol, issuer = _identity(*row[:2])
                member_reason = _required({"reason":row[2]},"reason") if len(row)==3 else reason
                if side == "removed":
                    if symbol not in active or active[symbol]["issuer_id"] != issuer:
                        raise ValueError("cannot remove another issuer or a nonmember")
                    del active[symbol]
                else:
                    if symbol in active or (issuer is not None and any(x["issuer_id"] == issuer for x in active.values())):
                        raise ValueError("duplicate universe symbol or issuer")
                    active[symbol] = {"issuer_id":issuer, ENTRY_KEY:day,
                        EVIDENCE_DATE_KEY:"önceki_geçmiş_bilinmiyor" if version==1 and not synthetic
                        else "doğrulanmış_sürüm_değişikliği"}
                delta[side].append({"symbol":symbol, "issuer_id":issuer, "reason":member_reason})
        if version > 1 and not (delta["added"] or delta["removed"]):
            raise ValueError("score-only refresh cannot advance universe version")
        for refresh in change.get("manifest_refreshes", []):
            last,sha,_,_ = _binding(refresh,last,synthetic)
    if last > at or sha != manifest_sha256:
        raise ValueError("latest effective universe does not bind the exact score manifest")
    expected = {_identity(row["symbol"], row["issuer_id"]) for row in scores} | {("SPY",None)}
    if len(expected) != len(scores)+1 or expected != {(sym,row["issuer_id"]) for sym,row in active.items()}:
        raise ValueError("universe membership mismatches exact score manifest")
    return {"version":version, "effective_at":last.isoformat(), "manifest_sha256":manifest_sha256,
            "last_change":delta, "members":active, "synthetic":synthetic}


def load(path, manifest_sha256, scores, *, at):
    return from_history(json.loads(Path(path).read_bytes()), manifest_sha256, scores, at=at)


def fixture(scores, *, at):
    return from_history({"schema":SCHEMA, "versions":[
        {"version":1, "effective_at":at.isoformat(), "manifest_sha256":None,
         "reason":"offline fixture", "evidence":"offline fixture",
         "added":[[r["symbol"],r["issuer_id"]] for r in scores]+[["SPY",None]], "removed":[]}]},
        None,scores,at=at,synthetic=True)


def event_metadata(universe,symbol):
    member = universe["members"][symbol]
    return {VERSION_KEY:universe["version"], ENTRY_KEY:member[ENTRY_KEY],
            EVIDENCE_DATE_KEY:member[EVIDENCE_DATE_KEY]}
