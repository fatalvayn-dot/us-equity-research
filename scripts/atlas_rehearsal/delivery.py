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



def gdelt_shadow(item, registry, seen, delivered, day, inbox):
    """Normalized metadata only. Registry separately verifies publisher and issuer."""
    import re
    need(set(item) == {"publisher", "link_hash", "issuer", "published", "gdelt_seen",
                       "revision", "attribution"} and item["attribution"] == "GDELT")
    ref = item["link_hash"]
    need(re.fullmatch("[a-f0-9]{64}", ref) and item["issuer"]
         and registry.get((item["publisher"], ref)) == item["issuer"])
    need(all(item[k] for k in ("published", "gdelt_seen", "revision")))
    pub, first, rev = (utc(item[k]) for k in ("published", "gdelt_seen", "revision"))
    local = utc(seen)
    need(pub <= first <= local and pub <= rev <= local <= utc(delivered) < closing(day)
         and local.astimezone(NY).date().isoformat() == day)
    event = ("GDELT", item["publisher"], ref)
    prior = [p for (_, key), p in inbox.items() if key == event]
    version = 1
    if prior:
        prev = max(prior, key=lambda p: p[2])
        need(prev[4:6] == ((item["issuer"],), pub) and prev[7] == first
             and rev >= prev[6] and local >= prev[8])
        if rev == prev[6]:
            return False
        version = prev[2] + 1
    packet = (day, event, version, ref, (item["issuer"],), pub, rev, first, local)
    return deliver(packet, seal(packet), delivered, day, inbox)
