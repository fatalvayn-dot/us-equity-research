"""Document-grounded research cards. No free text from a provider or LLM."""
from datetime import date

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


def company_card(row, session):
    cutoff = date.fromisoformat(session)
    filings = row["filings"]
    for filing in filings:
        validate_filing(filing, row["cik"])
        if date.fromisoformat(filing["filed"]) > cutoff:
            raise ValueError("Kesim sonrasındaki bildirim kullanılamaz.")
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
    return dict(sourced=supported, eventNote=note, evidence=evidence, counterpoint=counter,
                question=QUESTIONS.get(row["sector"], "Faaliyet nakdi sürdürülebilir mi?"))
