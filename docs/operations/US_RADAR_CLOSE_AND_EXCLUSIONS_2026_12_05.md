# ABD kapanış taraması ve kesin eleme

5.000 şirket bir tahmindir. Hedef, doğrulanabilen tüm ABD borsa şirketlerini kapsamak; doğrulanan şirketleri puanlama akışına aynı çalışmada sokmaktır. Şirket keşfi Google Finance'ten yapılır. Borsa ve SEC verileri kimlik, kotasyon ve finansal değerleri doğrular. Puana yetmeyen kaynak eksiği kesin eleme değildir. Ön katılım kontrolü hızlıdır: yalnız doğrulanmış ihlal veya açık banka, sigorta ya da alkol faaliyeti elenir. Geniş finans sektörü etiketi veya eksik SIC tek başına kesin ihlal değildir. Kimliği ve hisse türü doğrulanan belirsiz şirket puanlamaya gecikmeden geçer; ayrıntılı kontrol yalnız finansal inceleme sonunda alıma yaklaşan adaylarda yapılır. Sicil/tür doğrulaması katılım kararı değildir.

- **Kesin eleme:** Kaynakla doğrulanan katılım ihlali, yasaklı faaliyet veya ağır finansal sorun/iflas/konkordato. Verinin gelmemesi, katılımın belirsizliği veya tek başına negatif özkaynak bu durum değildir. Kesin eleme günlük taramaya alınmaz. Son doğrulama tarihinden altı takvim ayı sonra yeniden incelenir. Zekeriya özellikle isterse erken incele; bu, önceki elemenin kendiliğinden kalkması anlamına gelmez.
- **Kapanış taraması:** İşlem yapılan her ABD seansı kapanınca bir kez. Tatil günü yok; erken kapanış resmî takvimden. Yeni veriyi değerlendir, değişmeyen finansal girdileri tekrar indirme. Aynı seansı ikinci kez çalıştırma. Ön ve ileri puan ayrı kayıt. Katılımı belirsiz şirket puanlanabilir, ancak AL önerilemez.
- **Karar:** Raporu makro ve şirket gelişmeleri, doğrulanmış haber, küresel olaylar ve finansal/teknik kanıtla uyumlu güncelle. Yeni aday için gerekçe ve duruma en uygun karar etiketini kullan. AL, ALMA, BEKLE ve İZLE örnektir, zorunlu liste değildir. Finansal olarak güçlü ama katılımı belirsiz aday için örnek: BEKLE · Katılım teyidi gerekli. Güncel katılım kanıtı ve karar verisine dair eski kalite kapıları AL için yürürlükte. Etiketler gerçek alım emri değildir.

[İlk kesin eleme kaydı](../evidence/us-definite-exclusions.json) altı doğrulanmış kaydı içerir; bütün ABD için tamamlanmış eleme listesi değildir. Seans otomasyonu kurulduktan sonra ilk canlı kapanış çalışması ayrıca doğrulanır.

```sh
PYTHONPATH=src python -m scripts.us_exclusion_review --registry docs/evidence/us-definite-exclusions.json --as-of 2027-06-03
```
