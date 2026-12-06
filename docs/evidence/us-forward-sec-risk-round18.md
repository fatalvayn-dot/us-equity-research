# Tur 18: SEC risk kapsamı, son bağlam düzeltmeleri ve sabit takvim

Yalnız [v2 hazırlık taslağı #295](https://github.com/fatalvayn-dot/us-equity-research/pull/295).
Ana dal, V1 dosyası, 667 sembol, canlı defter, karar ağırlıkları ve emirler değişmedi.

## Kural

- Belge, etiket, dönem, sektör kapsamı veya uygun karşılaştırma yoksa **bilinmiyor**. Eksik SEC belgesi veya yalnız Part III’ü tamamlayan 10-K/A, orijinal 10-K yerine geçmez. SEC taraması ayrıca borsanın tam askı geçmişinin yerine geçmez.
- Okunabilir dosyada gerçekten ilgili iç kontrol cümlesi var ama anlamı güvenle çıkarılamıyorsa kısa ham alıntı ve SEC kaynağıyla **insan incelemesi**. Bu, belge veya cümle bulunmamasından ayrı kayıt. Kritik insan incelemesi beklerken aday için otomatik risk onayı yok.
- FY24/Y2024 gibi tarihsel karşılaştırmalar ve “olursa/olabilir” cümleleri doğrulanmış cari sorun değildir. Cümle içi makul güvence/etkin tasarım/işleyiş gibi nitelemeler olumlu hükmü yok saydırmaz. Satış kanalı toplamı veya alacak payı tek müşteri satış payı değildir.
- Geniş taramada risk notu yalnız **bilgi** alanıdır. Hatalı, eski veya eksik risk makbuzu toplu puanlamayı durdurmaz; yalnız risk kapsamı bilinmiyor olur. Geçerli önceki kesin eleme politikası ayrıdır. Hiçbir risk notu puanı/rütbeyi, otomatik tam puanı veya emir sonucunu değiştirmez.

## Takvim ve bağımsız ölçüm

- 8 Aralık gerçek kapanış kabulü **kanıtlanınca** ilk iş SEC/Alpaca kimlik doğrulaması ve CompanyFacts toplu ön puan: 1.500 → 3.000 → doğrulanmış tüm ABD. Önceden başlamadı; risk incelemesi bu işi bekletmez.
- Risk tarayıcısı geliştirmesi **12 Aralık TSİ gün sonuna kadar**. Sonrasında yeni geliştirme değil, yalnız haftalık ölçüm. V2 dondurma **28 Aralık** olarak kalır.
- [Haftalık doğrulama akışı](us-forward-sec-weekly/README.md): daha önce görülmemiş ve sektörleri dağınık 20 puanlı şirket. Elle SEC referansı ve SHA-256 taramadan önce ayrı Git commit’inde; tarayıcının da test öncesi sürümü sabit. Aynı CIK yeniden sayılmaz. Birikimli pozitif sayısı, kaçış, yanlış pozitif ve belirsiz paydaları ile %95 Wilson güven aralıkları tarayıcı sürümüne göre ayrı. Aralıklar şirket içi bağımlılığı hesaba katmaz; küçük örnek genel doğruluk kanıtı değildir.
- Yerel seçim provası **20 farklı CIK, 10 sektör** verdi. Ayrı sentetik Git provası referansın önceki commit’ten geldiğini sınadı. Bu turdaki bilinen vakaların gerçek SEC tekrarı **bağımsız yeni örnek değildir**. İlk yeni paket 12 Aralık için planlandı; henüz sonucu yok.

## Gerçek SEC dosyalarıyla regresyon: 11/11

[GitHub koşusu 47717314316](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47717314316) · [Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47717314316/artifacts/16015453795) ·
SHA-256 `8fe105c748bb6ad043790bb810e13f910fb28f8d4d6ca5d5fda52a94129251b1`.
Tarayıcı commit’i `368aa059e5855199dbf3c501ce8e9c646fa7a050`. Bunlar 9 bilinen şirket üzerinde 11 hedefli kontrol, yeni bağımsız performans ölçümü değil.

| Vaka | Doğrulanan sonuç |
|---|---|
| PLTR / DVN | Nitelemeli Madde 4 cümleleri etkin iç kontrol beyanı olarak okundu. DVN orijinal 10-K + güncel kapsamla süreklilik kontrolü de geçti. |
| SBET / RVMD | SBET eski denetçi görüşündeki FY24 şüpheyi FY25’te cari saymadı. RVMD geleceğe yönelik koşullu risk cümlesi cari zayıflık olmadı. |
| ZS | Kanal oranı ve 13% alacak payı, tek müşteri satış yoğunlaşması olmadı. |
| ASTS | [9 aylık SEC 10-Q](https://www.sec.gov/Archives/edgar/data/1780312/000119312526453759/asts-20260930.htm): BB7 uydu zararının aynı dönem konsolide net zarara oranı %17,46. Exact XBRL etiketi/aksesyonu ile bilgi bayrağı, genel etiket ikamesi yok. |
| EXP | [2026 mali yılı SEC 10-K](https://www.sec.gov/Archives/edgar/data/918646/000119312526230979/exp-20260331.htm): kaynaklı CAPEX 416,742 milyon USD / 195,281 milyon USD; **%113,40** artış. Karşılaştırma yoksa bilinmiyor; bu vakada artık gerçek veri var. |
| ALAB / NVDA | ALAB giderilmiş zayıflıkla bekletilmedi. NVDA’nın güncel iç kontrol zayıflığı ve geç bildirim kritik kaldı. |

İlk gerçek tekrar SBET tarihsel karşılaştırmasını doğru ayıramadığı için 10/11'de kaldı; sonraki exact koşu 11/11 geçti. İki koşu bağımsız yeni şirket gibi sayılmaz.

## A-v2 sonuçları

[A listesi koşusu 47717314217](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47717314217) · [Kanıt ZIP](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47717314217/artifacts/16015432642) · SHA-256 `b1b932a65ae08c702ebee6b8c16aaf1c6051ed54a8f5c5b0326a39915ed2ed49`.
SEC kimlik kapsamı 20/20; eski sayısal makbuz kullanıldı, fiyatlar yeniden istenmedi.

- 9 otomatik tam puan, 8’i bilgi bayraklı. PLTR 77 otomatik kapıya döndü; DVN’nin olumlu kontrol beyanı doğrulandı fakat sayısal engeli sürüyor.
- 2 kritik bayraklı (MPWR, NVDA), 1 kritik kanıt eksiği (AUPH süreklilik kontrolü), 0 ayrıştırıcı kaynaklı insan incelemesi. Herhangi bir kanıt eksiği 18; model engeli 4. Sayılar kesişir.
- Bu skorlar AL etiketi değildir. Haftalık bağımsız ölçüm ve canlı kapanış kabulü ayrı.

İlgili yerel regresyon ve entegrasyon paketi: 121 test geçti. Geniş puanlama, risk makbuzu yoksa veya hatalıysa da sayısal sonucu yazar.
