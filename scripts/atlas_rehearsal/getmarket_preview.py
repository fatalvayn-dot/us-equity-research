"""Offline normalized keyless metadata only. No SDK or account.
https://getmarkethistory.com/docs/can-i/
https://getmarkethistory.com/docs/terms
https://getmarkethistory.com/docs/guides/historical-stock-market-data/
https://getmarkethistory.com/docs/changelog
"""
from datetime import timedelta
from .vendors import require, instant, LOCK

FEED = "getmarkethistory-keyless"


def preview(meta, now, previous, cutoff):
    clock = instant(now)
    require(meta["source"] == FEED and meta["interval"] == "1d"
            and meta["cost"] == 0 and meta["purpose"] == "private-research")
    require(previous is None or clock - instant(previous) >= timedelta(seconds=30))
    # Conservative lower edge: exclude ambiguous anniversary and partial days.
    start, end = instant(meta["start"]), instant(meta["end"])
    require(clock - timedelta(days=730) < start <= end < clock)
    require(end <= instant(meta["published"]) <= instant(meta["observed"])
            <= clock and instant(meta["observed"]) < instant(cutoff) <= LOCK)
    require(all(meta[k] is True for k in (
        "upstream_verified", "terms_verified", "identity_verified", "complete_sessions",
        "events_verified", "splits_verified", "revision_history", "as_published")))
    require(meta["gap_fill"] is False and meta["corrected_after_cut"] is False)
    return {"feed": FEED, "metadata_only": True, "training": False}
