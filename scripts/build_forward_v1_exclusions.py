"""Build the V1 known-label-gap sidecar; never writes either score file."""
import argparse
import gzip
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_score_policy import FROZEN_V1, KNOWN_FLAG, SCHEMA

REPLAY_HASH = "a27f3233f1572111105ed73919d17a03881b3300b1ada819071e86aba40f44a7"
ANNUAL_REVIEW_HASH = "fc70ea09d111ab052770481d9da440c99bc0f6fbe02d1d022257fe1ab8ecf29b"
EXHIBITS = {"CLX", "SENEA", "EIKN", "OFRM"}


def build(scored_bytes, audit_bytes, annual_bytes=None):
    if sha256(scored_bytes).hexdigest() != FROZEN_V1 or sha256(audit_bytes).hexdigest() != REPLAY_HASH:
        raise ValueError("requires exact frozen V1 and official reader replay")
    roster = {row["issuer_id"]: row["symbol"] for row in json.loads(scored_bytes)["scores"]}
    audit = json.loads(gzip.decompress(audit_bytes))
    annual_changes = set()
    if annual_bytes is not None:
        if sha256(annual_bytes).hexdigest() != ANNUAL_REVIEW_HASH:
            raise ValueError("requires exact seventh-round annual eligibility evidence")
        review = json.loads(gzip.decompress(annual_bytes))
        if review["schema"] != "us-annual-label-audit-v1" or review["total"] != review["source_validated"] or review["total"] != 84:
            raise ValueError("review scope does not have 84 verified issuer sources")
        def p(score):
            return Decimal(str(score)) if score is not None else None
        annual_changes = {r["issuer_id"] for r in review["rows"]
            if r["after"]["state"] == "staged_research_only"
            and (p(r["before"]["score"]),r["before"]["components"]) !=
                (p(r["after"]["score"]),r["after"]["components"])}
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
        if issuer in annual_changes:
            tags.append("yillik_etiket_dogrulamasi_farki")
        if not tags:
            continue
        if issuer in roster and roster[issuer] != symbol:
            raise ValueError("sidecar symbol conflicts with frozen issuer membership")
        affected.append(dict(issuer_id=issuer, symbol=symbol, v1_member=issuer in roster,
                             reasons=tags))
    return dict(schema=SCHEMA, revision=2 if annual_bytes else 1, flag=KNOWN_FLAG,
                score_input_sha256=FROZEN_V1, replay_sha256=REPLAY_HASH,
                annual_replay_sha256=ANNUAL_REVIEW_HASH if annual_bytes else None,
                first_v2_cohort="2027-01-04", v2_freeze_deadline="2026-12-28",
                records=sorted(affected, key=lambda r:r["symbol"]))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score-input", type=Path,required=True)
    cli.add_argument("--replay",type=Path,required=True)
    cli.add_argument("--annual-review", type=Path)
    args=cli.parse_args()
    print(json.dumps(build(args.score_input.read_bytes(),args.replay.read_bytes(), args.annual_review.read_bytes() if args.annual_review else None),ensure_ascii=False,indent=2))
