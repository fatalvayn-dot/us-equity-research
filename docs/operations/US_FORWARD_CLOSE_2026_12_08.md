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
- Eksiksiz kapanış deftere yazılmışsa sonraki slot aynı seansı veri çekmeden atlar. Eksik sembol varsa 11. tur kısmi tamamlama kuralı geçerlidir. Seans yoksa yazmaz. Ana dalın canlı ve prova işleri birbirine karşı seri; PR testleri canlı bekleyen koşuyu değiştiremez.
- 06:00 TSİ watchdog, beklenen kalıcı kayıt yoksa tek issue açar ve “Elle tetikleme son tarihi: seansın ertesi günü 08:00 TSİ” uyarısını gösterir. Taramaya zaman bırakmak için son dakikayı beklemeyin.
- Kullanıcının başlattığı prova: Actions → US close forward journal → Run workflow → main → `dry_run` işaretli. Ayrı dal, gözlem/kararsız/anlık görüntü/karar sayıları, hash zinciri ve canlı dalın önce/sonra aynı olması doğrulanmadan prova kabul edilmez.

## 10–11. tur: 6 Aralık kabul edilen prova ve 8 Aralık raporu

- Kullanıcının başlattığı [6 Aralık denemesi #47639899153](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47639899153) kabul edildi. [Özel prova dalı ve kanıt](https://github.com/fatalvayn-dot/us-equity-research/tree/us-forward-ledger-dryrun/runs/47639899153-1): 3 gölge (3 kararsız), 2 snapshot, 1 closing_run, 0 karar; toplam 6 olay. Zincir sonu `a7abd7a0fbc6a4e73a26f0c3496e261b0d0ffddca112465c674697137b7992e7`. GitHub artefaktı dal makbuzuyla birebir eşleşir. Canlı dal önce ve sonra yoktu. **Gerçek roster ve gerçek fiyatla test edilmedi.** Deneme sonucu canlı fiyat/simge kapsamına eklenmez.
- İlk seans işareti `closing_run` olarak kalır. Daha sonraki slot, ancak aynı New York seans penceresi açık ve hâlâ eksik sembol varsa, sadece eksik sembollere bakar. Yeni geçerli gölgeleri ve `closing_completion` işaretini zincire ekler. İlk snapshot ve kararlar tekrar yazılmaz. Yeni kayıtların yayımı gerçek saat, giriş fiyatı yayım sonrası ilk kapanıştır. Üst sınır NY tarihi değişimi ve seansın ertesi günü 08:00 TSİ'den erken olanıdır. Eksik sıfırsa veri çekmeden `DEGISIKLIK_YOK`; ilerleme yoksa boş olay yok.
- **%90 kabul eşiği** ile **eksiksiz seans** ayrıdır. 667 hedeften 601 gözlem kabul eşiğini karşılar, ancak geride kalan semboller uygun slotta tamamlanabilir. 8 Aralık raporu: kaydedilen NY seansı; kalıcı yalnız-benzersiz gözlem/hedef, yüzde, kalan eksik ve son tamamlama koşusu; her sembolün kaynak ve fiyat temeli; kabul koşusu ve diğer bilinen gerçek denemelerde sağlayıcı bazında 429 ve 403; ilk kapanışın gölge/snapshot/karar ve sentetik prova sayısı ayrı. Hedef 667 ve V1 puan dosyası sabit.

## Tur 12: Alpaca SIP

- Ana fiyat kaynağı: Alpaca geçmiş SIP, `1Day`, `adjustment=all` (bölünme, nakit temettü, spin-off). Basic ücretsiz, 200 geçmiş istek/dakika, 2016'dan itibaren; son 15 dakikalık SIP sorgulanmaz. Canlı seans seçimi değişmez; sabit V1 667 sembol.
- [Plan/kimlik](https://docs.alpaca.markets/us/docs/about-market-data-api), [günlük bar ve sayfalama](https://docs.alpaca.markets/us/reference/stockbars), [kişisel/ticari olmayan kullanım](https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf), [yeniden dağıtım](https://alpaca.markets/support/redistribute-alpaca-api). Açık GitHub'a Alpaca fiyatı veya seri sıkıştırılmış biçimde dahi konmaz; sadece gözlem yönü, kaynak, giriş kuralı, tarih ve digest. İleri getiri değerlendirmesi için özel/izinli fiyat girdisi ayrı doğrulanır.
- Kimlik sondası [47643593530](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47643593530): SPY 4 Aralık geçmiş barı HTTP 200, çıktıda fiyat veya kimlik yok. Hacim ve 250 seans koşusu yalnız araştırma, defter/emir yazmaz. 7 Aralık saat 09:10 TSİ aynı Alpaca hacim sondası tekrar.
- Varsayılan Yahoo kapalı, Stooq kapalı. Yahoo bayrağı açılsa bile ayrıca sağlayıcı izninin kayda alınması gerekir; kaynak raporunda bu bayrak görünür. Alpaca anahtarları yoksa `ALPACA_MISSING_SECRETS`; 401/403 / 429 ve gerçek sağlayıcı dağılımı raporlanır. Sessiz düşme yok.

## 11 Aralık 2026: gecikmeli planlayıcı için seans penceresi (PR #303)

Yeni politika önceki 08:00 TSİ / NY gece yarısı sınırının yerine geçer. Normal tamamlanmış NY seansı, bir sonraki NYSE işlem gününün 08:30 New York saatine (09:30 açılıştan 60 dakika önce) kadar seçilebilir. Bir sonraki işlem günü kısaltılmış seans olsa da 09:30 açılışı sınırdır; kısaltılmış seansın kendisi ve tatiller canlı kayıt beklentisinden muaftır. DST, America/New_York bölgesinden hesaplanır. Pencereler çakışmadığından aynı anda en çok bir açık normal seans vardır. Seans seçimi, inceleme girişi ve Alpaca/Yahoo hedefi aynıdır. Yayım gerçek saatinde ve kapanıştan sonra, sınırdan önce, koşu başlangıcından en fazla 45 dakika sonra yapılır. Giriş fiyatı kuralı ve karar ağırlığı değişmez.

Cron'lar değişmez. 07:00 TSİ watchdog artık açık pencereyi başarısız saymaz; en son süresi dolmuş normal seansı inceler, kalıcı kayıt yoksa kırmızı ve tek seans issue'su açar. Canlı iş issue açmaz; tamamlanmış kayıt tekrar yazılmaz. Kısmi seansın açık pencere içindeki mevcut yalnız-eksik tamamlama davranışı korunur.

7, 8 ve 9 Aralık 2026 seansları bilinen eksik olarak kalır. Geçmişe dönük canlı koşu, sahte saat, yeni kayıt veya veri çekimi yapılmaz; süresi dolmuş eksik seanslar seçilmez. Testlerdeki geçmiş saatler yalnız sentetik geçici dosyalardadır. Takvim mevcut doğrulanmış tarih aralığı dışına taşarsa güvenli biçimde hata verir.

Depo genelinde CI'da `git grep -n -F 'astimezone(NY).date()' -- '*.py'` taraması yapılır. Benchmark kimlik/kohort kabulündeki aynı gün eşitliği, geç yayımda yeni pencereyle doğrulanır; mevcut aynı gün tarihsel rapor davranışı, yayım sonrası ilk kapanış giriş kuralı, getiri ve skor modeli değişmez. Sağlayıcı sondalarının gerçek tarih denetimleri, tarihsel sınıflandırma ve üyelik tarihleri değiştirilmez. CLI testi gecikmiş seansı hem inceleme girişine hem fiyat sağlayıcısına ilettiğini ve tamamlanmış kayıt için puan/veri okumadığını doğrular.
