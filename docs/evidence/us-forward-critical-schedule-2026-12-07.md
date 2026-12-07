## 7 Aralık 2026 — Kritik GitHub Actions slotları

- 09:10 TSİ hacim sondasının planlı koşusu görünmedi. Elle başlatılan [47769809486](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47769809486) ayrı olarak başarılıdır: 4 Aralık seansı, Alpaca SIP 666/667 (%99,85), TECH eksik, 14 HTTP 200, 401/403/429 sıfır, 9,219 saniye. Çıktı ZIP özeti GitHub digest'iyle eşleşti. Bu sonda, canlı kapanış kabulü değildir.
- TSİ: hacim sondası 09:10 / 14:10 / 17:40 (7 Aralık); örnek sonda gündüz 13:10 / 13:55 (6–7 Aralık), ilk kapanıştan önce 00:35 / 01:05 / 01:25 (8 Aralık); watchdog 06:00 / 06:25 / 07:05. Canlı kapanışın mevcut 02:00 / 02:30 / 03:30 / 04:30 / 05:30 slotları ve 08:00 elle tetikleme sınırı korunur.
- Sonda yedekleri, aynı pencere ve aynı seans için SPY dahil %90 kapsamı geçen doğrulanabilir çıktı varsa Alpaca'yı tekrar çağırmaz. Kanıt yoksa ilgili pencere içinde dener. Planlı prova geçerli kalıcı makbuzla atlanır ve canlı dalda yazmaz.
- Yeni kritik iş akışları için birincil saat, en az bir yedek ve son saatten önce kanıt kontrolü şarttır. Kalıcı kanıt varsa tam tarama tekrarlanmaz. GitHub gecikme/atlama ihtimali devam eder. V1 667 sembol, puan dosyası ve canlı defter değiştirilmedi.

