# Tur 16: A-v2 otomatik SEC risk taraması

[Koşu 47698614094](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47698614094) · [Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47698614094/artifacts/16008421822) · SHA-256: `bdb6efeda57be240aee87a42e2c04fb5bf361d074898b6cc86f24d11e67b722f`.

SEC inceleme kesimi: 6 Aralık 2026, 5 Aralık sonuna kadar yayımlanmış dosyalar.
Sayısal girdi: 4 Aralık seansı, doğrulanmış 15. tur koşusu 47681315328.
Piyasa verisi yeniden çekilmedi. V1, 667 sembol ve canlı defter değişmedi.

- **20 aday:** otomatik tam 0; bayraklı 18; kanıt eksik 2; temiz 0.
- **Model engeli 4**, tüm sayısal engeller 9; bunlar risk sınıflarıyla kesişir.
- On elle incelenmiş şirketten 10/10'unda en az bir beklenen işaret bulundu. 13/14 beklenen bayrak yakalandı. Bu bir ölçüm örneği; genel doğruluk veya güvenilirlik iddiası değil.
- Tek seferlik kalem ölçüsü aynı dönem ve aynı USD kapsamındaki |kalem| / |net kâr|. Bu prova için %10 üzeri uyarı; kâr yokluğu veya kapalı etiket sıfır kabul edilmez. Aynı tutar yinelenmez, örtüşen kalemler toplanmaz. Müşteri eşiği kesin olarak %10 üstüdür.
- Olay tespiti SEC dosyalarında; SEC dışında bildirilen işlemler veya borsa durdurmaları eksik kalabilir. Bayrak bir inceleme işaretidir, yatırım kararı değildir. Net/temiz sınıf için tüm kontrollerin tamamlanması gerekir.

## Önceki dokuz aday ve NBIX: manuel karşılaştırma

| Şirket | Elle beklenen | Otomatik yakalanan | Kaçan | Ek işaretler |
|---|---|---|---|---|
| ALAB | Döngü zirvesi | Döngü zirvesi | — | Müşteri yoğunlaşması, İç kontrol |
| CRDO | Müşteri yoğunlaşması, Döngü zirvesi | Müşteri yoğunlaşması, Döngü zirvesi | — | — |
| MPWR | İç kontrol | İç kontrol | — | 8-K 4.01/4.02, Müşteri yoğunlaşması |
| MU | Döngü zirvesi | Döngü zirvesi | — | Müşteri yoğunlaşması |
| NBIX | Müşteri yoğunlaşması, Önemli satın alma | Müşteri yoğunlaşması, Önemli satın alma | — | Tek seferlik kalem |
| PLTR | Çok sınıflı pay | Çok sınıflı pay | — | Müşteri yoğunlaşması |
| ZM | Çok sınıflı pay | Çok sınıflı pay | — | — |
| REGN | Çok sınıflı pay | Çok sınıflı pay | — | Müşteri yoğunlaşması |
| FSLR | Müşteri yoğunlaşması | Müşteri yoğunlaşması | — | — |
| NVDA | Döngü zirvesi, İç kontrol, Geç bildirim | Döngü zirvesi, Geç bildirim | İç kontrol | Müşteri yoğunlaşması |

### Kontrol örnekleri ve hata payı

- **NBIX:** [10-Q Not 3](https://www.sec.gov/Archives/edgar/data/914475/000091447526000054/nbix-20260930.htm) müşteri payları %36, %24 ve %29; Not 2 Soleno kapanışı 18 Mayıs 2026. İkisi de yakalandı. Geçmiş 79 araştırma puanı değişmez.
- **ISRG:** [10-Q Madde 4](https://www.sec.gov/Archives/edgar/data/1035267/000103526726000071/isrg-20260930.htm) kontrolleri destekler ama müşteri ve tek seferlik kalem kanıtı tamamlanmadan temiz değil.
- **NVDA:** [4 Aralık NT 10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000095/q3fy27nt10-q.htm) gecikme olarak yakalandı. Bildirimdeki iç kontrol zayıflığı ayrı 10-K/10-Q taramasında yakalanmadı. Gecikme bildirim metni farklı kaynak türü olarak işlenmeli.
- **ALAB:** [FY25 10-K](https://www.sec.gov/Archives/edgar/data/1736297/000173629726000010/alab-20251231.htm) geçmiş zayıflıkların giderildiğini açıkça belirtiyor. Bu satır otomasyonun mevcut zayıflık bakımından yanlış pozitifidir; ALAB'ın diğer bayraklarını kaldırmaz.
- **CF:** [30 Eylül 10-Q](https://www.sec.gov/Archives/edgar/data/1324404/000132440426000025/cf-20260930.htm) çeyreklik iş kesintisi sigorta tahsilatı 62 milyon USD / ortaklara ait net kâr 436 milyon USD, %14,22. Ayrı dokuz aylık kalemler otomatik olarak bu çeyrek oranına eklenmez.

## 20 adayın durumu

| Aday | Risk sınıfı | Otomatik bayraklar | Kanıtı eksik taramalar | Sayısal kapı |
|---|---|---|---|---|
| ALAB | bayraklı | İç kontrol, Müşteri yoğunlaşması, Döngü zirvesi | Tek seferlik kalem | Geçti |
| CRDO | bayraklı | Müşteri yoğunlaşması, Döngü zirvesi | Tek seferlik kalem | Geçti |
| MPWR | bayraklı | 8-K 4.01/4.02, İç kontrol, Müşteri yoğunlaşması | Tek seferlik kalem | Geçti |
| MU | bayraklı | Müşteri yoğunlaşması, Döngü zirvesi | Tek seferlik kalem | Geçti |
| NBIX | bayraklı | Müşteri yoğunlaşması, Önemli satın alma, Tek seferlik kalem | — | Geçti |
| PLTR | bayraklı | Müşteri yoğunlaşması, Çok sınıflı pay | İç kontrol, Tek seferlik kalem | Geçti |
| RDDT | bayraklı | Çok sınıflı pay | Müşteri yoğunlaşması, Tek seferlik kalem | Model engeli |
| ZM | bayraklı | Çok sınıflı pay | Müşteri yoğunlaşması, Tek seferlik kalem | Geçti |
| AUPH | bayraklı | Müşteri yoğunlaşması, Önemli satın alma | Tek seferlik kalem, Döngü zirvesi | Veri engeli |
| ISRG | kanıt eksik | — | Müşteri yoğunlaşması, Tek seferlik kalem | Geçti |
| RIGL | bayraklı | Müşteri yoğunlaşması | Önemli satın alma, Tek seferlik kalem, Birleşme/askı, Döngü zirvesi | Veri engeli |
| ADI | bayraklı | Müşteri yoğunlaşması, Önemli satın alma, Döngü zirvesi | Tek seferlik kalem | Veri engeli |
| INCY | bayraklı | Müşteri yoğunlaşması, Tek seferlik kalem | — | Model engeli |
| MLI | bayraklı | Tek seferlik kalem | Müşteri yoğunlaşması | Model engeli |
| REGN | bayraklı | Müşteri yoğunlaşması, Çok sınıflı pay | Tek seferlik kalem | Geçti |
| CF | bayraklı | Müşteri yoğunlaşması, Tek seferlik kalem, Döngü zirvesi | — | Model engeli |
| FSLR | bayraklı | Müşteri yoğunlaşması | Tek seferlik kalem | Geçti |
| NVDA | bayraklı | Geç bildirim, Müşteri yoğunlaşması, Döngü zirvesi | İç kontrol, Tek seferlik kalem | Geçti |
| DVN | bayraklı | Önemli satın alma, Birleşme/askı | Süreklilik, İç kontrol, Müşteri yoğunlaşması, Tek seferlik kalem, Döngü zirvesi | Veri engeli |
| EOG | kanıt eksik | — | Müşteri yoğunlaşması, Tek seferlik kalem, Döngü zirvesi | Veri engeli |

## Model ve yatırım harcaması engelleri

| Şirket | Önerilen v2 hazırlığı; puan kapısı henüz açılmadı |
|---|---|
| RDDT (7374) | Ortak bileşenler ve doğrulanmış değerleme tam ise ayrı çekirdek-tam; güven en çok orta. A/B sınıf istisnası ve inceleme bayrağı devam eder. |
| INCY (8731) | Önce CAPEX eşlemesi. [FY25 10-K](https://www.sec.gov/Archives/edgar/data/879169/000087916926000010/incy-20251231.htm#f-346) nakit akışında 58,867 milyon USD `PaymentsToAcquireOtherProductiveAssets`, 25 milyon USD maddi olmayan varlık ödemesi ayrı. Etiket ancak özgün bağlamla, şirkete özel ve eşdeğer olmayan alternatif olarak; sonra çekirdek-tam ve tek seferlik kalem incelemesi. |
| MLI (3350) | Ortak bileşenler doğrulanırsa çekirdek-tam adayı; sigorta tahsilatını normalize et, bakır döngüsünü ve tematik yoğunlaşmayı ayrı göster. |
| CF (2870) | Önce ortak net kâr ve yükümlülük tanımlarını doğrula. Kimya/gübre döngüsü ile 2026 sigorta ve dava kazançlarını incele. Model dışından doğrudan tam puan yok. |
| AUPH | [FY25 10-K](https://www.sec.gov/Archives/edgar/data/1600620/000160062026000017/auph-20251231.htm#f-332): 252 bin USD `PaymentsToAcquireOtherProductiveAssets`, mülk/ekipman/maddi olmayan varlıklar birleşik; PP&E ile aynı değil. Etiket bağlamını koruyan ayrı varyantı test et; kira anapara ödemesini ekleme. |
| RIGL | [FY25 10-K](https://www.sec.gov/Archives/edgar/data/1034842/000103484226000015/rigl-20251231.htm#f-312): şirkete özgü `rigl:PaymentsToAcquireCapitalExpenditures`, aynı dönem USD ve `ixt:fixed-zero`. Sıfır özgün beyandan, eksik veriyi doldurarak değil. Sadece RIGL için aynı bağlamda regresyon testiyle eşleştir. |
| EOG | [FY25 10-K](https://www.sec.gov/Archives/edgar/data/821189/000082118926000054/eog-20251231.htm#f-377): nakit akışında petrol/gaz mülk ve ekipman 6.115 milyon, diğer PP&E 479 milyon USD. 6.594 milyon USD ayrı nakit CAPEX köprüsü olarak incelenebilir; satın alım ve 12.741 milyon USD başka tablodaki etiket ikinci kez eklenmez. Encino ve yükümlülük kapsamı ayrı engel. |

Çekirdek-tam genel model gevşetmesi değildir; yalnız tüm ortak bileşenler ve
değerleme kapısı geçilirse, ayrı etiket ve orta güven tavanıyla incelenir.
Girdi V1, 667 sembol ve canlı defter sabittir.


EOG/Encino 1 Ağustos 2025 kapanışı bu 12 aylık pencere dışında. Muhasebe tutarının 2026'da kesinleşmesi yeni satın alma sayılmadı; karşılaştırma dönemi farkı ayrı inceleme olarak sürer.
