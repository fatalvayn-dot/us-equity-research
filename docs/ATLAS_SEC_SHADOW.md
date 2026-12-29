> **Güncel yönetişim:** Bu belge SEC gölge gözlem prototipinin dar kapsamını açıklar. Bu modülün canlı kabulü diğer bağımsız Atlas modüllerini durdurmaz. Genel geliştirme, veri bütünlüğü ve kabul kuralları [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) içindedir. Sentetik/yerel gözlem, gerçek yayın zamanı veya canlı kaynak erişimi kanıtı değildir.

# SEC gözlem provası

Varsayılan kapalıdır. Yalnız izole ve kalıcı özel kullanıcı dizininde ATLAS_SEC_SHADOW=1 ile etkinleştirilir. Kapatmak için değişkeni kaldırın. İş akışı bu ayarı yapmaz. Dizin geçici ise koşular arası ilk gözlem kanıtlanamaz. ~/.atlas-sec-shadow/observations.sqlite özel kalır ve rapora veya artifact paketine girmez.

atlas_pilot → atlas_sector.enrich → observe, mevcut Companyfacts yanıtını tekrar kullanır. Ek istek yoktur. Sadece sektör ve pay teyidini geçen, tarama kartında aynı yıllık belgesi görülen kayıtları işler. Karttaki üç bildirim sınırı nedeniyle diğer kayıtlar eksik kalabilir. İlk gözlem bu dört alanın yerel doğrulanma anıdır. SEC yayım zamanı veya geçmiş karar girdisi olarak kullanılamaz. SQL anahtarı CIK ve accession, içerik özeti aynı belge için değişirse önceki kayıt korunur. Yalnız ihraççı toplamları incelenir. Pay sınıfı ve hisse başı veriler için ayrı kanıt gerekir.

Tarihsel pinned ve gölge okuyucu exact_fields kullanır. Dönem başlangıcı dışarıdan doğrulanmış olmalıdır. Çeyrek ve birikimli dönemler birbirinin yerine kullanılmaz. Özkaynak sadece tanısal eşlemede bulunur. Eğitim ve puanlama bu tablodan okuma yapmaz.

Ağsız denetim için PYTHONPATH=src python -m unittest tests.test_atlas_sec_shadow tests.test_iex6_parity tests.test_iex6_observation
