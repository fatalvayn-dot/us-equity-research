"""Private IEX producer boundary. No secret lookup, order path or scanner switch."""
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
import os

from scripts.atlas_iex25 import SOURCE, require
from scripts.atlas_acceptance import publication_guard, schedule
from scripts.score_ledger import loads
from equity_research.forward_closing import digest, utc

# Only separately reviewed identity, producer and archive pins may be provisioned.
# No production mapping or issuer is approved.
PINS = frozenset()


class Checkpoint:
    """Local persistence primitive only. A fresh connection is not an independent witness."""
    def __init__(self, root):
        root = Path(root)
        require(root.is_absolute() and root.resolve() == root and root.is_dir()
                and root.stat().st_uid == os.getuid() and not root.stat().st_mode & 0o077, "PRIVATE_ROOT")
        self.file = root/"iex25-receipts-v1.sqlite"

    def _check(self):
        p = self.file
        require(not p.is_symlink() and p.is_file() and p.stat().st_nlink == 1
                and p.stat().st_uid == os.getuid() and not p.stat().st_mode & 0o077, "PRIVATE_FILE")

    def append(self, day, data, previous):
        schedule(day)
        publication_guard(data)
        blob = json.dumps(data, sort_keys=True, allow_nan=False).encode()
        fingerprint = sha256(blob).hexdigest()
        if not self.file.exists():
            require(previous is None, "MISSING_ARCHIVE")
            os.close(os.open(self.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        self._check()
        db = sqlite3.connect(self.file.as_uri()+"?mode=rw", uri=True)
        try:
            with db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS receipts(day TEXT PRIMARY KEY, body BLOB, hash TEXT, prior TEXT)")
                row = db.execute("SELECT day,body,hash,prior FROM receipts ORDER BY day DESC LIMIT 1").fetchone()
                if row and row[0] == day:
                    require(row == (day, blob, fingerprint, previous), "CONFLICT")
                else:
                    require((not row and previous is None) or
                            (row and row[2] == previous == sha256(row[1]).hexdigest()
                             and schedule(row[0])[1] == day), "PRIOR")
                    db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (day, blob, fingerprint, previous))
        finally:
            db.close()
        require(self.read(day, fingerprint) == loads(blob), "READBACK")
        return fingerprint

    def read(self, day, expected):
        self._check()
        db = sqlite3.connect(self.file.as_uri()+"?mode=ro", uri=True)
        try:
            rows = db.execute("SELECT day,body,hash,prior FROM receipts WHERE day<=? ORDER BY day", (day,)).fetchall()
            last = prior = None
            for key, body, actual, parent in rows:
                require(parent == prior and actual == sha256(body).hexdigest()
                        and (last is None or schedule(last)[1] == key), "ARCHIVE_CHAIN")
                prior, last = actual, key
            require(last == day and prior == expected, "CHECKPOINT")
            return loads(rows[-1][1])
        finally:
            db.close()


def produce(day, authority, archive, factory, *, enabled=False):
    """The host must independently identify the same credential behind the IEX client."""
    require(enabled is True and PINS, "UNBOUND")
    binding = authority.verify(day)
    require(binding["case"] == "421733" and binding["feed"] == SOURCE
            and binding["accountType"] == "paper-only" and binding["purpose"] == "private-research"
            and binding["session"] == day and binding["revoked"] is False
            and binding["accountRef"] == binding["runnerRef"]
            and (binding["accountRef"], binding["producer"], binding["archive"]) in PINS,
            "ACCOUNT_BINDING")
    close, entry, _ = schedule(day)
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    require(close + timedelta(minutes=16) <= now < min(utc(binding["expires"]), schedule(entry)[0]),
            "SESSION")
    # No local fallback or self-certification. A trusted observer must supply the
    # independently reopened prior state and authorize a unique transaction.
    ticket = archive.verify_private_checkpoint(binding)
    require(ticket.namespace == "atlas-25-iex" and ticket.identity == binding["archive"]
            and ticket.day == day and ticket.verified and ticket.durable and ticket.private, "STORE")
    if ticket.already_committed:
        return archive.reopen_verified(ticket)
    producer = factory(binding["producer"], binding["runnerRef"], SOURCE)
    report, state = producer.build(day, ticket.previous)
    from scripts.atlas_acceptance import accept
    from scripts.atlas_iex25 import PILOT
    require(report["version"] == "atlas-25-iex-observed-v1"
            and accept(report, state, PILOT, day) == 100
            and state[:len(ticket.previous)] == ticket.previous
            and all(r["card"]["sourced"] and not r["tape"] and not r["shadow"] for r in report["rows"])
            and report["inputs"]["forward"] == digest(producer.proof)
            and producer.proof["source"] == SOURCE and producer.proof["session"] == day
            and producer.proof["mode"] == "observed" and producer.proof["event"] == "schedule"
            and producer.proof["prior"] == ticket.digest, "PRODUCER")
    require(authority.verify_result(binding, producer.proof, digest([report, state])) is True, "WITNESS")
    archive.commit_once(ticket, report, state, producer.proof)
    return archive.reopen_verified(ticket)
