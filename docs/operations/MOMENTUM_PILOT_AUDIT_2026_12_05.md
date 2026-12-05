# Momentum pilotu zamanlama denetimi

4 Aralık koşusundaki 38 sonuç defterdeki ilk tahminlerine bağlandı. 35 yönlü tahminde 7 isabet, 28 hata, 3 çekimser. Ters yön varsayımı 28/35 verir, fakat bu hata kanıtı veya modeli tersine çevirme gerekçesi değildir. Aynı 35 satırda her zaman yukarı kıyası 26/35. Pencereler örtüşüyor; yalnız beş başlangıç tarihi var.

- **İşaret ve yön:** Kaydedilen 38 getiri ile sonuç etiketleri uyumlu. Tahmin kodu iki momentum değeri pozitifken yukarı, ikisi negatifken aşağı diyor. 35 tahminin özgün fiyat serisi arşivde olmadığından sinyalin hammadde seviyesinde yeniden üretimi doğrulanmadı.
- **Uygulanabilir giriş kusuru:** 38 tahminin fiilî yayın günü sinyal fiyatının gününden sonra. Eski değerlendirici yayın anını kullanmıyor, geçmişteki kapanışı giriş kabul edip daha sonraki çekimden tekrar alıyor. Sonuçlarda kesin bitiş seansı ve fiyat kaynağı bulunmuyor.
- **Düzeltmeler ve ileriye bakma:** yfinance çağrısında otomatik düzeltme kapalı ve hesap Close sütununu kullanıyor. Özgün 35 örnekte temettü ve bölünme düzeltmesi kanıtı yok. Sinyalin gelecekteki veriyi kullandığına ilişkin kanıt bulunmadı; uygulama anından önceki kapanışın kullanılması ise doğrulanmış kusur.
- **Düzeltme:** Canlı pilot artık düzeltilmiş ve zaman uyumlu fiyat verisi bağlanmadan eski yöntemle yeni matüre sonuç yayınlamıyor. Çevrimdışı eski karşılaştırma ve geçmiş defter aynen korunuyor. Yeni gölge değerlendirme işlevi ilk uygulanabilir kapanışı, işlem takvimi kaynaklı bitiş seansını ve aynı düzeltilmiş fiyat kaynağını gerektiriyor. Canlı fiyat ve takvim bağlantısı henüz doğrulanmadı.
- **Kabul:** Aynı 35 örneğin düzeltilmiş sonucu hesaplanmadı; eksik kanıtın yerine varsayım kullanılmadı. Momentum karar ağırlığı sıfır. Makro, haber ve büyük para katmanları da ayrı ayrı gölgede kalır. Kullanıcı kabul kapısı: en az 100 bağımsız matüre tahmin, %95 alt güven sınırının uygun rastgele tabanı aşması ve aynı dönemde pozitif SPY göreli ortalama getiri. Üç koşul da zorunlu.

[Özgün koşu](https://github.com/fatalvayn-dot/us-equity-research/blob/radar-ledger/runs/47308462718-1.json)
