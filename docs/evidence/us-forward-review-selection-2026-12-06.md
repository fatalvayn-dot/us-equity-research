# 6 Aralık 2026: A/B inceleme ayrımı

**A = puan sırasındaki ilk 20 güçlü aday.** Çırak, 6 Aralık 13:18 TRT. Dondurulmuş 666 puanlı ihraççıdan 117 çok düşük güvenli kayıt sıralama dışında; kesin eleme sicili de CIK ile uygulanır. Azalan puan, aynı puanda mevcut raporun ters alfabetik sembol sırası. İlk 20'nin hepsi 100 **ön puan**; bağ kuralı bir üstünlük iddiası değildir. Tema veya sektör kotası yoktur.

**B = tema odaklı inceleme kuyruğu (ek kıyas).** Çırak, ilk kayıt 6 Aralık 08:51 TRT; ilk kamuya açık sınıflandırma izi [#277](https://github.com/fatalvayn-dot/us-equity-research/pull/277). Önceki Pass12 çalışması, 549 sıralanabilir kayıt içinde %70 yüzdelik puanın (64,285714) sıkı üstünü, en az %70 veri kapsamını ve orta/yüksek güveni aldı; MPWR/SEZL kontrol riskinden bekletildi, 66 aday kaldı. Kesin 20'ye daraltmanın bütün adımları kodlanmamış; eski çalışmada manuel öncelik görülüyor. Temanın o gün açık seçim filtresi olduğuna kanıt yok. Bugünkü B etiketi kullanım amacını tanımlar, eski seçimi geriye dönük yeniden yazmaz.

| Sektör | A | B |
|---|---:|---:|
| Teknoloji | 6 | 11 |
| Sağlık | 4 | 6 |
| Kamu hizmeti | 3 | 0 |
| Enerji | 2 | 0 |
| Malzeme | 2 | 0 |
| Sanayi | 2 | 0 |
| İletişim | 1 | 2 |
| Finansal hizmet | 0 | 1 |
| Belgeli tema | **14/20 (%70)** | **20/20 (%100)** |

A: ZM, WEC, RIGL, REGN, RDDT, PLTR, PEG, NVDA, NBIX, MU, MPWR, MLI, ISRG, INCY, FSLR, ES, EOG, DVN, CRDO, CF.  
B: ALAB, CRDO, MU, NBIX, PLTR, RDDT, HRMY, META, SNDK, UTHR, AVGO, WDC, APH, BMRN, EVTC, EXEL, INTU, KLAC, STX, VRTX.  
Kesişim 5; daha önceki 5 doğrulanmış tam puanın 4'ü A'da (PLTR, NBIX, MU, CRDO). ALAB yalnız B'de. RDDT her iki listede, ilk raporda tamamlanmamıştı.

Tam değerlendirme ve karar girdisi önce A'dan. MPWR risk bekletmesine rağmen puan sıralamasında kalır; bu yatırım uygunluğu vermez. B-only kayıt kapanış karar girdisine kabul edilmez. Aylık kohortlar yine bütün puanlı evrenden, önceki güven ve bağımsızlık kuralları ile hesaplanır. B'nin ayrı aynı tarihli eşit ağırlık net getiri/SPY kıyası, ancak geçerli kohort ve vade fiyatı varsa raporlanır; B ne karar ne başarı eşiği üretir.

Makinece yeniden üretim: `PYTHONPATH=.:src python -m scripts.report_us_review_selection --legacy-v1 --selected-at 2026-12-06T10:18:44Z`. Puan dosyası ve 667 sembollük kapanış hedefi değişmedi.
