> **Güncel yönetişim:** Bu belge 25 şirketlik IEX uyum deneyi için teknik sözleşmedir. Pilotun özel kabul kapıları yalnız bu deneyin canlı IEX yayını için geçerlidir; 667 evreni, ana finansal analiz ve diğer bağımsız işler bekletilmez. Genel Atlas politikası [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) içindedir.

# ATLAS 25: IEX'e geçiş provası
- Mevcut canlı `atlas_pilot --live`, zamanlayıcı ve eski defter değişmez.
- `scripts.atlas_iex25.rehearse` yalnız `synthetic` makbuzunu tanır; yerleşik ağ, CLI, kimlik bilgisi veya kaydetme yolu yoktur. IEX ve SIP birbirinin yerine geçmez.
- Her seans 25 + SPY, üç ayrı `all/raw/split` temeli, aynı 316 tarih ve New York karar aralığı ister. Eksik seri, yanlış kaynak ve eski karma/SIP defterine veri çağrısından önce durur. Temsili 316 tarih bağımsız gerçek seans kanıtı değildir. Testlerde işlem emri ve gerçek kaynak bulunmaz.
- IEX'e özgü yeni zincir sıfırdan başlar. Önceki SIP taramaları, getiriler, sanal sepet ve SIP fiyatı içerebilen birleşik puanlar bu zincire alınmaz. Geçmişe yeniden kayıt yazılmaz. Eski SIP tahminleri yetkili eş kaynak yoksa belirsiz kalır. Aynı seans ve makbuzla tekrar yeni veri veya kayıt üretmez.
- SEC değerleme `iex_operand` üzerinden önceki sınıf/bölünme doğrulamasını kullanabilir. Doğrulanmış IEX ham kapanışı kanıttaki değerle birebir eşleşmeli, pay sayısı SEC'ye ait olmalı. Eski yardımcının sabit SIP etiketi alınmaz; yalnız doğrulanmış IEX ham operandı yeni kaynak kimliğini taşır. İzinli canlı bağlayıcı ve tam dayanak yokken değerleme ve bileşik puan yayımlanmaz.
- Gerçek gölge aşaması için: mevcut çalıştırıcıya bağlı IEX kullanım belgesi; bağımsız New York takvim ve şirket olayı kanıtı; gerçek 25 + SPY kapsama ve kota; izinli özel çalışma ortamı; yalnız türetilmiş çıktıları içeren ayrı, özel ve geri okunabilir depo; art arda iki gerçek seans ve 25 × 4 çıktı. Açık GitHub Actions çıktısı ve süresi dolan artifact özel kayıt deposu değildir. Bu paket gerçek kaynağı açmaz.

## Özel üretici sınırı

atlas_iex25_private.produce varsayılan kapalıdır. PINS boştur. Güvenilir bağımsız
çalıştırıcı, mevcut Paper Only bağlantısına ait opak hesap referansını destek
kapsamındaki referansla kendi ortamında eşleştirmeli ve sonuç için imzalı
kanıt sunmalıdır. Anahtar, bakiyeler veya hesap numarası bu katmana girmez.
Bir bayrak veya başarılı IEX çağrısı yeterli değildir. Yetkili üretici ve depo
kimlikleri ayrıca doğrulanmalıdır. Gerçek doğrulayıcı ve üretici bağlanmamıştır.

Checkpoint yalnız özel yerel dosya için tek yazma, önceki özet, geri okuma ve
bozulma kontrolüdür. İlk gün sıfırdan başlar. Sonraki özet bağımsız saklanmalıdır.
SQLite dosyası tek başına özel bulut, uzun dönem dayanıklılık veya bağımsız
imzalı teslim kanıtı sağlamaz. Test yalnız temsili iki seansı kullanır.
