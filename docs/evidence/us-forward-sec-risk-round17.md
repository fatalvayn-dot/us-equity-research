# Tur 17: İki seviyeli risk kapısı ve bağımsız doğrulama

Yalnız [v2 hazırlık taslağı #295](https://github.com/fatalvayn-dot/us-equity-research/pull/295).
V1, 667 sembol, ana dal ve canlı defter değiştirilmedi. Sinyal ağırlıkları sıfır; karar/emir yok.

## A listesi: 20 aday

[SEC koşusu 47713437780](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47713437780) ·
[Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47713437780/artifacts/16014815456) ·
SHA-256 `57e73bdca063a0ffdb06ba2e3f3ef01194d332c78495aa1d4d18d01b5e764cce`.
4 Aralık sayısal kanıtı tekrar kullanıldı; fiyat tekrar çekilmedi. 5 Aralık sonuna kadar SEC kapsamı 20/20. Yerel tam test paketi: 1.396 test geçti. Bu turdaki SEC iş akışı salt okunurdur.

- **Otomatik tam puan: 8**; 7 bilgi bayraklı, 1 yalnız bilgi kanıtı eksik (ISRG). Eski elle puanla örtüşen 4 aday olduğu için 8 sonucu 8 yeni puan demek değildir.
- **Kritik bayrakla bekleyen: 2** (MPWR, NVDA); **kritik kanıt eksiği: 2** (PLTR, DVN).
- **Herhangi bir kanıt eksiği: 17**, bunun 15'inde kritik kanıt eksik değil. Model engeli 4 (RDDT, INCY, MLI, CF), tüm sayısal engeller 9. Bu ölçüler kesişir, toplanmaz.
- Eski 5 manuel puan saklandı: ALAB 77, CRDO 77, MU 87 (raporlanan; önceki normalleştirilmiş 77 ayrı), NBIX 79 otomatik puanla bire bir aynı; PLTR 77'nin yeni otomatik karşılığı üretilmedi, iç kontrol kanıtı eksik.
- [NVDA'nın NT 10-Q Part III kaydı](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000095/q3fy27nt10-q.htm) iç soruşturmayı ve giderilmemiş önemli iç kontrol zayıflıklarını destekliyor. Geç bildirim ve iç kontrol ayrı kritik sinyaller. [ALAB yıllığı](https://www.sec.gov/Archives/edgar/data/1736297/000173629726000010/alab-20251231.htm) eski zayıflığın giderildiğini, [son çeyreklik](https://www.sec.gov/Archives/edgar/data/1736297/000173629726000045/alab-20260930.htm) kontrollerin etkinliğini destekliyor. Müşteri ve döngü bilgileri korunuyor.
- Birleşmenin kendisi bilgi; işlem durması/askı kritik. Kesin eleme şüphesi SEC SIC ve [8-K Madde 1.03](https://www.sec.gov/about/form8-k.pdf) ile taranır. SEC kapsamı borsa halt kaydı yerine geçmez; kapsam dışı olay veya gizli eksik belge olabilir. Katılım uygunluğunu teyit etmez.
- Bilgi eksiği, taban güveni bir kademe düşürür; bilgi bayrağı güveni en çok orta yapar. Kritik bayrak veya kritik eksiği otomatik tam puanı bekletir. Bilgi eksiğini “temiz” diye göstermedik.
- Olumlu kararın ayrı önkoşulları: tam puan, kritik risk ve kritik kanıt eksiği olmaması, döngüsel şirkette normalleştirilmiş değerleme, katılım teyidi ve insan incelemesi. Hiçbir otomatik skor karar etiketi üretmez.

| Şirket | Otomatik tam | Kritik bayrak | Kritik eksik | Bilgi bayrağı | Bilgi eksiği | Model engeli |
|---|---:|---|---|---|---|---|
| ALAB | 77 | Yok | Yok | Müşteri, Döngü | Tek seferlik | Yok |
| CRDO | 77 | Yok | Yok | Müşteri, Döngü | Tek seferlik | Yok |
| MPWR | Yok | 8-K 4.01/4.02, İç kontrol | Yok | Müşteri | Tek seferlik | Yok |
| MU | 87 | Yok | Yok | Müşteri, Döngü | Tek seferlik | Yok |
| NBIX | 79 | Yok | Yok | Müşteri, Satın alma, Tek seferlik | Yok | Yok |
| PLTR | Yok | Yok | İç kontrol | Müşteri, Çok sınıflı pay | Tek seferlik | Yok |
| RDDT | Yok | Yok | Yok | Çok sınıflı pay | Müşteri, Tek seferlik | Var |
| ZM | 68 | Yok | Yok | Çok sınıflı pay | Müşteri, Tek seferlik | Yok |
| AUPH | Yok | Yok | Yok | Müşteri, Satın alma | Döngü, Tek seferlik | Yok |
| ISRG | 79 | Yok | Yok | Yok | Müşteri, Tek seferlik | Yok |
| RIGL | Yok | Yok | Yok | Müşteri | Döngü, Satın alma, Tek seferlik | Yok |
| ADI | Yok | Yok | Yok | Müşteri, Döngü, Satın alma | Tek seferlik | Yok |
| INCY | Yok | Yok | Yok | Müşteri, Tek seferlik | Yok | Var |
| MLI | Yok | Yok | Yok | Tek seferlik | Müşteri | Var |
| REGN | 64 | Yok | Yok | Müşteri, Çok sınıflı pay | Tek seferlik | Yok |
| CF | Yok | Yok | Yok | Müşteri, Döngü, Tek seferlik | Yok | Var |
| FSLR | 88 | Yok | Yok | Müşteri | Tek seferlik | Yok |
| NVDA | Yok | İç kontrol, Geç bildirim | Yok | Müşteri, Döngü | Tek seferlik | Yok |
| DVN | Yok | Yok | Süreklilik, İç kontrol | Satın alma | Müşteri, Döngü, Tek seferlik | Yok |
| EOG | Yok | Yok | Yok | Yok | Müşteri, Döngü, Tek seferlik | Yok |

Elle çapraz kontrol: [PLTR Madde 4](https://www.sec.gov/Archives/edgar/data/1321655/000132165526000048/pltr-20260930.htm) etkinlik ifadesinin arasına tasarım ve işleyiş nitelemesini koyuyor. [DVN Madde 4](https://www.sec.gov/Archives/edgar/data/1090012/000119312526451216/dvn-20260930.htm) özne ile “etkin” arasına kural atfı koyuyor; ayrıca birleşme kontrollerinin kapsamı ayrı. [DVN 10-K/A](https://www.sec.gov/Archives/edgar/data/1090012/000110465926046005/tmb-20251231x10ka.htm) yalnız Part III'ü (ve iki imza ekini) güncelliyor; [orijinal 10-K](https://www.sec.gov/Archives/edgar/data/1090012/000119312526056485/dvn-20251231.htm) bütünüyle ikame edilmemeli. Donmuş otomatik koşu bu ibareleri olumlu kanıt olarak okuyamadı. Elle bulgular durumun “kanıt eksik” olduğunu, giderilmemiş zayıflık tespit edilmediğini gösterir; puanlar geriye dönük otomatikmiş gibi değiştirilmedi.

## Bağımsız örnek yöntemi

A listesinden ayrı, 20 farklı SEC CIK, 11 sektör. Puanlı donmuş listedeki uygun şirketlerden sabit SHA-256 tohumu `20261206:round17:` ile seçildi. Önce her temsil edilen sektörden bir, sonra tohumla belirlenen dokuz sektörden ikinci şirket alındı. A ve tema kuyruğunun şirketleri ile önceki bilinen prova sembolleri çıkarıldı. Referansı inceleyen aşama, bu örneğin tarayıcı çıktısını görmedi; tarayıcı çalışırken referans etiketleri yalnız skor kartına girdi, tespit koduna verilmedi. Kanıt yetersizse olumsuz etiket varsayılmaz.

Geri çağırım = yakalanan / elle doğrulanmış pozitifler; kaçış oranı = kaçan / elle doğrulanmış pozitifler. Yanlış pozitif oranı = yanlış pozitif / tarayıcının sonuç verdiği elle doğrulanmış negatifler. Sonuç vermeyen (belirsiz) negatifler ve referansı belirsizken tarayıcının ürettiği bayraklar ayrı gösterilir. 20 şirket ve az sayıda pozitif örnek genelleme için yeterli değildir.

### Bağımsız koşu sonuçları

[Elle referansın ilk commit'i](https://github.com/fatalvayn-dot/us-equity-research/commit/aaec09ea0feffb8f07df6c166c835a36c68321c2) · [SHA-256 mühür commit'i](https://github.com/fatalvayn-dot/us-equity-research/commit/d1ecf3e8bd72c620f55793c6fd20538876ce6231) · [GitHub koşusu 47714058536](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47714058536) · [Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47714058536/artifacts/16014219008).
Referans SHA-256: `be8188293c5c0f2c8058c91d36b53530701249f1fa1fd828298a51aac6d0d38b`. ZIP SHA-256: `53affbbf418ba9d5409643ee43af3c4a407a9c494655e24fac14c529d2b676c8`. Koşu commit'i: `5139db8613055dc5e621d88a770b904aebd73bc2`.

20 farklı şirket × 11 risk kontrolü = 220 karşılaştırma. Elle 12 bayrak doğrulandı, 94 kontrolde bayrak yokluğu doğrulandı, **114 kontrol belirsiz**. Belirsizler hata oranı paydasına konmadı. İşlem askısı ve kesin eleme için bu örnekte bağımsız kesin negatifler yok; bu iki kontrol doğrulanmış sayılmaz.

| Seviye | Yakalanan / pozitif | Kaçan | Yakalama | Kaçış | Yanlış pozitif / sonuç verilen negatif | Yanlış pozitif oranı | Tarayıcının sonuç veremediği negatif | Referansı belirsiz ek bayrak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Tümü | 10/12 | 2 | %83,3 | %16,7 | 3/72 | %4,2 | 22 | 7 |
| Kritik | 2/2 | 0 | %100,0 | %0,0 | 2/71 | %2,8 | 5 | 1 |
| Bilgi | 8/10 | 2 | %80,0 | %20,0 | 1/1 | %100,0 | 17 | 6 |

Doğrulanmış farklar (referans belirsizken üretilen bayraklar ve sonuçsuz negatifler kanıt dosyasında ayrı):
- **ASTS / nonrecurring_items**: Kaçan; otomatik durum `unknown`. [SEC 1](https://www.sec.gov/Archives/edgar/data/1780312/000119312526453759/asts-20260930.htm)
- **SBET / going_concern**: Yanlış pozitif; otomatik durum `flagged`. [SEC 1](https://www.sec.gov/Archives/edgar/data/1981535/000149315226009214/form10-k.htm) · [SEC 2](https://www.sec.gov/Archives/edgar/data/1981535/000149315226050483/form10-q.htm)
- **RVMD / internal_controls**: Yanlış pozitif; otomatik durum `flagged`. [SEC 1](https://www.sec.gov/Archives/edgar/data/1628171/000119312526447253/rvmd-20260930.htm) · [SEC 2](https://www.sec.gov/Archives/edgar/data/1628171/000119312526335104/rvmd-20260630.htm) · [SEC 3](https://www.sec.gov/Archives/edgar/data/1628171/000119312526208969/rvmd-20260331.htm)
- **ZS / customer_concentration**: Yanlış pozitif; otomatik durum `flagged`. [SEC 1](https://www.sec.gov/Archives/edgar/data/1713683/000171368326000257/zs-20261031.htm) · [SEC 2](https://www.sec.gov/Archives/edgar/data/1713683/000171368326000157/zs-20260731.htm) · [SEC 3](https://www.sec.gov/Archives/edgar/data/1713683/000171368326000096/zs-20260430.htm)
- **EXP / cycle_peak**: Kaçan; otomatik durum `clear`. [SEC 1](https://www.sec.gov/Archives/edgar/data/918646/000119312526230979/exp-20260331.htm) · [SEC 2](https://data.sec.gov/submissions/CIK0000918646.json)

### Canlıya geçmeden önce

- **İki yanlış kritik engel:** [SBET FY25 Not 2](https://www.sec.gov/Archives/edgar/data/1981535/000149315226009214/form10-k.htm) FY24 süreklilik şüphesinin giderildiğini açıkça yazıyor. [RVMD son 10-Q](https://www.sec.gov/Archives/edgar/data/1628171/000119312526447253/rvmd-20260930.htm) geçerli bir zayıflık değil, koşullu risk uyarısı içeriyor. Tarihsel ve koşullu söylemi cari bulgudan ayır.
- **Bir yanlış bilgi bayrağı:** [ZS son 10-Q](https://www.sec.gov/Archives/edgar/data/1713683/000171368326000257/zs-20261031.htm): kanal dağılımı ve alacak konsantrasyonu, tek bir müşterinin satış payı değil. Üçünün paydası ayrıştırılmalı.
- **İki kaçan bilgi bayrağı:** ASTS'nin uydu zararının özel XBRL etiketi aynı dönem konsolide net zararla eşleştirilmeli. EXP'de çimento SIC 3241 için resmî CAPEX karşılaştırması kapsam dışında kalmış.
- Bu koşuda **yalnız iki pozitif kritik örnek** vardı. Bilgi seviyesinde elle doğrulanmış 18 negatifin 17'sinde tarayıcı sonuç veremedi; dolayısıyla 1/1 yanlış-pozitif oranı, bilgi taramasının genel yanlış pozitif oranı değildir. Denetim örneğini artık biliyoruz; bu kayıtlar sonraki düzeltmeye regresyon örneği olabilir ama ikinci bir bağımsız doğrulama sayılmaz.
- İki kritik yanlış pozitif giderilmeden otomatik risk sınıflandırmasını canlıya almadım.
