"""Experimental annual equity yields. No persisted market operands or action changes."""
from datetime import date, datetime, timezone
from decimal import Decimal
import os
import re
from time import monotonic

from equity_research.companyfacts import companyfacts_url
from equity_research.valuation import disclosed_shares
from equity_research.providers import ProviderFailure
from scripts.forward_alpaca import collect_bars, fetch
from scripts.rotating_preliminary_v3 import SecBudget, financial_inputs, valuation_operand

FCF = "Serbest nakit akışı"
EARN = "Net kâr"
OCF = "Faaliyet nakdi"
SALES = "Satışlar"
CAPEX = "Yatırım harcaması"
FIELDS = {FCF: ("operating_cash_flow", "capital_expenditure"), EARN: ("net_income",),
          OCF: ("operating_cash_flow",), SALES: ("revenue",), CAPEX: ("capital_expenditure",)}
PROFILES = {"Yazılım": (FCF, EARN), "Yarı iletken": (EARN, SALES, CAPEX),
            "Sağlık": (EARN, OCF), "Tüketim": (EARN, FCF, SALES),
            "Sanayi": (FCF, OCF, CAPEX), "Enerji": (OCF, CAPEX, FCF),
            "İletişim": (FCF, EARN, CAPEX)}


LABELS = {"operating_cash_flow":OCF,"capital_expenditure":CAPEX,
          "net_income":EARN,"revenue":SALES}


def requirements(sector):
    return list(dict.fromkeys(LABELS[key] for m in PROFILES.get(sector,()) for key in FIELDS[m]))


def waiting(sector, why):
    return dict(waiting=True, requirements=requirements(sector),
                basisStatus=why if sector in PROFILES else "Yöntem yok", metrics=[])


def coverage(rows):
    receipt = []
    for sector in dict.fromkeys([*PROFILES, *(r["sector"] for r in rows)]):
        views = [r["sectorView"] for r in rows if r["sector"]==sector]
        ready = sum(v["waiting"] is False for v in views)
        receipt.append(dict(sector=sector,requirements=requirements(sector),total=len(views),
                            ready=ready,waiting=len(views)-ready,
                            partial=sum(v["basisStatus"]=="Kısmi" for v in views)))
    return receipt


def metric(name, facts, equity, cik, session):
    blank = dict(label=name, ratioPct=None, accession=None, annualEnd=None)
    values = [facts.get(k) for k in FIELDS[name]]
    if not equity.is_finite() or equity <= 0:
        return dict(blank, reason="Pay temeli eksik")
    if not all(values):
        return dict(blank, reason="Eksik · "+", ".join(LABELS[k] for k in FIELDS[name] if not facts.get(k)))
    for f in values:
        if (f["currency"] != "USD" or f["issuer_id"] != cik or not f["value"].is_finite()
                or not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", f["filing_accession"])
                or not 350 <= (f["period_end"]-f["period_start"]).days <= 380
                or not f["period_end"] <= f["filed_on"] < session
                or (session-f["period_end"]).days > 460):
            return dict(blank,reason="Kimlik, zaman, dönem veya para birimi geçersiz")
    if len({(f["period_start"], f["period_end"], f["filing_accession"]) for f in values}) != 1:
        return dict(blank,reason="Dönem veya belge farklı")
    if name in (FCF, CAPEX) and values[-1]["value"] < 0:
        return dict(blank,reason="Harcama işareti geçersiz")
    amount = values[0]["value"]
    if name == FCF:
        amount -= values[1]["value"]
    ratio = amount * 100 / equity
    if not ratio.is_finite() or abs(ratio) > 100000:
        return dict(blank,reason="Oran doğrulanamadı")
    return dict(label=name, reason=None, filed=values[0]["filed_on"].isoformat(),
                ratioPct=round(float(ratio), 3),
                accession=values[0]["filing_accession"], annualEnd=values[0]["period_end"].isoformat())


def sector_view(sector, facts, equity, cik, session):
    metrics = [metric(k, facts, equity, cik, session) for k in PROFILES.get(sector, ())]
    valid = sum(m["ratioPct"] is not None for m in metrics)
    status = "Yöntem yok" if not metrics else ("Tam" if valid == len(metrics) else
              "Kısmi" if valid else "Dönem veya veri eksik")
    if status=="Tam" and len({(m["annualEnd"],m["accession"],m["filed"]) for m in metrics})!=1:
        status = "Yıllık belgeler farklı"
    return dict(metrics=metrics, basisStatus=status, waiting=status!="Tam",
                requirements=requirements(sector))


def market_basis(symbols, session, mode):
    def request(query, headers, timeout):
        return fetch(dict(query, adjustment=mode), headers, timeout)
    prices, _, _, _ = collect_bars(symbols, session, days=250, request=request, total_budget=45)
    return {s: {d: (Decimal(str(p)),) for d, p in series.items()} for s, series in prices.items()}


def enrich(rows, session, read_market=market_basis, sec=None, *, operand=None):
    """Bounded, separate denominator proof. Missing basis never borrows a total-return close."""
    day = date.fromisoformat(session)
    sec = sec or SecBudget(os.getenv("SEC_USER_AGENT"), monotonic()+180)
    symbols = [r["symbol"] for r in rows]+["SPY"]
    for row in rows:
        row["sectorView"] = waiting(row["sector"], "Piyasa verisi eksik")
    try:
        raw = read_market(symbols, session, "raw")
        split = read_market(symbols, session, "split")
    except (OSError, ValueError, ProviderFailure):
        return
    reference = raw.get("SPY", {})
    if session not in reference or set(reference) != set(split.get("SPY", {})):
        return
    for r in rows:
        cik, symbol = r["cik"], r["symbol"]
        if r["sector"] not in PROFILES or session not in raw.get(symbol, {}):
            continue
        try:
            r["sectorView"] = waiting(r["sector"], "SEC girdisi eksik")
            response, error = sec.get(companyfacts_url(cik))
            if error or not response:
                continue
            r["sectorView"] = waiting(r["sector"], "Pay veya bölünme teyidi eksik")
            proof, error = (operand or valuation_operand)(sec, response, cik, symbol, day,
                                            raw[symbol], split.get(symbol, {}), reference)
            if not proof or error:
                continue
            now = datetime.now(timezone.utc)
            shares = disclosed_shares(response,cik=cik,as_of=now)
            if (not shares or shares["filed"]>=day
                    or shares["value"]!=proof["disclosed_shares"]["value"]):
                continue
            r["sectorView"] = waiting(r["sector"], "Yıllık veri doğrulanamadı")
            company, _, _ = financial_inputs(response, cik, symbol, now)
            if not company:
                continue
            facts = {x["query"]["field"]: x["fact"] for x in company["fields"]}
            if os.getenv("ATLAS_SEC_SHADOW") == "1":
                from scripts.atlas_sec_shadow import observe
                observe(response, r, day, facts)
            equity = proof["price"]["value"] * Decimal(proof["disclosed_shares"]["value"])
            r["sectorView"] = dict(sector_view(r["sector"], facts, equity, cik, day),
                                   shareRef=shares["accession"],shareFiled=shares["filed"].isoformat())
        except (ArithmeticError, AttributeError, KeyError, OSError, TypeError, ValueError, ProviderFailure):
            continue
