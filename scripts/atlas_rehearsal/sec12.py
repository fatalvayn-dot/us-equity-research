"""Metadata only. Evidence registry supplied by independent verification."""
from datetime import datetime,timezone
from dataclasses import dataclass
@dataclass(frozen=True)
class Version:
    key: tuple # issuer, fiscal period, concept, unit, context
    accession: str
    parent: str
    accepted: datetime

def utc(t):
    if not isinstance(t,datetime) or t.utcoffset() is None:
        raise ValueError("TIME")
    return t.astimezone(timezone.utc)

def select(key,decision,versions,registry):
    cut=utc(decision)
    if cut.year>=2024 or len(key)!=5 or not all(key):
        raise ValueError("BOUNDARY")
    visible={}
    for v in versions:
        if v.key!=key or utc(v.accepted)>=cut:
            continue
        proof=registry.get(v.accession)
        if not proof:
            continue
        bound,first,verified,reference=proof
        if bound!=v or not reference or first is None or verified is None:
            continue
        t=utc(first)
        if max(t,utc(verified))>=cut:
            continue
        if not utc(v.accepted)<=t<=utc(verified):
            raise ValueError("ORDER")
        if not v.accession or v.accession in visible:
            raise ValueError("DUPLICATE")
        visible[v.accession]=(t,v)
    if not visible:
        return None
    ordered=sorted(visible.values(),key=lambda x:x[0])
    last=None
    for t,v in ordered:
        if v.parent!=('' if last is None else last[1].accession) or (last and t<=last[0]):
            raise ValueError("CHAIN")
        last=t,v
    return last[1].accession
