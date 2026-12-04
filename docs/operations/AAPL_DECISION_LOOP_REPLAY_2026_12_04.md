# AAPL karar döngüsü: tek örnekle geçmiş veri doğrulaması

**Teknik akış geçti, yön sinyali yanıldı.** Tarama tekrar çalıştırılmadı.
İncelenen proje kayıtlarında hem önceden kaydedildiği hem de vadesi ve
gerçekleşmesi doğrulanabilen geçmiş karar bulunmadı. Bu kayıt, 2024'te
yazılmış gerçek bir tahmin değil; 4 Aralık 2026 tarihli, sonradan yapılmış
tarihsel yeniden kurulumdur.

- AAPL ve SPY için Yahoo Chart günlük USD kapanışları kullanıldı (2 Ocak–4 Mart 2024).
  Kural: 22 bar sağlandıktan sonraki ilk yönlü AAPL sinyali; sonuç veya
  kıyas performansı tarih seçiminde kullanılmaz. Bara kadar kesilen fiyatla
  kararın değişmediği ayrıca kontrol edildi. Bunlar bugün erişilen geçmiş
  fiyatlar; kaynağın 2024'te saklanmış orijinal yayını değil.
- **6 Şubat:** 5/20 seans momentumu sırasıyla +%0,67 / +%2,02; yukarı yön.
  Deftere düşük güvenle, alım değil araştırma adayı olarak işlendi. Katılımı
  belirsiz kayıt için AL denemesi reddedildi.
- **13 Şubat, beşinci seans:** AAPL 189,30 → 185,04 USD (**−%2,25**),
  SPY 493,98 → 494,08 USD (**+%0,02**). Hem mutlak yön hem SPY'ye göre
  sınanan araştırma tezi yanıldı (**−2,27 yüzde puan**).
- [ECB referans kurları](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip)
  ile brüt EUR fiyat değişimi: AAPL **−%2,70**, SPY **−%0,44**; fark
  **−2,26 yüzde puan**. Bu hesap işlem getirisi değildir; temettü, komisyon,
  vergi, alış-satış farkı ve gerçekleşebilir işlem fiyatı dahil değildir.
- Karar → vade gözlemi → hata incelemesi zinciri doğrulandı. Tek örnekten
  kök neden veya başarı oranı çıkarılmadı. Bu örnek otomatik öğrenmeyi,
  üretim ağırlığı değişikliğini veya canlı yatırım üstünlüğünü doğrulamaz.

Kanıt: [çıktı ve kaynak SHA-256 değerleri](../evidence/aapl-decision-loop-replay-v1-2026-12-04.json).
Ham sağlayıcı yanıtları depoya konmadı. ECB dar API zaman aşımından
sonra resmi ZIP arşivi kullanıldı. Kur verisi referanstır, işlem kuru değildir.
Mevcut 5 günlük momentum tabanı üretimde kapalı kalır. Tek sonraki iş:
ileri tarihte ölçülecek araştırma kararını ayrı kayıt olarak dondurup
vadesindeki gözlemle aynı zinciri sınamak.

## Tekrar çalıştırma

Kanıt JSON'undaki kaynak URL'lerini kullanarak ham dosyaları depo dışında
kaydet; varsa SHA-256 farkını sağlayıcı sürüm farkı olarak incele.
Sonra proje kökünde:

```sh
PYTHONPATH=src:. python -m scripts.aapl_decision_loop_replay \
  /tmp/aapl.json /tmp/spy.json --ecb /tmp/ecb-history.zip
PYTHONPATH=src:. python -m unittest discover -s tests -p test_aapl_decision_loop_replay.py
```

28 odaklı test geçti: yeni akış 4, tavsiye defteri 13, karar defteri 7,
geçmiş momentum tabanı 4. GitHub test sonucu PR üzerinden ayrıca izlenir.
