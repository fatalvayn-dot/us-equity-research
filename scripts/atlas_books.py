"""Forward paper baskets. One entry receipt per book, no order interface."""
from scripts.atlas_model import check, seal


def record_entries(state, bars, session):
    ids = {e["id"] for e in state}
    for day in list(state):
        if day["kind"] != "day" or day["start"] > session:
            continue
        for name, symbols in day["books"].items():
            key = f"entry/{day['id']}/{name}"
            if key in ids:
                continue
            if len(symbols) > 5 or len(set(symbols)) != len(symbols):
                raise ValueError("Sepet payları geçersiz.")
            values = [bars.get(s, {}).get(day["start"]) for s in [*symbols, "SPY"]]
            if None in values:
                continue
            check(values)
            seal(state, dict(kind="entry", id=key, origin=day["id"], name=name,
                             start=day["start"], observed=session, symbols=symbols))


def book_report(state, session=None):
    realized = {(e["origin"], e["symbol"]): e for e in state
                if e["kind"] == "result" and e["h"] == 21}
    entered = {(e["origin"],e["name"]) for e in state if e["kind"] == "entry"}
    output = []
    for day in state:
        if day["kind"] != "day" or not day.get("books"):
            continue
        for name, symbols in day["books"].items():
            active = (day["id"],name) in entered
            completed = [realized[day["id"],s] for s in symbols if (day["id"],s) in realized]
            due = session is not None and day["exit"] <= session
            net, excess = None, None
            phase = "Planlandı"
            if active:
                phase = "Açık" if symbols else "Nakitte"
                if len(completed) == len(symbols) and (symbols or due or any(k[0] == day["id"] for k in realized)):
                    net = round(sum(r["net"] for r in completed)/5, 3)
                    excess = round(sum(r["excess"] for r in completed)/5, 3)
                    phase = "Kapandı"
                elif due:
                    phase = "Çıkış verisi eksik"
            elif session and day["start"] <= session:
                phase = "Giriş verisi eksik"
            output.append(dict(name=name, symbols=symbols, start=day["start"], end=day["exit"],
                               cashPct=100-20*len(symbols), phase=phase, net=net, excess=excess))
    return output
