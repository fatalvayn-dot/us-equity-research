# CAD/USD araştırma FX v2: fx_flow_average / fx_balance_period_end

CNI, CP ve ENB için 31 Aralık 2025 dönem sonu bilanço tutarları Bank of Canada'nın C$1,3706 dönem sonu kuru ile, 2025 yıllık gelir/nakit akışı tutarları ise aynı kurumun 1 Ocak–31 Aralık 2025 ortalaması C$1,3978 ile analitik USD görünümüne çevrildi. Her tutar orijinal CAD değerini, dönemi, SEC bağlantısını, yöntemi, kullanılan kuru ve kur kaynağını taşır. Bunlar ihraççının raporladığı USD tutarlar, muhasebe amaçlı yeniden çevrim veya kesin yatırım sonucu değildir. Kaynak tablonun yuvarlama hassasiyeti değişmez.

| Sembol | Ana yıllık form | CAD bazında 2025/2024 toplam gelir değişimi |
| --- | --- | ---: |
| CNI | 40-F, denetimli tablo SEC 6-K ekinde | +%1,51 |
| CP | 10-K | +%3,66 |
| ENB | 10-K | +%21,92 |

Cari oran, yükümlülük/varlık, faaliyet kâr marjı, faaliyet nakit akışı marjı ve büyüme, orijinal CAD ile hesaplandı. Büyümeye iki ayrı yıla ait farklı FX oranları karıştırılmaz. Toplam gelir, sözleşme geliri alt kalemiyle değiştirilemez. Güncel puan ve güçlü aday listesi bu kanıt çalışmasıyla değişmedi.

**USD kote fiyat / CAD kârı:** Hisse kotasyonu anındaki gerçek CAD/USD spot gerekir. [Hisse NBBO alış/satış](https://massive.com/docs/rest/stocks/trades-quotes/quotes) ve [USD/CAD tick alış/satış](https://massive.com/docs/rest/forex/quotes/quotes) ham kanıtı aynı değerlendirme anına bağlanır. UTC zaman damgası zorunludur. Spot, hissenin kotasyonundan sonra olamaz; en çok beş dakika önce olabilir. İki alış/satış orta noktası kullanılır. USD hisse orta fiyatı bu spotla CAD’ye çevrilip önceden yayımlanmış yıllık seyreltilmiş CAD hisse başına kazanca bölünür. Yayım saati doğrulanmadığı durumda aynı günkü kâr kullanılmaz. Bank of Canada günlük ortalaması veya herhangi bir gün/ortalama/bilanço kuru gerçek spot yerine kullanılamaz. Güvenilir ham spot kaynağı canlı akışa bağlı olmadığı için güncel F/K üretilmedi. Yalnız kabul ve red koşulları test edildi.

[Yeni alan düzeyinde kanıt](us-cad-research-fx-v2-2026-12-05.json) önceki FX analitik alanlarını geçersiz kılar. [Önceki 15 satırlık kanıt](us-15-annual-reporting-currency-fx-2026-12-05.json) arşiv olarak korunur; FERG ve kalan 11 kayıt değişmedi.
