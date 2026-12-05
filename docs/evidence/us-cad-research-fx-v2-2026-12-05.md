# CAD/USD araştırma FX v2: fx_flow_average / fx_balance_period_end

CNI, CP ve ENB için 31 Aralık 2025 dönem sonu bilanço tutarları Bank of Canada'nın C$1,3706 dönem sonu kuru ile, 2025 yıllık gelir/nakit akışı tutarları ise aynı kurumun 1 Ocak–31 Aralık 2025 ortalaması C$1,3978 ile analitik USD görünümüne çevrildi. Her tutar orijinal CAD değerini, dönemi, SEC bağlantısını, yöntemi, kullanılan kuru ve kur kaynağını taşır. Bunlar ihraççının raporladığı USD tutarlar, muhasebe amaçlı yeniden çevrim veya kesin yatırım sonucu değildir. Kaynak tablonun yuvarlama hassasiyeti değişmez.

| Sembol | Ana yıllık form | CAD bazında 2025/2024 toplam gelir değişimi |
| --- | --- | ---: |
| CNI | 40-F, denetimli tablo SEC 6-K ekinde | +%1,51 |
| CP | 10-K | +%3,66 |
| ENB | 10-K | +%21,92 |

Cari oran, yükümlülük/varlık, faaliyet kâr marjı, faaliyet nakit akışı marjı ve büyüme, orijinal CAD ile hesaplandı. Büyümeye iki ayrı yıla ait farklı FX oranları karıştırılmaz. Toplam gelir, sözleşme geliri alt kalemiyle değiştirilemez. Güncel puan ve güçlü aday listesi bu kanıt çalışmasıyla değişmedi.

**USD kote fiyat / CAD kârı:** USD kapanış fiyatını önce fiyat gününün aynı tarihli resmi Bank of Canada günlük göstergesiyle CAD'ye çevirip, en geç önceki takvim gününde yayımlanmış aynı hissenin CAD cinsi yıllık seyreltilmiş hisse başına kazancına bölün. Bu gösterge, eşzamanlı/bire bir uygulanabilir döviz kotasyonu değil. Yayım saati ayrıca belgelenmediği için fiyatla aynı gün yayımlanan kâr kullanılmaz. Yıllık ortalama, bilanço kuru ve önceki gün kuruna otomatik geçiş yok. Doğrulanmış aynı gün kapanış/kuru ile yayımlanmış kâr, bu kanıt çalışmasında üçü için birlikte bağlanmadı; güncel F/K üretilmedi. Bu kapı ve karışık kurun büyümeye girmemesi test edildi. Yardımcı henüz canlı fiyat sağlayıcısına bağlanmadı.

[Yeni alan düzeyinde kanıt](us-cad-research-fx-v2-2026-12-05.json) önceki FX analitik alanlarını geçersiz kılar. [Önceki 15 satırlık kanıt](us-15-annual-reporting-currency-fx-2026-12-05.json) arşiv olarak korunur; FERG ve kalan 11 kayıt değişmedi.
