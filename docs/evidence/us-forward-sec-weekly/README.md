# Haftalık bağımsız SEC risk ölçümü (v2)

Bu iş yalnız `radar/valuation-v2-round15` hazırlık dalında çalışır. Geliştirme 12 Aralık 2026 TSİ gün sonuna kadar; sonrasında bu hat **ölçüm** yapar, tarayıcıyı değiştirmez. 8 Aralık gerçek kapanış kabulü sonrası ilk iş 1.500 → 3.000 → doğrulanabilir tüm ABD kapsamı. Bu iş geniş taramanın kapısı değildir; 28 Aralık kilidi ve V1/canlı defter değişmez.

1. Sürümü doğrulanmış puan ve sınıflandırma dosyalarını kullan. Bir ISO hafta için planı bir kez üret:
   `PYTHONPATH=src:. python -m scripts.us_forward_sec_weekly plan 2026-12-07 --cutoff 2026-12-07`.
   Puan arşivi ve sınıflandırma değişirse `--scores` ve `--classifications` ile aynı exact sürüme işaret et.
   Önceki araştırma kuyrukları ve haftalık planlar otomatik dışlanır; yeni bilinen tarama/inceleme listelerini CIK ve sembol içeren `rows` ile `--seen FILE ...` olarak açıkça ekle. Sonuçta 20 şirket yoksa mevcut haftayı eksik kaydet, eski şirketleri kullanma.
2. Tarayıcıyı **çalıştırmadan**, plandaki 20 şirketin 11 kontrolünü SEC dosyalarından elle sınıflandır. Tarayıcı sonuçlarına bakma. Her kararın gerekçesini, olumlu/olumsuz kararların SEC bağlantısını yaz. Veri veya kapsam eksikse `unknown`. Aynı haftanın dizininde `reference.json` (şema `sec-risk-weekly-reference-v1`; `week`, `risk_as_of`, `rows`; her satırda `issuer_id`, `symbol`, `checks`; her kontrolde `state`, `sources`, `note`) ve `reference.sha256` ekle. Plan, referans ve hash birlikte ayrı bir Git commit'inde kalıcı olmalı. Sonra etiketleri değiştirme.
3. **Sonraki** ayrı commit'te `docs/evidence/us-forward-sec-weekly/requests/2026-12-07.json` ekle:
   `{"schema":"sec-risk-weekly-request-v1","week":"2026-12-07","seal_commit":"<önceki 40 haneli SHA>"}`.
   Bu tek yeni dosya GitHub ölçüm işini tetikler. Worker plan ve referans baytlarının önceki commit/şimdiki commit ile aynı olduğunu ve SHA-256'yı SEC'e gitmeden önce doğrular. GitHub Actions sırrı günlüklerde yayımlanmaz. Tarayıcı yalnız CIK/sembol ve kesim tarihini alır; referans sonradan karşılaştırılır.
4. Exact iş/commit ve ZIP SHA'yı doğrula. `weekly-receipt.json` dosyasını değişiklik yapmadan ilgili hafta dizininde `receipt.json` olarak ayrı belge commit'inde sakla. Başarısız koşuyu kabul edilmiş makbuz olarak saklama; kayıt ve nedeni ayrı tut.
5. `weekly-cumulative.json` paydaları açık verir. Örneği bir kez say; kaçan, yakalanan, yanlış pozitif, referansı belirsiz ve tarayıcı sonucu belirsiz ayrı. Aynı tarayıcı sürümünün adetlerini biriktir; eski farklı sürümü aynı performans yüzdesine katma. %95 Wilson aralıkları kontrol bazında betimleyicidir, şirket içi bağımlılığı düzeltmez. Küçük örnekle doğruluk iddia etme. Round17 örneği artık görülmüş olduğu için yalnız tarihsel/regresyon kanıtıdır.

Geniş evrenin toplu ön puan adımında `--risk-info` kullan. Onaylanmış exact v2 SEC makbuzu varsa `--risk-receipt <dosya>` ile ekle; ikisi de hesaplanan skor, sıralama, güven ve otomatik tam puan kararını değiştirmez. Kaynağı olmayan, yanlış/tarihi uyuşmayan veya yedi günden eski kanıt **unknown**. Toplu tarama her şirket için yeniden SEC dosyası okumaz.
