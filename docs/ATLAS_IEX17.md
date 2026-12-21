# IEX araştırma kapsamı

PYTHONPATH=src python -B -m scripts.atlas_rehearsal --iex-coverage

Yalnız bellek içi temsili verilerle çalışır. Eğitim 17 makbuzuna kaynak adı ve sayaçların özeti girer. Gerçek yetki veya kapsam referansı üretilmez. SIP yolu ve model seçimi kapalıdır. Altı başlangıç şirketi ve ayrı SPY kıyası kullanılır. RE ve EG tek şirket olarak izlenir. INFO yerine başka şirket alınmaz. 38 kararın sonucu belirsiz kalır. Eksik nedenleri kesişebilir.

[Önceki tarih kontrolü](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50620298635) yalnız seans varlığını doğrular. Aynı çağrıyı yinelemeyin. 2022 ve 2023 ilk pencerelerinin 21 seanslık getirisi için önceki yılın son seansı gerekir. Kilidi genişletmeden ilk pencereler eksik kalır. Ayrı yetkili bir kapsam genişlemesinde yalnız 31 Aralık 2021 ve 30 Aralık 2022 seanslarının kimlik, olay ve SPY kanıtını denetleyin. Tarihler karar veya etiket olarak eklenmez. Şimdiki adaptör bu ek tarihleri talep etmez. Sonraki kontrol gerçek zamanlı gözlem, mali sürüm, seans kimliği, temettü, bölünme ve çıkış belgeleridir. Gerçek olay veya ilk gözlem saatleri türetilmez.

## Çevrimdışı sözleşmeler

- [Massive günlük bar](https://massive.com/docs/rest/stocks/aggregates/custom-bars) için adjusted=false ve New York seans başlangıcının milisaniye damgası gerekir. [Bölünme](https://massive.com/docs/rest/stocks/corporate-actions/splits) ve [temettü](https://massive.com/docs/rest/stocks/corporate-actions/dividends) tarihleri ayrı ipuçlarıdır.
- [Tiingo EOD](https://www.tiingo.com/documentation/end-of-day) tek sembol isteğinde UTC tarih etiketi ve düzeltilmemiş alanlar kullanılır. divCash ve splitFactor ikinci kez uygulanmaz.
- Gün etiketi, kaynağın yayım zamanı, yerel gözlem ve çıkış teslimi birbirinin yerine kullanılamaz. Tamlık için bağımsız zaman kanıtı gerekir. İzin ve taşıma bağlanmamıştır. Alternatifler arasında otomatik geçiş yoktur. Kapsam sayaçları işlem ve model başarısı ölçmez.
