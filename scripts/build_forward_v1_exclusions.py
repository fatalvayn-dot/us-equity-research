"""Build the V1 known-label-gap sidecar; never writes either score file."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_score_policy import FROZEN_V1, KNOWN_FLAG, SCHEMA

REPLAY_HASH = "a27f3233f1572111105ed73919d17a03881b3300b1ada819071e86aba40f44a7"
EXHIBITS = {"CLX", "SENEA", "EIKN", "OFRM"}


def build(scored_bytes, audit_bytes):
    if sha256(scored_bytes).hexdigest() != FROZEN_V1 or sha256(audit_bytes).hexdigest() != REPLAY_HASH:
        raise ValueError("requires exact frozen V1 and official reader replay")
    roster = {row["issuer_id"]: row["symbol"] for row in json.loads(scored_bytes)["scores"]}
    audit = json.loads(gzip.decompress(audit_bytes))
    affected = []
    quarters = {q["issuer_id"] for q in audit["quarter"] if q["reason"] == "quarterly_list_only"}
    score_changes = set(audit["strict_score_or_components_changed"])
    alias_changes = set(audit["alias_score_or_components_changed"])
    for row in audit["issuers"]:
        symbol, issuer = row["symbol"], row["issuer_id"]
        tags = []
        if row["raw_cik_type"] == "padded_str":
            tags.append("sec_kimlik_sifir_dolgusu")
        if row["raw_cik_type"] == "unpadded_str":
            tags.append("sec_kimlik_dolgusuz")
        if symbol in score_changes:
            tags.append("okuyucu_puan_veya_bilesen_farki")
        if row["aliases_used"]:
            tags.append("alternatif_kavram_kullanildi")
        if symbol in alias_changes:
            tags.append("esleme_puan_veya_bilesen_farki")
        if symbol in EXHIBITS:
            tags.append("yillik_ek_veya_yapisal_dosyalama")
        if issuer in quarters:
            tags.append("yalniz_ceyrek_yeni_gozlem")
        if not tags:
            continue
        if issuer in roster and roster[issuer] != symbol:
            raise ValueError("sidecar symbol conflicts with frozen issuer membership")
        affected.append(dict(issuer_id=issuer, symbol=symbol, v1_member=issuer in roster,
                             reasons=tags))
    return dict(schema=SCHEMA, revision=1, flag=KNOWN_FLAG,
                score_input_sha256=FROZEN_V1, replay_sha256=REPLAY_HASH,
                first_v2_cohort="2027-01-04", v2_freeze_deadline="2026-12-28",
                records=sorted(affected, key=lambda r:r["symbol"]))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score-input", type=Path,required=True)
    cli.add_argument("--replay",type=Path,required=True)
    args=cli.parse_args()
    print(json.dumps(build(args.score_input.read_bytes(),args.replay.read_bytes()),ensure_ascii=False,indent=2))
