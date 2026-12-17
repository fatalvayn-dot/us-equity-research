"""Atlas research model. Pure functions, USD total-return proxies, no orders."""
from datetime import date, timedelta
from math import isfinite, log, sqrt
from statistics import mean, median, pstdev

from equity_research.forward_closing import close_for, digest

HORIZONS = (5, 21, 63, 126)
COST = .20  # assumed round-trip percentage points
WEIGHTS = {"Yazılım": .60, "Yarı iletken": .55, "Sağlık": .75, "Tüketim": .70,
           "Sanayi": .65, "Enerji": .50, "İletişim": .60}
UP, DOWN, FLAT = "Yukarı", "Aşağı", "Kararsız"


def trading(after, count):
    day = date.fromisoformat(after)
    result = []
    while len(result) < count:
        day += timedelta(days=1)
        if close_for(day):
            result.append(day.isoformat())
    return result


def verify(state):
    ids = set()
    last = "0" * 64
    for row in state:
        body = {k: v for k, v in row.items() if k != "hash"}
        if row["id"] in ids or row["previous"] != last or digest(body) != row["hash"]:
            raise ValueError("Atlas kayıt zinciri doğrulanamadı.")
        ids.add(row["id"])
        last = row["hash"]


def seal(state, event):
    old = next((r for r in state if r["id"] == event["id"]), None)
    if old:
        if {k: v for k, v in old.items() if k not in ("hash", "previous")} != event:
            raise ValueError("Aynı kimlik farklı gözlem.")
        return
    body = dict(event, previous=state[-1]["hash"] if state else "0" * 64)
    state.append(dict(body, hash=digest(body)))


def research(score, coverage, trend, fresh, confirmed, risk, sector, participation=None):
    warning = {"uygun": "Katılıma uygun", "uygunsuz": "Katılıma uygun değil"}.get(
        participation, "Katılım teyitsiz")
    rank = score
    if score is not None and trend is not None and fresh:
        weight = WEIGHTS.get(sector, .65)
        rank = weight * score + (1 - weight) * trend
    ready = fresh and trend is not None and score is not None and coverage >= 70 and not risk
    action = "BEKLE"
    if ready and confirmed and rank >= 75 and trend >= 65:
        action = "AL"
    elif ready and rank >= 60:
        action = "İZLE"
    return dict(rank=round(rank, 1) if rank is not None else None, action=action, warning=warning)


def check(xs):
    if any(type(x) not in (int, float) or not isfinite(x) or x <= 0 for x in xs):
        raise ValueError("Kapanış serisi geçersiz.")


def indicators(xs, spy):
    check(xs)
    check(spy)
    if len(xs) < 253 or len(xs) != len(spy):
        return None
    rel = xs[-1] / xs[-64] - spy[-1] / spy[-64]
    momentum = xs[-22] / xs[-253] - 1
    sma = [xs[-1] > mean(xs[-n:]) for n in (20, 50, 200)]
    delta = [b - a for a, b in zip(xs[-15:-1], xs[-14:])]
    move = sum(map(abs, delta))
    rsi = 100 * sum(max(d, 0) for d in delta) / move if move else 50
    fast = slow = xs[0]
    sig = 0
    for v in xs[1:]:
        fast += (v-fast)*2/13
        slow += (v-slow)*2/27
        sig += (fast-slow-sig)*.2
    rets = [log(b/a) for a, b in zip(xs[-64:-1], xs[-63:])]
    vol = pstdev(rets) * sqrt(252)
    high = xs[-1]/max(xs[-252:])
    # Avoid multiple votes for the same moving-average signal.
    strength = mean([float(momentum > 0), float(rel > 0), mean(sma), float(high >= .9)])
    return dict(trend=round(100*strength, 1), relative=round(100*rel, 2),
                momentum=round(100*momentum, 2), rsi=round(rsi, 1), macd=fast-slow > sig,
                sma=sma, vol=round(100*vol, 1), high=round(100*(high-1), 1))


def direction(value):
    if value is None or abs(value) <= COST:
        return FLAT
    return UP if value > 0 else DOWN


def estimate(xs, h):
    """Fit k-nearest analogues using only labels already available at the cutoff."""
    check(xs)
    if type(h) is not int or h not in HORIZONS:
        raise ValueError("Geçersiz tahmin vadesi.")
    if len(xs) < 190+h:
        return None

    def features(i):
        return [log(xs[i]/xs[i-n])/sqrt(n) for n in (5, 21, 63, 126)]

    current = features(len(xs)-1)
    samples = []
    for i in range(126, len(xs)-h-1, 5):
        distance = sum((a-b)**2 for a, b in zip(current, features(i)))
        realized = 100*(xs[i+1+h]/xs[i+1]-1)
        samples.append((distance, i, realized))
    selected = sorted(samples)[:25]
    outcomes = sorted(r for _, _, r in selected)
    center = round(median(outcomes), 2)
    target = center if direction(center) != FLAT else None
    touch = []
    for _, i, _ in selected:
        if target is None:
            break
        for j in range(1, h+1):
            delta = 100*(xs[i+1+j]/xs[i+1]-1)
            if reached(delta, target):
                touch.append(j)
                break
    q = len(outcomes)//5
    return dict(h=h, n=len(outcomes), target=target, center=center, direction=direction(center),
                low=round(outcomes[q], 2), high=round(outcomes[-q-1], 2),
                eta=round(median(touch)) if touch else None, touches=len(touch))


def reached(delta, target):
    return (delta >= target - 1e-9 if target > 0 else delta <= target + 1e-9)


def evaluate(p, bars, spy):
    dates = [p["start"]] + trading(p["start"], p["h"])
    if not all(d in bars and d in spy for d in dates):
        return None
    check([series[d] for d in dates for series in (bars, spy)])
    path = [100*(bars[d]/bars[dates[0]]-1) for d in dates[1:]]
    ret = path[-1]
    bench = 100*(spy[dates[-1]]/spy[dates[0]]-1)
    touch = next((j for j, v in enumerate(path, 1)
                  if p["target"] is not None and reached(v, p["target"])), None)
    ok = None if p["direction"] == FLAT else direction(round(ret, 3)) == p["direction"]
    return dict(end=dates[-1], correct=ok, touch=touch, actual=round(ret, 3),
                net=round(ret-COST, 3), excess=round(ret-COST-bench, 3),
                benchmark=round(bench, 3), drawdown_from_entry=round(min(0, *path), 3))


def challenger(results, horizon):
    """A shrinkage estimate for a shadow challenger. Do not rewrite the incumbent."""
    errors = [r["actual"]-r["center"] for r in results if r["h"] == horizon]
    cohorts = {r["start"] for r in results if r["h"] == horizon}
    if len(errors) < 50 or len(cohorts) < 10:
        return None
    return round(max(-3, min(3, median(errors)*.5)), 3)


def portfolios(rows):
    pools = {"Temel": [], "Trend": [], "Karma": []}
    for r in rows:
        if (r["risk"] or not r["fresh"] or r["coverage"] < 60 or r["score"] is None
                or not r["technical"] or not r["forecasts"]):
            continue
        s = r["symbol"]
        trend = r["technical"]["trend"]
        for name, value in zip(pools, (r["score"], trend, r["rank"])):
            if value >= 60:
                pools[name].append((-value, s))
    return {k: [s for _, s in sorted(v)[:5]] for k, v in pools.items()}
