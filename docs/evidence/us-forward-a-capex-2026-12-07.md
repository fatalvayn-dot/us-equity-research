# A-v2: FY2025 CAPEX kaynağı kontrolü

Gerçek SEC 10-K nakit akışı ve satır bağlamı. [Makinece doğrulanabilir makbuz](us-forward-a-capex-2026-12-07.json) SEC adresini, aksesyonu, kesin XBRL etiketini, bağlamı, değerleri ve indirilen özgün yanıtların SHA-256 değerini taşır.

| Şirket | Kaynak kanıtı | Sınır |
|---|---|---|
| RIGL | [2025 10-K nakit akışı](https://www.sec.gov/Archives/edgar/data/1034842/000103484226000015/rigl-20251231.htm#f-312): 0 USD. | Çizginin değeri yalnız bu satırın `ixt:fixed-zero` dönüşümüyle sıfır; eksik CAPEX sıfıra çevrilmez. Önceki yıl 36.000 USD ayrıca yazılı. |
| EOG | [2025 10-K nakit akışı](https://www.sec.gov/Archives/edgar/data/821189/000082118926000054/eog-20251231.htm#f-377): petrol/gaz varlıkları 6.115.000.000 USD + diğer PP&E 479.000.000 USD = 6.594.000.000 USD. | Ayrı ek tablonun 12.741.000.000 USD tutarı kullanılmadı. İki doğrudan nakit satırının toplamı; satın alma kaynaklı değerlendirme ve tarihsel kıyas ayrı. |
| AUPH | [2025 10-K](https://www.sec.gov/Archives/edgar/data/1600620/000160062026000017/auph-20251231.htm#f-332): 252.000 USD. | Maddi ve maddi olmayan alımlar tek satır; sadece PP&E kanıtı değil. Ayrı finansal kiralama anapara ödemesi CAPEX olarak eklenmedi. |
| INCY | [2025 10-K](https://www.sec.gov/Archives/edgar/data/879169/000087916926000010/incy-20251231.htm#f-346): 58.867.000 USD. | “Diğer üretken varlıklar” etiketi; 25.000.000 USD maddi olmayan varlık ödemesi ayrı. Tek başına PP&E muhasebe kapsamını kanıtlamaz; sektör modeli engeli ayrıca açık. |

Gerçek veride dört şirketin orijinal satırları okundu; RIGL ve EOG için SEC Submissions en güncel yıllık form/aksesyonu ayrıca doğrulandı. Dört sınır testi ve altı mevcut değerleme testi yerelde geçti. Bu değişiklik yalnız kaynak kanıtı ve izole doğrulayıcıdır. A listesi fiyatları/önceki risk taraması tekrarlanmadı; bağlayıcı skor, yeni tam puan, karar etiketi veya fiyat yayımı yok. V1, ana dal ve canlı defter değişmez. Sonraki iş, mevcut güvenli sayısal girdilerle yalnız RIGL/EOG için değerleme kapısını doğrulamak; uygun kanıt olmadan AUPH/INCY’yi PP&E olarak kullanmamak.
