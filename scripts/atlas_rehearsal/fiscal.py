"""Fiscal v2 metadata only. Never dereference links."""
from datetime import date,timedelta
from hashlib import sha256
import re
import json
from equity_research.forward_closing import close_for,utc,NY
def need(ok):
    if not ok: raise ValueError('REJECT')
def closing(day):
    cut=close_for(date.fromisoformat(day))
    need(cut)
    return cut

def article_link(link):
    return isinstance(link, str) and len(link) <= 512 and bool(
        re.fullmatch(r'https://(?:www\.)?moomoo\.com/news/post/[0-9]+(?:/[a-zA-Z0-9_-]+)?', link))


def unique_object(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs))
    return obj


def project(frame):
    """Only return transport status and allowlisted metadata. No URL resolution."""
    need(type(frame) in (bytes, str) and 0 < len(frame) <= 1_000_000)
    try:
        messages = json.loads(frame, object_pairs_hook=unique_object)
        need(type(messages) is list and 1 <= len(messages) <= 100)
        results = []
        for msg in messages:
            need(type(msg) is dict and msg.get("T") == "n")
            if msg.get("source") != "fiscal.ai" or not article_link(msg.get("url")):
                results.append(("UNSOURCED", None))
                continue
            keys = ("id", "source", "url", "created_at", "updated_at", "symbols")
            need(type(msg["id"]) is int and msg["id"] > 0)
            need(type(msg["symbols"]) is list and 0 < len(msg["symbols"]) <= 25)
            need(all(isinstance(s, str) and re.fullmatch("[A-Z][A-Z0-9.-]{0,11}", s)
                     for s in msg["symbols"]))
            for key in ("created_at", "updated_at"):
                utc(msg[key])
            results.append(("CANDIDATE", {k:msg[k] for k in keys}))
        return results
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
        raise ValueError("INVALID_FRAME") from None


def single_article(frame):
    # Single-packet receiver must not silently discard other messages.
    batch = project(frame)
    need(len(batch) == 1)
    if batch[0][0] != "CANDIDATE":
        raise ValueError("UNSOURCED")
    return batch[0][1]


class PressFixture:
    """Memory only. Provider is supplied by transport, never inferred from URLs."""
    def __init__(self):
        self._history={}

    def ingest(self,provider,item,registry,seen,cut):
        need(provider=='alpaca' and set(item)=={'id','source','url','created_at','updated_at','symbols'})
        need(item['source']=='fiscal.ai' and type(item['id']) is int and item['id']>0)
        link=item['url']
        need(article_link(link))
        pub,rev,seen,cut=map(utc,(item['created_at'],item['updated_at'],seen,cut))
        need(pub<=rev<=seen<cut and cut-pub<=timedelta(days=7))
        symbols=item['symbols']
        need(type(symbols)==list and 0<len(symbols)<=25 and all(type(s)==str for s in symbols))
        need(len(symbols)==len(set(symbols)))
        ids=[]
        for s in sorted(symbols):
            need(re.fullmatch('[A-Z][A-Z0-9.-]{0,11}',s))
            cik=registry.get((s,seen.astimezone(NY).date()))
            need(type(cik)==str and re.fullmatch('[0-9]{10}',cik))
            ids.append((s,cik))
        event=sha256(f"{provider}:{item['source']}:{item['id']}".encode()).hexdigest()
        history=self._history.get(event,())
        fingerprint=sha256(link.encode()).hexdigest()
        if history:
            old=history[-1]
            need(pub==old['published'] and seen>=old['seen'] and rev>=old['revision'])
            need(tuple(ids)==old['ids'])
            if rev==old['revision']:
                need(fingerprint==old['link_hash'])
                return event
        row=dict(event=event,provider=provider,source=item['source'],ids=tuple(ids),
                 published=pub,revision=rev,seen=seen,first_seen=history[0]['seen'] if history else seen,
                 link_hash=fingerprint,version=len(history)+1,research_only=True,authorized=False)
        self._history[event]=history+(row,)
        return event

    def at(self,event,cut):
        cut=utc(cut)
        for row in reversed(self._history.get(event,())):
            if row['seen']<cut and cut-row['published']<=timedelta(days=7):
                return row.copy()
        return None
