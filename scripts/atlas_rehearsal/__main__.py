"""Offline only. No credentials, no production switch."""
import argparse
import json
from datetime import timedelta
from hashlib import sha256
from unittest.mock import patch, Mock

from . import entry17, sip
from .fiscal import PressFixture, closing, need, utc, NY


# Empty until independently reviewed account-specific rights are pinned.
# A digest supplied by a caller alone never establishes rights.
APPROVED = {"sip": frozenset(), "fiscal": frozenset()}


def dispatch(channel, account_ref, proof_ref, client):
    grants = APPROVED.get(channel)
    if not grants or (account_ref, proof_ref) not in grants:
        raise PermissionError("NO_VERIFIED_GRANT")
    return client()


def stage(stream, item, registry, seen, day):
    cut = closing(day)
    need(utc(seen).astimezone(NY).date().isoformat() == day)
    event = stream.ingest("alpaca", item, registry, seen, cut)
    row = stream.at(event, cut)
    need(row and row["research_only"] and not row["authorized"])
    return (day, event, row["version"], row["link_hash"], row["ids"],
            row["published"], row["revision"], row["seen"])


def seal(packet):
    return sha256(repr(packet).encode()).hexdigest()


def deliver(packet, receipt, delivered, day, inbox):
    need(packet and receipt and delivered and packet[0] == day and seal(packet) == receipt)
    need(packet[-1] <= utc(delivered) < closing(day))
    key = packet[:2]
    previous = inbox.get(key)
    if previous:
        if previous == packet:
            return False
        need(previous[2]+1 == packet[2] and previous[4:6] == packet[4:6]
             and previous[6] < packet[6] and previous[7] <= packet[7])
    inbox[key] = packet
    return True


def fixture():
    day = "2026-12-24"
    seen = closing(day)-timedelta(minutes=5)
    registry = {("SIM", seen.astimezone(NY).date()): "0000000001"}
    item = dict(id=1, source="fiscal.ai", url="https://moomoo.com/news/post/1",
                symbols=["SIM"], created_at=seen-timedelta(minutes=2), updated_at=seen)
    return day, seen, registry, item


def rehearse(fit=False):
    with patch("socket.socket.connect", side_effect=AssertionError("NETWORK")):
        for channel in ("sip", "fiscal"):
            client = Mock()
            try:
                dispatch(channel, "fixture", "fixture", client)
            except PermissionError:
                client.assert_not_called()
            else:
                raise ValueError("FIXTURE_ESCAPED")
        gate = entry17.run(5)["receipt"]
        spec = gate["summary"]
        need(gate["status"] == "REJECTED" and not gate["selection"]
             and spec["sealed"] == [2024, 2025] and spec["horizon"] == 5
             and spec["benchmarks"] == ["up","down","momentum21","net_SPY"])
        counts = sip.exercise(fit)
        day, seen, registry, item = fixture()
        stream, inbox = PressFixture(), {}
        packet = stage(stream, item, registry, seen, day)
        delivered = seen+timedelta(minutes=1)
        need(deliver(packet, seal(packet), delivered, day, inbox))
        need(not deliver(packet, seal(packet), delivered, day, inbox))
        return dict(counts, fiscal=len(inbox), mode="synthetic", real_selection=False,
                    sip_enabled=False, fiscal_enabled=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--fit-fixture", action="store_true")
    print(json.dumps(rehearse(parser.parse_args().fit_fixture), sort_keys=True))
