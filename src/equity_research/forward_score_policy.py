"""Score-input version metadata, independent of universe membership."""
from datetime import date, datetime
from hashlib import sha256
import json
import re
from zoneinfo import ZoneInfo

FROZEN_V1 = "975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be"
SCHEMA = "us-forward-v1-known-mapping-differences-v1"
RELEASE_SCHEMA = "us-forward-score-release-v2"
KNOWN_FLAG = "v1_bilinen_eşleme_farkı"
VERSION = "puan_girişi_sürümü"
FIRST_COHORT = date(2027, 1, 4)
FREEZE_DEADLINE = date(2026, 12, 28)
IST = ZoneInfo("Europe/Istanbul")
SHA = re.compile(r"[0-9a-f]{64}")


def load(sidecar_path, release_path, *, manifest_sha, roster, now):
    roster = {r["issuer_id"]:r["symbol"] for r in roster}
    if manifest_sha == FROZEN_V1:
        data = sidecar_path.read_bytes()
        x = json.loads(data)
        if (x["schema"] != SCHEMA or x["flag"] != KNOWN_FLAG or x["score_input_sha256"] != FROZEN_V1
                or type(x["revision"]) is not int or x["revision"] < 1
                or x["first_v2_cohort"] != FIRST_COHORT.isoformat()
                or x["v2_freeze_deadline"] != FREEZE_DEADLINE.isoformat()
                or not SHA.fullmatch(x["replay_sha256"])
                or (x["revision"] >= 2 and not SHA.fullmatch(x.get("annual_replay_sha256") or ""))):
            raise ValueError("invalid frozen V1 research sidecar")
        selected, seen = {}, set()
        for r in x["records"]:
            issuer, symbol = r["issuer_id"], r["symbol"]
            if (not re.fullmatch("[0-9]{10}", issuer) or issuer == "0000000000" or
                    not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}", symbol) or issuer in seen or
                    type(r["v1_member"]) is not bool or r["v1_member"] != (issuer in roster) or
                    (issuer in roster and roster[issuer] != symbol) or not r["reasons"] or
                    not all(isinstance(y, str) and y for y in r["reasons"])):
                raise ValueError("invalid known mapping difference record")
            seen.add(issuer)
            if r["v1_member"]:
                selected[issuer] = r["reasons"]
        if not selected:
            raise ValueError("expected known V1 affected issuers")
        return {VERSION:"v1", "known":selected, "sha256":sha256(data).hexdigest(),
                "revision":x["revision"]}
    if not SHA.fullmatch(manifest_sha or "") or not release_path or not release_path.is_file():
        raise ValueError("score input is not frozen V1 and no reviewed V2 release was found")
    raw = release_path.read_bytes()
    release = json.loads(raw)
    frozen = datetime.fromisoformat(release["frozen_at"])
    accepted = datetime.fromisoformat(release["v1_first_close_accepted_at"])
    if (release["schema"] != RELEASE_SCHEMA or release[VERSION] != "v2" or release["score_input_sha256"] != manifest_sha
            or release["first_cohort"] != FIRST_COHORT.isoformat() or frozen.utcoffset() is None
            or accepted.utcoffset() is None or not (date(2026, 12, 8) <= accepted.astimezone(IST).date()
                                                         <= frozen.astimezone(IST).date() <= FREEZE_DEADLINE)
            or not (accepted <= frozen <= now) or not SHA.fullmatch(release["acceptance_receipt_sha256"])
            or not release["version_note"].strip()):
        raise ValueError("V2 release manifest, V1 acceptance or freeze date does not validate")
    return {VERSION:"v2", "known":{}, "sha256":sha256(raw).hexdigest(), "revision":1}


def metadata(policy, issuer, day):
    if policy is None:
        return {}
    reasons = policy["known"].get(issuer)
    return {VERSION:policy[VERSION], KNOWN_FLAG:bool(reasons),
            "v1_eşleme_farkı_nedenleri":reasons or [],
            "kohort_geçiş_kaydı":policy[VERSION] != "v2" or day < FIRST_COHORT,
            "puan_girişi_kanıt_sha256":policy["sha256"]}
