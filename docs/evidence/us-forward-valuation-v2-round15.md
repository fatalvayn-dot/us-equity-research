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
