"""Only trusted host code can install reviewed grants and lazy client factories.
No network SDK, credentials, live switches or trading methods in this module.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import re
from types import MappingProxyType

PURPOSE = MappingProxyType({
    "sip": "paper-only/delayed-sip/daily/pre2024/private-ram/coverage",
    "fiscal": "alpaca/fiscal.ai/metadata/private-delivery/research",
})
# Independent local review pins. Never populated by CLI arguments or input data.
REVIEWED = MappingProxyType({})


@dataclass(frozen=True)
class Grant:
    channel: str
    account_ref: str
    purpose: str
    evidence_sha256: str
    valid_from: str
    expires: str


def fingerprint(grant):
    return sha256(json.dumps(asdict(grant), sort_keys=True).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc)


def authorize(channel, account, grant):
    try:
        if (type(grant) is Grant and channel in PURPOSE and grant.channel == channel
                and account == grant.account_ref and re.fullmatch('[a-f0-9]{64}', account)
                and grant.purpose == PURPOSE[channel]
                and re.fullmatch('[a-f0-9]{64}', grant.evidence_sha256)
                and datetime.fromisoformat(grant.valid_from) <= now() < datetime.fromisoformat(grant.expires)
                and REVIEWED.get((channel, account)) == fingerprint(grant)):
            return
    except (ValueError, TypeError, OverflowError):
        pass
    raise PermissionError("NO_VERIFIED_GRANT")


def _open(channel, account, grant, factory):
    authorize(channel, account, grant)
    try:
        client = factory(channel, account)
    except Exception:
        raise RuntimeError("CLIENT_UNAVAILABLE") from None
    authorize(channel, account, grant)
    return client


def sip_coverage(account, grant, factory, *, sessions, symbols):
    authorize("sip", account, grant)
    from . import entry17
    from .daily import D
    from .boundary import LOCK, close_utc
    receipt = entry17.run(5, permission=fingerprint(grant))["receipt"]
    if (receipt["selection"] or receipt["status"] != "REJECTED"
            or receipt["summary"]["sealed"] != [2024, 2025]):
        raise ValueError("PREFLIGHT")
    if (type(sessions) is not tuple or len(sessions) < 7
            or sessions != tuple(d for d in D if sessions[0] <= d <= sessions[-1])
            or close_utc(sessions[-1])+timedelta(minutes=15) >= min(now(), LOCK)
            or type(symbols) is not tuple or not 2 <= len(symbols) <= 26
            or len(set(symbols)) != len(symbols) or "SPY" not in symbols
            or not all(re.fullmatch("[A-Z][A-Z0-9.-]{0,11}", s) for s in symbols)):
        raise ValueError("PLAN")
    client = _open("sip", account, grant, factory)
    expected = {(s, d) for s in symbols for d in sessions}
    seen = set()
    try:
        for symbol, day in client.daily_dates(feed="sip", sessions=sessions, symbols=symbols):
            key = (symbol, day)
            if key in seen or key not in expected:
                raise ValueError
            seen.add(key)
    except Exception:
        raise RuntimeError("COVERAGE_INVALID") from None
    authorize("sip", account, grant)
    return dict(expected=len(expected), matched=len(seen), missing=len(expected-seen),
                selection=False, mode="coverage_only")


def prepare_fiscal(account, grant, factory, *, stream, registry, day):
    authorize("fiscal", account, grant)
    from .delivery import stage
    from .fiscal import closing, NY, single_article
    start = now()
    if start.astimezone(NY).date().isoformat() != day or start >= closing(day):
        raise ValueError("SESSION")
    client = _open("fiscal", account, grant, factory)
    try:
        frame = client.news_frame()
        observed = now()
    except Exception:
        raise RuntimeError("METADATA_UNAVAILABLE") from None
    authorize("fiscal", account, grant)
    if observed < start:
        raise ValueError("CLOCK")
    return stage(stream, single_article(frame), registry, observed, day)


# Only separately audited, authenticated, private read adapters may be pinned
# here. A caller cannot supply a clock, a receipt, or its own lookup function.
PRIVATE_READERS = MappingProxyType({})


@dataclass(frozen=True)
class Deposit:
    account: str
    session: str
    digest: str
    committed: datetime
    updated: datetime
    expires: datetime
    generation: int


def confirm_fiscal(account, grant, packet, *, inbox):
    """Reopen from independent storage on every attempt, including replay."""
    authorize("fiscal", account, grant)
    from .delivery import deliver, seal
    from .fiscal import utc
    reader = PRIVATE_READERS.get(account)
    if reader is None:
        raise PermissionError("NO_PRIVATE_STORE")
    if not packet:
        raise ValueError("NO_PACKET")
    try:
        key = seal(packet)
        proof = reader(account, key)
        if (type(proof) is not Deposit or proof.account != account
                or proof.session != packet[0] or proof.digest != key
                or type(proof.generation) is not int or proof.generation != 1
                or utc(proof.committed) != utc(proof.updated)
                or not utc(proof.committed) <= now() < utc(proof.expires)):
            raise ValueError
    except Exception:
        raise ValueError("NO_DELIVERY_PROOF") from None
    authorize("fiscal", account, grant)
    if PRIVATE_READERS.get(account) is not reader:
        raise PermissionError("STORE_REVOKED")
    return deliver(packet, key, proof.committed, proof.session, inbox)
