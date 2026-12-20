"""Prospective only. Call after verifying the SEC document identity and response.
Local observation is neither a publication bound nor a training authorization.
"""
import re
from datetime import datetime, timezone


def record_verified(db, cik, accession, digest):
    if not (re.fullmatch('[0-9]{10}', cik)
            and re.fullmatch('[0-9]{10}-[0-9]{2}-[0-9]{6}', accession)
            and re.fullmatch('[a-f0-9]{64}', digest)):
        raise ValueError('IDENTITY')
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS sec_seen(
            cik TEXT, accession TEXT, digest TEXT, first_observed_utc TEXT,
            PRIMARY KEY(cik, accession))""")
        db.execute("""INSERT INTO sec_seen VALUES(?,?,?,?)
            ON CONFLICT(cik,accession) DO NOTHING""",
                   (cik, accession, digest, datetime.now(timezone.utc).isoformat()))
        original, stamp = db.execute(
            'SELECT digest,first_observed_utc FROM sec_seen WHERE cik=? AND accession=?',
            (cik, accession)).fetchone()
        if original != digest:
            raise ValueError('CONTENT_CHANGED')
    return dict(first_observed_utc=stamp, public_by_utc=None, first_public_utc=None)
