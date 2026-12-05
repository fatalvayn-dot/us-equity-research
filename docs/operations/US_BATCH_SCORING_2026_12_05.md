# ABD aday doğrulama ve ön puanlama

5 Aralık 2026 itibarıyla 63 yeni Google Finance izi denetlendi. 45 araştırma adayı doğrulandı ve hepsi aynı çalışmada ön puanlamaya girdi: 39 ön puan, 6 veri yetersizliği. Mevcut 401 puansız adayın 387'si ön puan aldı. Toplam **547 aday, 527 puanlı** (8 tam, 519 ön), 20 puansız. 101 eski puan değiştirilmedi. Sonraki keşif kuyruğunda 44 ham iz ve ayrı beş geçici erişim hatası var.

- [Aday paketi](../evidence/us500-google-frontier-pass07-2026-12-05.json)
- [Puan kanıtı, kapsam ve kaynak denetimi](../evidence/us-bulk-financial-preliminary-2026-12-05-summary.json)

Puanlar SEC'nin resmi [CompanyFacts toplu arşivindeki](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) USD yıllık beyanlarına dayanır. Eksik bileşenler sıfır sayılmaz. Arşiv üyesi, dönem, açıklama ve finansal değer kanıtı tutulur. Finansal ön puanlar tam puan, katılım onayı veya alım kararı değildir. İlgili fiyat ve tam risk kontrolü yapılmadı.

**5.000 kapsamı:** Güncel NYSE/Nasdaq doğrulama kapısında 4.852 tekil ihraççı bulundu (faaliyet filtreleri ve puanlama öncesi). 369 türü ve 28 kimliği bekleyen liste satırı bu sayıda yoktur. Bu ölçüm tüm ABD borsaları için üst sınır değildir. SEC ve Nasdaq Trader listeleri keşif girdisi yapılmadı; yeni aday keşfinin kaynağı Google Finance olarak kaldı.

## Tekrar üretim

Doğrulanmış 500 aday listesi ile bir veya daha çok doğrulama paketi kullan. Aynı resmi SEC CompanyFacts arşivini bir kez indir; ham arşivi depoya koyma.

```sh
PYTHONPATH=src python -m scripts.score_us_bulk_research_preliminary \
  --data /path/with/companyfacts.zip \
  --source-last-modified 2026-12-05T05:02:10Z \
  --extra-frontier docs/evidence/us500-google-frontier-pass07-2026-12-05.json
```
