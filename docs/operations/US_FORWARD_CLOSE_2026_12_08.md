# ABD ileri karar defteri ve ilk kapanış kabulü

İlk canlı çalışma **8 Aralık 2026 02:00 Türkiye** (7 Aralık 23:00 UTC) öncesinde
kaynak çağırmaz, tahmin veya karar yazmaz. Düzenli NYSE hisse seansı esas alınır;
uzatılmış Nasdaq seansı kapanış kuralını değiştirmez. Tarih ve erken kapanış için
[NYSE seans takvimi](https://www.nyse.com/trade/hours-calendars) kullanılır.
Kodun gözden geçirilen takvimi 2027 sonuna kadardır; özel bir olağanüstü kapanış
veya sonraki yıl önceden ayrıca doğrulanmalıdır.

Kapanış iş akışı test edilmek için PR'da yalnız sentetik girdiler kullanır.
Canlı iş, aynı entry point'i kullanarak mevcut kamuya açık fiyat sağlayıcılarından
en az bir güncel seansa ait yeni ve yönlü ABD hisse momentum gözlemi ister.
Bayat veri, pilot geçmişi veya kararsız gözlem sayılmaz. Kaynak hatasında bekleyen
sembolleri 1/5/15 dakika arayla hedefli dener. Geçerli gözlem kalmazsa
**BAŞARISIZ** ve sıfır kayıt; GitHub kaydı ve otomasyon özeti gerekir.

Gölge satırında karar ağırlığı sıfır, gerçekleşme için giriş **yayım sonrasındaki
ilk düzenli kapanış**; geçmiş kapanış sadece gözlem girdisidir. Düzeltilmiş fiyat
ve gerçekleşme kanıtı gelmeden giriş ve sonuç beklemededir. Eski pilotun başarı
oranı bu deftere aktarılmaz. Koşu kanıtında seans, girdi özeti, yeni gölge hash'leri
ve defter başı bulunur. Kalıcı kamu araştırma kayıtları ayrı
**us-forward-ledger** dalındadır; iş akışı eski baytların yeni dosyanın tam öneki
olduğunu ve yeni hash'lerin gerçekten bu koşuda yazıldığını doğrular. Aynı seans
yeniden taranmaz; önceki koşu kimliği ve "DEGISIKLIK_YOK" belirtilir.
İlk koşu denetiminde "DEGISIKLIK_YOK" tek başına ilk gölge kanıtı değildir;
özgün başarılı koşu ve **us-forward-ledger/runs/** kanıtı bulunmalıdır.

Tam karar satırı için açıkça gözden geçirilmiş araştırma girdileri gerekir:
kayıt zamanı, sembol, model, skor ve türü, etiket, fiyat ve seans kanıtı, hedef,
21/63/126 işlem seansı, gerekçe, sinyaller, kapsam, güven ve riskler.
Akış yalnız sabit data/analyst/us-forward-reviewed-decisions.json kaynağında
son seansla eşleşen gözden geçirilmiş veri varsa karar girdisi kabul eder.
Şu an böyle onaylı bir üretici yok; sonuç bunu açıkça belirtir ve karar uydurmaz.
Çok düşük güvenli ve yalnız listelik adaylar karara giremez. Katılım teyidi
olmadan AL yazılmaz; hiçbir satır gerçek emir değildir. İlk 30 gün dahil,
kayıtlar araştırma hipotezidir. Düzeltme özgün hash'e bağlı yeni ayrı olaydır.

Bu ilk entegrasyon iki mevcut ABD hissesine yönelik **sınırlı gölge** üreticisini
bağlar. Tam ABD evrenindeki günlük yeni finansal veri işleme, canlı doğrulanmış
karar girdilerinin üretimi, hedefe dokunma/uyarlanmış fiyat, SPY + 1000 rastgele
portföy karşılaştırması ve öğrenme döngüsü bu PR'ın kabul iddiası değildir.

## Kapanış yedekleri (6 Aralık, dokuzuncu tur)

- Birincil 23:00 ve yedek 23:30 UTC **Pazartesi–Cuma**. Gece yarısı sonrası 00:30, 01:30, 02:30 UTC **Salı–Cumartesi**; New York'ta hâlâ bir önceki seans günü. Türkiye saatiyle aynı sabah sırasıyla 02:00, 02:30, 03:30, 04:30 ve 05:30.
- Başarılı veya kısmi kapanış deftere yazılmışsa sonraki slot aynı seansı veri çekmeden atlar. Seans yoksa yazmaz. Ana dalın canlı ve prova işleri birbirine karşı seri; PR testleri canlı bekleyen koşuyu değiştiremez.
- 06:00 TSİ watchdog, beklenen kalıcı kayıt yoksa tek issue açar ve “Elle tetikleme son tarihi: seansın ertesi günü 08:00 TSİ” uyarısını gösterir. Taramaya zaman bırakmak için son dakikayı beklemeyin.
- Kullanıcının başlattığı prova: Actions → US close forward journal → Run workflow → main → `dry_run` işaretli. Ayrı dal, gözlem/kararsız/anlık görüntü/karar sayıları, hash zinciri ve canlı dalın önce/sonra aynı olması doğrulanmadan prova kabul edilmez.
