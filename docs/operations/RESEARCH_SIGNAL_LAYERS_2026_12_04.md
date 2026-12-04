# Araştırma sinyal katmanı: v1

Makro, haber, momentum ve büyük yatırımcı hareketi birbirinden bağımsız
açılır. Katmanlar varsayılan olarak kapalı. Her etkin katman için pozitif
ağırlık verilir. Eksik, erişilemeyen, eskimiş, zamanından önceki veya
geçersiz kayıt kullanılmaz; geçerli sinyallerin ağırlıkları yeniden
ölçeklenir. Sıfır, yalnız kaynaklı ve geçerli kayıt varsa nötr değerdir.
Geçerli hiçbir sinyal yoksa bileşik değer yoktur. Kapsam ayrıca yazılır.

Deneme: `python -m scripts.research_signal_layers tek-kayit.json`.
Girdi alanları: `as_of`, `config`, `observations`. Günlük araştırma paketi
için `python scripts/adaptive_investment_assistant.py --signal-evidence sinyaller.json`.
Bu girdi `schema_version: 1`, `config` ve sembol anahtarlı `by_symbol`
alanlarını içerir. Sinyal bağlamı araştırma satırında ayrıdır; finansal
skoru, sıralamayı, katılım sonucunu veya emirleri değiştirmez.

Katman anahtarları `macro`, `news`, `momentum`, `large_money`. Her
etkin katmanda `enabled: true`, `weight`; gözlemde `status: "observed"`,
[-1,1] aralığında `score`, `observed_at`, `available_at`, `valid_until`
ve HTTPS `source_url` gerekir. SEC 13F için `available_at` açıklama
zamanıdır; rapor dönemi değildir.

Bu ilk adım bağlam birleştirme ve kanıt zamanını test eder. Ham makro,
haber ve 13F verisinden skor üreten canlı adaptör veya tahmin başarısı
doğrulanmadı. Mevcut üretim momentumu açılmadı.
