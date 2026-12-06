# ABD kapanış evreni: sürüm ve üyelik kanıtı

İlk canlı kapsam 666 şirket + SPY, toplam 667 sembol. İlk sürüm, 5 Aralık 2026 20:03:10 UTC'de denetlenebilen SHA-256 özetli puan girdisine bağlıdır. Önceki üyelik bilinmez. Giriş tarihi ilk doğrulanmış sınırdır, geçmiş üyelik sayılmaz. Bekleyen adaylar kapsam dışıdır.

Her puan ve gölge satırı evren_sürümü ile evren_giriş_tarihi taşır. Yalnız kohort tarihinde gerçekten yayınlanan ve o tarihte doğrulanmış üyeliği bulunan satır kohorta uygundur. Eski defter satırları/hash'leri değişmez.

Değişiklikte evren geçmişindeki versions listesine zaman, ardışık sürüm, yeni SHA-256, kaynak, gerekçe ve added/removed ekle. Üyelik satırı [sembol, CIK, gerekçe] biçimindedir; ortak gerekçe kullanılabilir, SPY için CIK boş. Devam eden üyeler ilk tarihlerinde kalır, yeniden giriş yeni tarihtir. Sadece skor yenilenirse sürümü artırma; manifest_refreshes listesine zaman, SHA-256, kaynak ve gerekçe ekle. Aktif kapsam ve manifest eşleşmezse kapanış fiyat çağrısından önce durur. İlk başarılı veya kısmi kapanış, yeni sürümün ekleme/çıkarma defterini kanıta ekler. Kuru koşu yalnız sentetik, ayrı kayıt kullanır.
