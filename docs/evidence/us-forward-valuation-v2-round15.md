# A-v2 otomatik değerleme provası

V1, canlı evren ve defter değişmez. Bu hat, yalnız mevcut A-v2 listesinin
20 üyesini ayrı v2 hazırlığında işler. Karar ve emir üretmez.

- Kaynak: Alpaca SIP `raw` son tamamlanmış kapanış + özgün SEC kapak sayfasıyla
  uzlaştırılmış `dei:EntityCommonStockSharesOutstanding` (tarihli); onaylanan
  sınıf istisnaları ayrı bayraklıdır. Üçüncü taraf fiyatı puan girdisi değildir.
- Ham piyasa girdileri ve piyasa değeri yazılmadan geriye dönük yıllık SNAG,
  F/K, F/S ve açık borç/nakit etiketlerinin uygun olduğu yerde gösterge EV
  çarpanları raporlanır. Uzun vadeli borcun güncel/uzun kısmına dayalı EV
  göstergesi, tüm borç benzeri kalemlerin tam incelemesi değildir.
- SPY ile 250 eşleşen düzeltilmiş seans, son 63 ham kapanış × hacim
  ve sayım tarihinden kapanışa ham/split fiyat karşılaştırması gerekir.
  Ham/split mutabakatı tek başına her sermaye değişikliğini dışlamaz.
- Tam puan kapısı: kesin eleme kontrolü, özgün SEC hisse kimliği, doğru
  dönem/kapsam, modelin altı bileşeni, fiyat geçmişi ve risk taraması.
  Kanıtı eksik risk, temiz kabul edilmez. Hesaplanan bileşen yeni onay
  veya aday etiketi değildir. Karşılaştırma için eski araştırma
  puanları ile üçüncü taraf çapraz kontrolleri ayrı alanlarda tutulur.
- [Alpaca bar parametreleri](https://docs.alpaca.markets/us/reference/stockbars) ·
  [SEC EDGAR API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

## İlk gerçek prova: 4 Aralık seansı

[Actions 47681121480](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47681121480):
20/20 ham fiyat, SEC pay sayısı ve 250 seans; 16/20 SNAG getirisi;
11 nicel kapısı açık, risk incelemesinde; 9 veri/model engeli.
Ham/split/düzeltilmiş sorgular 3 HTTP 200, 401/403/429 sıfır.
Karşılaştırılabilen beş eski puanın farkı sıfır (ALAB 77, CRDO 77, MU 87,
NBIX 79, PLTR 77). ISRG, ADI ve MLI'nin üç çapraz kontrol farkı 0,01
yüzde puanı altında. AUPH ve INCY üretim yatırım harcaması kalemi
kanıtlanmadığından önceki yaklaşık FCF göstergesi puana aktarılmadı.

## İkinci prova: doğrulanmış sonuç

[GitHub Actions 47681315328](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47681315328),
seans 4 Aralık; code head `3c825e0af0ce1fbcbf68dc337e45ba7b9119d5ff`.
[Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47681315328/artifacts/16001470456)
doğrulanan SHA-256: `a33b8a7d7986b385b5e5c139b5191124f3a105fd45b36c6120ea9504c888295d`.

20/20 ham kapanış + SEC kapak kimliği + 250 seans. 16 SNAG, 4 EV
göstergesi (ADI/NVDA/DVN/EOG). Alpaca erişimi 3,44 saniye; 3 HTTP 200;
401/403/429 sıfır. Risk nedeniyle yeni yayımlanmış otomatik tam puan **0**.
9 aday nicel kapıyı geçti ve somut risk bayrağıyla incelemede:
ALAB, CRDO, MPWR, MU, PLTR, ZM, REGN, FSLR, NVDA. NBIX ve ISRG
nicel kapıyı geçti; somut bayrak yok ama risk kanıtı henüz tam değil.
Bu ikisi bayraklı insan incelemesiyle aynı sınıfa alınmaz.

| Veri/model engeli | Semboller |
|---|---|
| Model yok | RDDT, INCY, MLI, CF |
| Kapsamı doğrulanmış yatırım harcaması yok | AUPH, RIGL, INCY, EOG |
| Literal yükümlülük; ayrıca DVN faaliyet kârı | ADI, DVN, EOG |

Engel sınıfları kesişir; toplam 9 farklı şirket. Birleşme sonrası
dönem uyumu ve tek seferlik kalemler normalleştirilene kadar risk bayrağı korunur.
Eski beş toplam aynı: ALAB 77, CRDO 77, MU 87 (raporlanan varyant),
NBIX 79, PLTR 77. Beş çapraz kontrol: ISRG -0,004, ADI +0,003,
MLI +0,001 yüzde puanı; AUPH ve INCY CAPEX nedeniyle karşılaştırılamadı.
Çapraz kontrol değerleri üretim puanına girdi değil.

### Bu oturumun kaynaklı risk incelemesi

- [CF](https://www.sec.gov/Archives/edgar/data/1324404/000132440426000025/cf-20260930.htm):
  Dokuz aylık sonuçta 137 milyon USD sigorta ve yaklaşık 170 milyon USD dava uzlaşması kazancı.
- [FSLR](https://www.sec.gov/Archives/edgar/data/1274494/000127449426000021/fslr-20251231.htm):
  İki müşteri 2025 net satışlarının ayrı ayrı en az %10'unu oluşturdu.
- [DVN](https://www.sec.gov/Archives/edgar/data/1090012/000119312526451216/dvn-20260930.htm):
  Coterra birleşmesi sonrası eski tek şirket mali yılıyla yeni birleşik pay tabanı aynı kapsam değil.
- [EOG](https://www.sec.gov/Archives/edgar/data/821189/000082118926000227/eog-20260930.htm):
  Encino satın alımı karşılaştırma dönemlerini etkiliyor; 2026 üçüncü çeyreğinde dağılım kesinleşti.

**Sıradaki iş:** otomatik risk kanıtı kapsamını tamamla ve yukarıdaki
hesap etiketleri için özgün dosya kanıtını bağla. Geçiş koşulunu
gevşetme; V1 ve 667 sembolü değiştirme.


## Prova sonrası SEC risk düzeltmesi (6 Aralık)

Yukarıdaki 9 bayraklı / 2 kanıt eksiği, değiştirilmeyen Actions çıktısıdır.
Sonraki özgün SEC incelemesiyle aynı 11 sayısal geçişin dağılımı **10 bayraklı /
1 risk kanıtı eksik** oldu. Bu Risk kaydı düzeltmesidir; fiyat taraması
veya üretim koşusu tekrarlanmadı ve eski puanlar değişmedi.

- **NBIX:** [30 Eylül 2026 10-Q, Not 3](https://www.sec.gov/Archives/edgar/data/914475/000091447526000054/nbix-20260930.htm#:~:text=percent%20of%20total%20gross%20product%20sales)
  üç müşterinin dokuz aylık brüt ürün satışlarının %36, %24 ve %29'unu
  (toplam %89) oluşturduğunu gösteriyor. Aynı dosyada Not 2, 18 Mayıs'ta
  tamamlanan Soleno alımını ve satın alma sonrası konsolidasyonu belgeliyor.
  FY2025 tabanı işlem öncesi; karşılaştırma puanı 79 korunur, otomatik kabul yok.
- **ISRG:** [30 Eylül 2026 10-Q, Bölüm I Madde 4](https://www.sec.gov/Archives/edgar/data/1035267/000103526726000071/isrg-20260930.htm#:~:text=were%20effective%20at%20the%20reasonable%20assurance%20level)
  yönetimin raporlama kontrolleri değerlendirmesi için olumlu kanıt sunuyor.
  Diğer risk başlıklarını kapatmaz.
- **Kod engeli:** Mevcut çalıştırıcı, iç kontroller, müşteri yoğunlaşması,
  tek seferlik kalemler ve birleşme/askı için doğrulanmış olumlu kanıt
  alıp kapıyı açamıyor. Her durum şirket, erişim numarası, dönem/yayım
  tarihi ve dosya bölümüyle bağlanmalı. Eksik durum açık kalmalı;
  bayrak ve çelişki otomatik geçmemeli. İlk doğrulama fiyat çağrısını
  tekrar etmeden test girdileriyle yapılabilir.
