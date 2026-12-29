from hashlib import sha256
import json
from .fiscal import closing, need, utc, NY

def stage(stream, item, registry, seen, day):
    cut = closing(day)
    need(utc(seen).astimezone(NY).date().isoformat() == day)
    event = stream.ingest("alpaca", item, registry, seen, cut)
    row = stream.at(event, cut)
    need(row and row["research_only"] and not row["authorized"])
    return (day, event, row["version"], row["link_hash"], row["ids"],
            row["published"], row["revision"], row["first_seen"], row["seen"])


def seal(packet):
    canonical = json.dumps(packet, separators=(",", ":"), default=lambda dt: utc(dt).isoformat())
    return sha256(canonical.encode()).hexdigest()


def deliver(packet, receipt, delivered, day, inbox):
    need(packet and receipt and delivered and packet[0] == day and seal(packet) == receipt)
    need(packet[-1] <= utc(delivered) < closing(day))
    key = packet[:2]
    previous = inbox.get(key)
    if previous:
        if previous == packet:
            return False
        need(previous[2]+1 == packet[2] and previous[4:6] == packet[4:6]
             and previous[6] < packet[6] and previous[7] == packet[7] and previous[8] <= packet[8])
    inbox[key] = packet
    return True
