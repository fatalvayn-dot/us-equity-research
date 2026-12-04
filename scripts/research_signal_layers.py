"""Makro, haber, momentum ve kurumsal hareket için isteğe bağlı araştırma bileşimi."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

LAYERS = ("macro", "news", "momentum", "large_money")
MODEL_VERSION = "research-signals-v1"


def _stamp(value):
    stamp = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
        raise ValueError("Saat dilimli kanıt zamanı gerekli.")
    return stamp


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        raise ValueError("Sayısal değer gerekli.")
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("Geçersiz sayı.") from error
    if not amount.is_finite():
        raise ValueError("Sonlu sayı gerekli.")
    return amount


def _known(value):
    if not isinstance(value, dict) or set(value).difference(LAYERS):
        raise ValueError("Geçersiz sinyal katmanı kümesi.")


def _classify(observation, now):
    if observation is None:
        return "missing", None, None
    if not isinstance(observation, dict):
        return "invalid", None, None
    if observation.get("status") == "unavailable":
        return "unavailable", None, None
    try:
        if observation["status"] != "observed":
            return "invalid", None, None
        score = _number(observation["score"])
        observed = _stamp(observation["observed_at"])
        available = _stamp(observation["available_at"])
        until = _stamp(observation["valid_until"])
        source = observation["source_url"]
        parsed = urlsplit(source) if isinstance(source, str) else None
        if (not -1 <= score <= 1 or not parsed or parsed.scheme != "https"
                or not parsed.hostname or parsed.username is not None
                or not observed <= available <= until):
            return "invalid", None, None
    except (KeyError, TypeError, ValueError):
        return "invalid", None, None
    if available > now:
        return "not_yet_available", None, None
    if now > until:
        return "stale", None, None
    return "used", score, {"source_url": source, "observed_at": observed.isoformat(),
                           "available_at": available.isoformat(), "valid_until": until.isoformat()}


def combine(config, observations, *, as_of):
    """Combine dated research evidence; never modifies rankings or approves a trade.

    Input scores are already normalized to [-1, 1] by their source adapter.
    Zero is neutral, not missing. A disabled layer is not inspected.
    """
    _known(config)
    _known(observations)
    now = _stamp(as_of)
    enabled_weight = Decimal(0)
    used = {}
    status = {}
    for name in LAYERS:
        rule = config.get(name, {"enabled": False})
        if not isinstance(rule, dict) or type(rule.get("enabled")) is not bool:
            raise ValueError("Katman anahtarı true veya false olmalı.")
        if not rule["enabled"]:
            status[name] = {"status": "disabled"}
            continue
        weight = _number(rule.get("weight"))
        if not 0 < weight <= 100:
            raise ValueError("Etkin katman ağırlığı 0'dan büyük, 100'e kadar olmalı.")
        enabled_weight += weight
        state, score, evidence = _classify(observations.get(name), now)
        status[name] = {"status": state}
        if state == "used":
            status[name].update(score=float(score), **evidence)
            used[name] = weight, score
    total = sum((w for w, _ in used.values()), Decimal(0))
    score = (sum(w * s for w, s in used.values()) / total) if total else None
    return {
        "model_version": MODEL_VERSION,
        "as_of": now.isoformat(),
        "layers": status,
        "score": float(score) if score is not None else None,
        "used_weights": {k: float(w / total) for k, (w, _) in used.items()},
        "enabled_weight_coverage": float(total / enabled_weight) if enabled_weight else None,
        "research_only": True,
        "investment_approved": False,
        "investment_order": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="config, observations ve as_of içeren JSON")
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    print(json.dumps(combine(payload["config"], payload["observations"], as_of=payload["as_of"]),
                     indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
