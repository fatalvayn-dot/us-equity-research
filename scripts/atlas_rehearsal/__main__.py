"""Offline only. No credentials, no production switch."""
import argparse
import json
from datetime import timedelta
from unittest.mock import patch

from . import entry17, sip
from .fiscal import single_article, PressFixture, closing, need, utc, NY


from .delivery import stage, seal, deliver
from .access import authorize


def fixture():
    day = "2026-12-24"
    seen = closing(day)-timedelta(minutes=5)
    registry = {("SIM", seen.astimezone(NY).date()): "0000000001"}
    item = dict(id=1, source="fiscal.ai", url="https://moomoo.com/news/post/1",
                symbols=["SIM"], created_at=seen-timedelta(minutes=2), updated_at=seen)
    return day, seen, registry, item


def envelope(item):
    message = dict(item, T="n", headline="SIM", summary="SIM", author="SIM", content="SIM")
    return json.dumps([message], default=lambda v: v.isoformat())


def rehearse(fit=False):
    with patch("socket.socket.connect", side_effect=AssertionError("NETWORK")):
        for channel in ("sip", "fiscal"):
            try:
                authorize(channel, "fixture", None)
            except PermissionError:
                pass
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
        packet = stage(stream, single_article(envelope(item)), registry, seen, day)
        delivered = seen+timedelta(minutes=1)
        need(deliver(packet, seal(packet), delivered, day, inbox))
        need(not deliver(packet, seal(packet), delivered, day, inbox))
        return dict(counts, fiscal=len(inbox), mode="synthetic", real_selection=False,
                    sip_enabled=False, fiscal_enabled=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fit-fixture", action="store_true")
    mode.add_argument("--iex-coverage", action="store_true")
    mode.add_argument("--gmh-plan", action="store_true")
    args = parser.parse_args()
    if args.gmh_plan:
        from .gmh_free import rehearse as gmh_plan
        result = gmh_plan()
    elif args.iex_coverage:
        from .iex import rehearse as iex_coverage
        result = iex_coverage()
    else:
        result = rehearse(args.fit_fixture)
    print(json.dumps(result, sort_keys=True))
