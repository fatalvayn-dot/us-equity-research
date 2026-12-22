# IEX araştırma kapsamı

PYTHONPATH=src python -B -m scripts.atlas_rehearsal --iex-coverage

Yalnız bellek içi temsili verilerle çalışır. Eğitim 17 makbuzuna kaynak adı ve sayaçların özeti girer. Gerçek yetki veya kapsam referansı üretilmez. SIP yolu ve model seçimi kapalıdır. Altı başlangıç şirketi ve ayrı SPY kıyası kullanılır. RE ve EG tek şirket olarak izlenir. INFO yerine başka şirket alınmaz. 38 kararın sonucu belirsiz kalır. Eksik nedenleri kesişebilir.

[Önceki tarih kontrolü](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50620298635) yalnız seans varlığını doğrular. Aynı çağrıyı yinelemeyin. 2022 ve 2023 ilk pencerelerinin 21 seanslık getirisi için önceki yılın son seansı gerekir. Kilidi genişletmeden ilk pencereler eksik kalır. Ayrı yetkili bir kapsam genişlemesinde yalnız 31 Aralık 2021 ve 30 Aralık 2022 seanslarının kimlik, olay ve SPY kanıtını denetleyin. Tarihler karar veya etiket olarak eklenmez. Şimdiki adaptör bu ek tarihleri talep etmez. Sonraki kontrol gerçek zamanlı gözlem, mali sürüm, seans kimliği, temettü, bölünme ve çıkış belgeleridir. Gerçek olay veya ilk gözlem saatleri türetilmez.

## Çevrimdışı sözleşmeler

- [Massive günlük bar](https://massive.com/docs/rest/stocks/aggregates/custom-bars) için adjusted=false ve New York seans başlangıcının milisaniye damgası gerekir. [Bölünme](https://massive.com/docs/rest/stocks/corporate-actions/splits) ve [temettü](https://massive.com/docs/rest/stocks/corporate-actions/dividends) tarihleri ayrı ipuçlarıdır.
- [Tiingo EOD](https://www.tiingo.com/documentation/end-of-day) tek sembol isteğinde UTC tarih etiketi ve düzeltilmemiş alanlar kullanılır. divCash ve splitFactor ikinci kez uygulanmaz.
- Gün etiketi, kaynağın yayım zamanı, yerel gözlem ve çıkış teslimi birbirinin yerine kullanılamaz. Tamlık için bağımsız zaman kanıtı gerekir. İzin ve taşıma bağlanmamıştır. Alternatifler arasında otomatik geçiş yoktur. Kapsam sayaçları işlem ve model başarısı ölçmez.


## Ücretsiz GMH maliyet ve zaman provası

`PYTHONPATH=src python -B -m scripts.atlas_rehearsal --gmh-plan`

Bu komut ağ kullanmaz. 25 hayali şirket ve SPY için iki farklı kapanışın
üstverisini bir temsili günde sınar. Tek bir SEC alanının sürümünü kontrol eder.
Şirket sayısı bütçe varsayımıdır. Bugünün 25 şirketini geçmişe taşımaz.
Eğitim 17 ve IEX hattını açmaz.

22 Aralık 2026 tarihli destek teyidine göre ücretsiz ABD verisi de kişisel
özel araştırma, ML ve geçmiş test kapsamında, ek borsa ücreti gerekmiyor.
[Koşullar](https://getmarkethistory.com/docs/terms) ve [ABD kapsamı](https://getmarkethistory.com/docs/guides/historical-stock-market-data/)
ayrıca kontrol edildi. Bu teyit hesabın oturumuna, saklama ortamına veya
her çıkmış şirketin eksiksiz geçmişine kanıt oluşturmaz. Anahtarsız tarih
sorgusu yalnız son iki yılı kapsar, istekler arasında en az 30 saniye gerekir.
Ocak 2016'dan başlayan erişim için Google veya GitHub ile ücretsiz giriş,
özel çalıştırıcı ile hesap bağının doğrulanması ve ücretsiz bakiye kontrolü
gerekir. Sır sohbete, koda veya çıktıya girmez.

### 25 + SPY rezervi

[Limitler](https://getmarkethistory.com/docs/limits) her sayfayı ayrı ayrı
100'e yuvarlar. 2022–23 takvimindeki 501 oturum için tek günlük seri
26 × 600 = 15.600 bar. Takvimdeki son kapanışın verisi karar kilidinden
sonra gelir. 501 bir maliyet üst sınırıdır, öğrenme örnek sayısı değildir.
[Olaylar](https://getmarkethistory.com/docs/corporate-actions/) için her sembole
bir sayfa, limit 1.000, boş sayfa ücretsiz, ilk satın alma öncesi dolu sayfa
en az 1.000. Toplam 41.600. [Resmî kapanış](https://getmarkethistory.com/docs/auction-close/)
istenirse ayrıca temkinli olarak sembol başına en az 1.000 ayır, 67.600.
Gerçek yanıt başlıkları belirleyicidir. İkinci ham veya düzeltilmiş seri
bütçeye dahil değildir. 2016–23 için sembol başına 2.100 satır rezervinde
tek sayfa varsayımıyla günlük seri ve olaylar 80.600, resmî seri de eklenirse
135.200. Tamlık ve sonraki sayfa ayrıca sınanır.

Bakiye, anahtar sınırı ve yenileme tarihini önce denetle. Sadece ücretsiz
kotayla çalış. 402'de dur, 429'da Retry-After süresinden önce deneme.
En çok iki eşzamanlı sorgu, gerçek limit başlıklarına göre olaylar üç birim.
Ücretli sorgu hızını varsayma. Cursor, tablo sürümü değişikliği veya ilave
sembolde yeniden bütçele. Her gün 26 dolu olay sayfası istemek aylık sınırı
aşar. İlk yükten sonra ücretsiz corrections logunu kontrol et, olaylar için
yetkili eksiksizlik kanıtı yoksa etkilenen kararları beklet. Boş sayfa tek
başına olay yokluğu kanıtı değildir. Ham veri yalnız bellekte.

### Zaman ve kaynak

Günlük bar yaklaşık ertesi gün 12.00 UTC, müzayede daha sonra yayımlanır.
Beklenen saat bir gözlem değildir. Karar, kaynak ve ilk görülme makbuzundan
kesin sonra olmalı. Giriş zamanı geçmişse eski kararı doldurma. 1d ile
auction-close ayrı tutulur. Eksik resmî kayda günlük kapanış yazılmaz.
Ham seride olaylar bir kez uygulanır. Sonradan hesaplanan adjust=all
geriye taşınmaz. SEC kabulü tek başına yeterli değildir. Yalnız o anda kamuya
açıldığı kanıtlanan sürüm seçilir. Değişmiş, geriye doldurulmuş veya
kimliği çözülemeyen satırda bekle. 2024–25 kapalıdır.

Twelve Data Basic için 22 Aralık teyidi özel bulutta iç kullanımı ve bir
defalık geçmiş testi içeriyor. Tekrarlı test kapalı, bu prova yalnız kapsam
kontrolüdür. New York'ta ertesi gece yarısından sonra fiilen gözlenen veri
önceki kapanışa yazılmaz. Çıkış, olay ve model saklama kanıtı halen eksik.
