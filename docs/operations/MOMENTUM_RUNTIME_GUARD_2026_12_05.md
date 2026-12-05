# Momentum çalışma zamanı koruması

Eski `market_radar_pilot.evaluate()` çağrısı artık açık hata verir.
Pilotta ham kapanışla, test kipiyle veya eksik veriyle eski sonuca
dönüş yok. Yayımdan önceki ya da yayım anındaki giriş reddedilir.
Bundan sonraki ilk takvim kapanışı giriş, ufuk sonundaki seans çıkıştır.
Kapanmamış seansın fiyatı sonuca giremez. Kanıt paketi çıkış kapanışı
sonrasında erişilmiş olmalıdır. Önceki sonuç arşivleri değişmedi.

İsteğe bağlı `--adjusted-evidence` dosyası, sembol anahtarına göre
`symbol`, saat dilimli `available_at`, `sessions` ve `bars` içerir.
Takvim satırlarında tarih ve saat dilimli `close_at`; fiyat satırlarında
`date`, `close`, `currency`, `source_url`, `source_sha256` ve
`adjustment: splits_and_dividends` gerekir. Aynı sağlayıcı sürümü şarttır.
Girdi sağlayıcıdan doğrulanmış takvim ve fiyat olmalı; biçim kontrolü
kanıtın özgünlüğünü tek başına kanıtlamaz. Pilot böyle bir paketi
kendiliğinden üretmez. Kaynak yoksa sonuç bekler.

Yeni sonuçlar yalnız `evaluated_shadow_only` olarak işaretlenir, eski
isabet defterine eklenmez ve karar ağırlığı %0 kalır. AAPL geçmiş
tanılaması, yayınlanmış karar olmayan tarihsel bir karşılaştırmadır ve
canlı sonuç yolu değildir. Çevrimdışı regresyonlar gerçek veri paketi,
yeni olgunlaşma veya performans kanıtı değildir.
