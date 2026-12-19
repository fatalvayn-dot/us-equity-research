"""Document-grounded research cards. No free text from a provider or LLM."""
from datetime import date
from hashlib import sha256
import re

from scripts.daily_research_r import SecReader, Text

from scripts.daily_research_r import FORMS, ITEMS, validate_filing

QUESTIONS = {
    "Yazılım": "Yinelenen gelir, altyapı ve satış giderlerinden sonra nakde dönüşüyor mu?",
    "Yarı iletken": "Stok ve kapasite taahhütleri sipariş döngüsüyle uyumlu mu?",
    "Sağlık": "Ürün yoğunlaşması ve ruhsat süreleri gelecek dönem satışlarını nasıl etkileyebilir?",
    "Tüketim": "Büyüme fiyat artışından mı, birim satıştan mı geliyor?",
    "Sanayi": "Siparişler teslimata, teslimatlar faaliyet nakit akışına dönüşüyor mu?",
    "Enerji": "Emtia fiyatı gerilerse yatırım harcaması nasıl finanse edilecek?",
    "İletişim": "Kullanıcı başına gelir, içerik veya altyapı giderlerine yetişiyor mu?",
}


MODELS = {
    "software subscriptions":"yazılım aboneliği", "subscription fees":"abonelik ücreti",
    "advertising services":"reklam hizmeti", "semiconductor products":"yarı iletken satışı",
    "pharmaceutical products":"ilaç satışı", "retail sales":"perakende satış",
    "transportation services":"taşıma hizmeti", "oil and gas sales":"petrol ve gaz satışı",
}


def business_signal(body):
    """A pattern in Item 1 is a lead, never a verified revenue breakdown."""
    parser = Text()
    parser.feed(body.decode("utf-8",errors="replace"))
    parser.close()
    text = re.sub(r"\s+"," ","".join(parser.parts)).casefold()
    start = list(re.finditer(r"\bitem\s*1[. :–-]+business\b",text))
    if not start:
        return None
    section = text[start[-1].end():]
    stop = re.search(r"\bitem\s*1a[. :–-]+risk factors\b",section)
    if not stop:
        return None
    found = [label for term,label in MODELS.items() if re.search(
        r"\b(?:we (?:generate|derive) (?:our )?revenues? from|our revenues? (?:come|comes) from) "
        +re.escape(term)+r"\b",section[:stop.start()])]
    if len(found)==1:
        return dict(label=found[0],evidence=sha256(body).hexdigest())


class CardReader(SecReader):
    """Reuse the document already read by SecReader. No additional provider calls."""
    def get(self,url,accept):
        response = super().get(url,accept)
        if accept=="text/html":
            self.document = (url,response.body)
        return response

    def review(self,cik):
        self.document = None
        self.business = None
        filings,receipt,status = super().review(cik)
        if self.document:
            url, body = self.document
            self.document = None
            if any(f["url"]==url and f["form"]=="10-K" for f in filings):
                signal = business_signal(body)
                if signal:
                    self.business = dict(signal,url=url)
        return filings,receipt,status


def research_fields(row, cutoff):
    gaps = list(row["missing"])
    proof = row.get("businessProof") or {}
    filing = next((f for f in row["filings"] if f["form"]=="10-K"
                   and f["url"]==proof.get("url") and (cutoff-date.fromisoformat(f["filed"])).days<=460),None)
    model = "Gelir kaynağı doğrulanamadı."
    if (filing and proof.get("label") in MODELS.values()
            and re.fullmatch("[0-9a-f]{64}",proof.get("evidence",""))):
        model = "10-K Bölüm 1 · "+proof["label"]+" olasılığı. Metin eşleşmesi teyit bekliyor."
    else:
        gaps.append("İş modeli")
    if type(row["source"]) is not int or row["source"]<=0:
        gaps.append("Finansal kaynak")
    if not row["fresh"] or row["score"] is None:
        gaps.append("Güncel ön puan")
    if not row["filings"]:
        gaps.append("SEC belgesi")
    if not row["technical"]:
        gaps.append("Teknik seri")
    risk = "İncelenen kayıtlarla sınırlı taramada risk işareti yok."
    if row["risk"]:
        risk = "SEC risk işareti var. Belgeyi incele."
    if row.get("review","unknown")=="unknown":
        gaps.append("SEC risk incelemesi")
        if not row["risk"]:
            risk = "Risk durumu belirsiz."
    signals = row.get("context",{}).get("signals",[])
    for kind,label in [("news","Haber"),("macro","Makro")]:
        if not any(event["kind"]==kind for event in signals):
            gaps.append(label)
    view = row.get("sectorView",{})
    if view.get("basisStatus")!="Tam":
        gaps.append("Sektör oranları")
    return dict(business=model,riskNote=risk,blindSpots=list(dict.fromkeys(gaps)),
                fundamentals="Ön puan ve sektör oranları" if row["score"] is not None
                and view.get("basisStatus")=="Tam" else "Kısmi inceleme",
                eventRefs=[s["evidence"] for s in signals],aiResearch=False)


def company_card(row, session):
    cutoff = date.fromisoformat(session)
    filings = row["filings"]
    for filing in filings:
        validate_filing(filing, row["cik"])
        if date.fromisoformat(filing["filed"]) >= cutoff:
            raise ValueError("Kesim öncesi olduğu doğrulanmayan bildirim kullanılamaz.")
    note, evidence = "Seans kesiminde doğrulanmış bildirim yok.", None
    if filings:
        recent = max(filings, key=lambda f: (f["filed"], f["accession"]))
        codes = ", ".join(ITEMS[i] for i in recent["items"])
        note = FORMS[recent["form"]] + (" · " + codes if codes else "")
        evidence = recent["accession"]
    supported = bool(evidence and row["fresh"] and row["score"] is not None and row["technical"]
                     and type(row["source"]) is int and row["source"] > 0
                     and row["scoreDay"] and 0 <= (cutoff-date.fromisoformat(row["scoreDay"])).days <= 7)
    trend = (row["technical"] or {}).get("trend")
    if row["risk"]:
        counter = "Risk işaretini bildirimin asıl metninde doğrula. Bildirim başlığı tek başına yeterli değil."
    elif not supported or row["coverage"] < 60:
        counter = "Kanıt veya kapsam sınırlı. Eksik veriler yön hipotezini değiştirebilir."
    elif ((row["trendText"] == "Aşağı" and trend >= 65)
          or (row["trendText"] == "Yukarı" and trend < 50)):
        counter = "21 seans tahmini ile trend ayrışıyor. Sonraki kapanışlarda dönüş ihtimalini sına."
    else:
        counter = "Bildirimin fiyat etkisi kanıtlanmadı. Sonucu aynı vadede SPY ile karşılaştır."
    return dict(**research_fields(row, cutoff), sourced=supported, eventNote=note, evidence=evidence, counterpoint=counter,
                question=QUESTIONS.get(row["sector"], "Faaliyet nakdi sürdürülebilir mi?"))
