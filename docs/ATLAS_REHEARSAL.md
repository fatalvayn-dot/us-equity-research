> **Güncel yönetişim:** Bu belge yalnız varsayılan kapalı SIP/Fiscal çevrimdışı prova sözleşmesidir. Prova koşulları başka modüllerin geliştirme veya teknik kabulünü bloke etmez. Genel çalışma ve kabul politikası [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) içindedir. Gerçek veri, yetki veya sağlayıcı erişimi bu belgedeki sentetik testlerle kanıtlanmış sayılmaz.

# ATLAS • Ayrı izin provası

PYTHONPATH=src python -B -m scripts.atlas_rehearsal

Standart kitaplık ile Eğitim 17 reddi, 5 seans, 20 olgun etiket, 20 SPY eşleşmesi, Fiscal v2 teslimi ve tekrar sınanır. scikit-learn mevcutsa aynı komuta --fit-fixture eklemek Eğitim 13 lojistik regresyon ve sınırlı ağaç provasını, yön ve 21 seans momentumu kıyasını da çalıştırır. Girdiler sentetik. Sonuçlar model seçmez. Kapanış kararında son girdi önceki seansa aittir. İlk gözlem seans kapanışından 15 dakikadan fazla sonra ve karar kesiminden kesin önce olmalıdır. 16 dakika yalnız temsili gözlem zamanıdır. Giriş sonraki seanstadır. 2024 ve 2025 kapalıdır. Eğitim 17 önceki manifest özetlerini denetler, geçici SQLite kullanır. Bu özetler gerçek kapsam belgesi değildir.

PYTHONPATH=src python -B -m unittest tests.test_atlas_access tests.test_atlas_rehearsal tests.test_atlas_cutoff

Fiscal zarfı ayrı bellek içi araştırma kutusuna gider. Örnek makbuz kendi içinde üretilir, bağımsız gerçek teslim kanıtı oluşturmaz. Fed veya SEC kanalı yoktur. Dış istemci, kimlik bilgisi, gerçek yetki, otomatik yayım veya canlıya geçiş anahtarı bulunmaz.

## Özel ortamda devreye alma

1. scripts.atlas_rehearsal.access içindeki REVIEWED varsayılan olarak boştur. Yetkili özel süreç, inceleme sonrası her kanal ve anonim hesap özeti için yalnız onaylı Grant parmak izini güvenilir yerel kaynaktan sağlar. Makbuz kapsamı PURPOSE ile birebir eşleşir. Başlangıç dahil, bitiş hariç ve zaman dilimi zorunludur. İstekten veya makbuzun kendisinden onay listesi oluşturulmaz. Parmak izi tek başına imza doğrulamaz.
2. Yetkili süreç factory(channel, account_ref) içinde yalnız eşlenmiş mevcut istemciyi geç yükler. SIP için sip_coverage(account, grant, factory, sessions=..., symbols=...) önceden kilitlenmiş, kesintisiz tarih ve SPY dahil sembol demetlerini alır. daily_dates yalnız sembol ve seans çiftleri döndürür. Kapsam tamamlanınca bile Eğitim 17 seçim reddi sürer.
3. Fiscal için prepare_fiscal(account, grant, factory, stream=..., registry=..., day=...) çağrısında news_frame() bellekte tek haber içeren JSON dizisini verir. project metin alanlarını ayıklar. Makale adresi olmayan veya sorgulu bağlantılar UNSOURCED olarak kalır. Kontrol mesajları ve çoklu paketler tek makale girişinde reddedilir. Akış geçmişi oturum boyunca korunur. Özel depo packet özetini teslim anında bağımsız kaydeder. confirm_fiscal(account, grant, packet, inbox=...) her seferinde yetkili depodan yeniden okur. PRIVATE_READERS boş olduğunda teslim yasaktır. Yalnız bağımsız depo kimliği, özel erişim, değişmez ilk sürüm, saklama süresi ve sunucu zamanı doğrulanan okuyucu bağlanabilir. Okuyucu hesap ve özet ile asıl kaydı açmalı, içeriği yeniden özetlemeli ve sunucudan doğruladığı Deposit bilgisini döndürmelidir. Yerel saat ve haber istemcisinin beyanı kabul edilmez. Herkese açık depodaki 30 günlük atlas-us paketi bu iş için uygun değildir. Testteki sahte okuyucu gerçek depolama kanıtı sağlamaz.
4. Geri alma için ilgili güvenilir kaydı kaldırın, o kanalı durdurun ve yeniden açmadan önce test_no_construction kontrolünü çalıştırın. Yetki değişikliği sonraki girişte uygulanır. Başlamış bir isteği geriye dönük iptal etmez. Bağımsız Fed ve SEC akışları etkilenmez.

Bu dal sağlayıcıya erişmez. Özel hesap eşlemesi, yetkili istemci, bağımsız zaman damgalı depo ve gerçek kapsama kanıtı dış bağımlılıktır.
