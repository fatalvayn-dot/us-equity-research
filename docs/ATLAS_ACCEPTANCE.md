# ATLAS · Entegre paket kabulü

Bu dal yayın yetkisi vermez. 17 Aralık 2026 geliştirme kesiminde taban
`9645078086ee74aadb1d4f91eb026c4c99a9b9e8`. Hedef, çalışan ABD pilotunu
koruyarak yazılım davranışını kapalı bir deneyde ölçmektir. Ölçülenler
yatırım başarısı, ticari veri kullanım hakkı veya kesintisiz hizmet garantisi değildir.

## Gereksinim, uygulama ve kanıt

Dosyalar `scripts/` ve `tests/` altındadır. Bu tablo geliştirilen son sürümü tarif eder.

| Gereksinim | Uygulama | Doğrulama | Açık koşul |
|---|---|---|---|
| Seans ve tekil kimlik | atlas_acceptance, atlas_pilot | test_atlas_acceptance · 96→100, yinelenen çift ve geç giriş | 25×4 canlı kanıtı her sürümde ayrıca alınır |
| Geri yükleme | atlas_restore, atlas_bundle | test_atlas_bundle · yazma hatası ve dizin ayrımı | Önceki kabul edilebilir paket ve en baştaki zincir izi zorunlu |
| Değişmez geçmiş | atlas_model, atlas_acceptance | test_atlas_acceptance · satır özeti, eylem, kapsam ve tahmin eşleşmesi | Yerel zincir dijital imza değildir. Güvenilir koşu kimliği ayrıca doğrulanır |
| Zaman ve para birimi | atlas_context, forward_closing | test_atlas_context · tatil, kısa gün, geç görülen olay | ABD, New York borsa saati, USD. EUR/TRY dönüşümü, BIST, KAP ve Avrupa kapalı |
| Şirket kimliği ve veri tazeliği | atlas_pilot, atlas_cards | test_atlas_cards, test_atlas_acceptance · kesim, CIK, kayıt tarihi | Yedi günden eski finansal girdi sınırlı. Canlı kaynak erişimi ölçülmeli |
| Finansal ve teknik ön puan | atlas_model | test_atlas_pilot · eksik değerler, göstergeler | Yöntemler deneysel. Puan olasılık değildir. Ayrı finansal teyit olmadan AL kapalı |
| Katılım | atlas_model.research | test_atlas_pilot · aynı puan ve eylem | Yalnızca görsel uyarı. Güncel sertifikasyon yapılmıyor |
| SEC bildirimleri | atlas_cards | test_atlas_cards · erişim adresi, tarih ve karşı görüş | Başlık olay etkisi kanıtlamaz. SEC ve genel haber kapsamı ayrı |
| Haber ve makro | atlas_intake, atlas_context | test_atlas_intake, test_atlas_context · kaynak, kapsam, eskilik, tekrar, zaman | İsteğe bağlı üstveri. Otomatik haber aboneliği ve tam metin analizi bağlı değil |
| Kaynaklı yorum | atlas_cards, atlas_pilot.thesis | test_atlas_cards · odak etiketi tek başına geçersiz | Dil modeli yalnız öncelik seçer. Kaynaklı kartlar kurallı özetlerdir |
| Sektörel değerlendirme | atlas_sector | test_atlas_sector · 7 profil, pay sınıfı, dönem, eksik ve negatif oran | Gösterge niteliğindedir. Tam şirket değerleme ve finansal teyit bekler |
| Tahmin ve süre | atlas_model.estimate | test_atlas_pilot · 5/21/63/126, boş hedef ve süre | Temas süreleri koşulludur. Aralıklar kalibre edilmedi |
| Günlük ve isteğe bağlı sorgu | atlas_pilot, atlas_bundle | test_atlas_lab · iki gün ve ayrı tek sembol | Sorgu tanımlı ABD evreni içinde. Otomatik genişleme yok |
| Sanal portföy | atlas_books | test_atlas_books · giriş, kapanış, nakit, tek maliyet | Sabit 20 baz puan, aynı nakit oranlı SPY. Vergi, kur ve gerçek kayma yok |
| Vade ve öğrenme | atlas_outcomes | test_atlas_outcomes · erken sonuç, ilk temas, tüm dönem ve kıyas | Alternatif gölgede. Başarı ancak gerçek vadelerde sınanır |
| 100 şirkete hazırlık | atlas_lab | test_atlas_lab · 396→400, iki seans, dört vade ve üç sepet | Ağsız, sentetik yük. Canlı kota, gecikme, maliyet ve veri yeterliliği ölçülmedi |
| Gözlem ve uyarı | atlas_verify | test_atlas_verify · kayıt kabulü, kapsam ve eksik paket ayrımı | Planlı iş hiç başlamazsa bu süreç kendi yokluğunu bildiremez. Dış gözlem gerekir |
| Yayım güvenliği | atlas_acceptance.publication_guard, atlas_lab.labels | test_atlas_sector, test_atlas_lab · alan izin listesi ve ikinci tarama | Fiyat, hacim, ham yanıt, anahtar ve serbest model metni yayımlanmaz |
| Kurulum ve geri dönüş | atlas-offline-check.yml, atlas_bundle | temiz sanal ortam, Foundation CI ve hata enjeksiyonu | İşletim sistemi düzeyinde ani kesinti için üç dosya tek atomik işlem değildir. Paket tekrar doğrulanır |

## Temiz, ağsız kullanım

Python 3.12, Linux ve sistem saat dilimi verisi gerekir. Depo kökünden:

```sh
python3 -m venv --without-pip .venv
export PYTHONPATH=src:.
export PYTHONDONTWRITEBYTECODE=1
.venv/bin/python -m unittest discover -s tests -p 'test_atlas*.py'
.venv/bin/python -m scripts.atlas_lab --companies 25
.venv/bin/python -m scripts.atlas_lab --companies 100 --screen deney.html
.venv/bin/python -m unittest discover -s tests
```

Deney ekranı için yeni bir dosya adı seçilir. SIM simgeleri, örnek
belgeler ve tarihler temsili olup dış bağlantıları devre dışıdır. Laboratuvar
dış ağları kapatır, geçici dizin kullanır ve gerçek defter kabulü vermez.
Ölçülen tarama zamanı, yerel hesap ve geçici dosya yazımını içerir. Tam
deney süresi hatalı ilk denemeyi, tekrar, sorgu ve kapanış denetimlerini de içerir.

## Haber ve makro verisi

`--events DOSYA` ile en fazla 2 MB, en çok 2.000 elemanlı yerel JSON
listesi verilebilir. Her kayıtta yalnızca şu alanlar bulunur.

| Alan | İçerik |
|---|---|
| kind | news veya macro |
| topic | atlas_context.TOPICS içindeki olay kodu |
| scope | Sembol, sector: ile başlayan araştırma grubu veya US. Makro için US |
| published ve seen | Saat dilimi belirtilmiş yayın ve ilk gözlem zamanları |
| url | Onaylı kaynak alanında sorgu ekleri içermeyen HTTPS adresi |

Yalnızca kesimden önce yayımlanan ve bilinen kayıtlar alınır. Haber 7,
makro 30 gün içinde olmalıdır. Aynı adres ve kapsam bir kez işlenir.
Kaynak adresi biçimsel olarak incelenir. Harici yayının gerçekliği ve
etiketin isabeti doğrulanmış sayılmaz. Tam metin veya kişisel veri eklenmez.
Bu katman portföy, tahmin ve puanları değiştirmez. Dosya sağlanmadığında
bağlantı durumu ekranda görülür. Dönemsel makro veri revizyonu modeli yoktur.

### RSS alım sözleşmesi

Yetkili üst süreç tek bir JSON listesi ile `python -m scripts.atlas_intake`
komutunun standart girişini besler. Her elemanda `kind`, `topic`, `scope`
ve `news` vardır. Son alan mevcut `market_radar_pilot.news_digest` sonucunun
şemasıdır. Üst süreç bu alanı bellekte iletir. Karma bir akışta konular ve
şirketler önceden ayrılmalıdır. ATLAS içerikten sembol veya konu tahmin etmez.
Yalnız kaynak ve konu izin listesindeki bağlantılar kullanılabilir.

Çıktı yalnız süzülmüş makbuzdur. Yetkili üretici başarıdan sonra geçici
dosyayı atomik olarak ATLAS girdi kökündeki `atlas-intake.json` ile değiştirir.
Tarama bu dosyayı varsa otomatik okur. Yinelenen teslim için ilk makbuz korunur.
Bozuk bütünlükte işlem durur. Makbuz yoksa veya kanal bağlı değilse durum
kartta görünür. Alım seans kapanışından sonra olursa ilk uygun seans beklenir.
Geçmiş oturuma sonradan kayıt eklenmez. SHA-256 kaynak iddiasını tek başına
doğrulamaz. Yetkili üretici, güvenilir saat, kesintisiz zamanlanmış teslim,
dağıtım izni ve sürümlü makro seri henüz sağlanmadı. Mevcut zamanlayıcılar
değişmedi. Yerel `--events` seçeneği güvenilir, önceden kaydedilmiş üstveri içindir.

## Kart ve veri kapsamı

Her şirketin kartı finansal koşu ve tarih, teknik seri, belge numarası,
olay izleri, risk, karşı tez ve eksik bilgiyi ayrı gösterir. Kaynaklı kart
sayacı için güncel puan, koşu kimliği, seri ve SEC belgesi gerekir. İş modeli
yalnız indirilen 10-K Bölüm 1 içinde tanımlı gelir kalıbına uyarsa ipucu olarak
gösterilir. Belge özeti eşleşmenin izidir. Risk ve SEC bildirimi için saat
yoksa aynı gün kullanılmaz. Odak etiketi, kapsamlı model araştırması sayılmaz.

| Sektör | Zorunlu yıllık girdiler |
|---|---|
| Yazılım | Faaliyet nakdi, yatırım harcaması, net kâr |
| Yarı iletken | Net kâr, satışlar, yatırım harcaması |
| Sağlık | Net kâr, faaliyet nakdi |
| Tüketim | Net kâr, faaliyet nakdi, yatırım harcaması, satışlar |
| Sanayi | Faaliyet nakdi, yatırım harcaması |
| Enerji | Faaliyet nakdi, yatırım harcaması |
| İletişim | Faaliyet nakdi, yatırım harcaması, net kâr |

Oranlar için aynı şirket ve USD, 350–380 günlük dönem, en fazla 460 günlük
dönem sonu, seans öncesi bildirim ve ortak yıllık belge aranır. Seans kapanışı,
doğrulanmış pay sınıfı, en çok 120 günlük pay tarihi ve bölünme kontrolü ortak
payda koşullarıdır. Sonradan indirilen SEC anlık görüntüleri tarihsel veri
arşivi yerine kullanılamaz. Kısmi oran görülebilir. Tamamı kullanılabilir
olana kadar sektör incelemesi bekler. Bu durum ön puanı silmez.
`sectorCoverage` her sektörde toplam, hazır, bekleyen ve bekleyenlerin
kısmi alt kümesini verir. Pay sınıfı kontrolü laboratuvarda taklit edilir.
BIST ve Avrupa için `capabilities()` eksikleri listeler. Avrupa tek bir
borsa, para birimi veya tatil takvimi olarak varsayılmaz.

## Salt okunur işletim kabulü

Doğru commit için GitHub üzerinde yalnız main ve schedule koşusu kabul
adayıdır. Çalışma ve paket kimliği, başlangıç zamanı ve paket özeti
bağımsız olarak kontrol edilir. Yedek slotun iş yapmadan geçmesi yeni
üretim değildir. Güvenilir paketin açıldığı dizinde, doğru seans verilerek
aynı yazılım sürümünden doğrulama yapılır.

```sh
.venv/bin/python -m scripts.atlas_verify --package "$ATLAS_PACKAGE" --session "$ATLAS_SESSION"
```

RECORD_VERIFIED yalnızca kayıt kabulüdür. REJECTED ve çıkış kodu 2
işlemi durdurur. HISTORY_GAP, OVERDUE, ENTRY_GAP, EXIT_GAP kayıt incelemesi,
STALE_SCORE, CARD_GAP, VALUE_GAP, VALUE_WAIT, MODEL_GAP, NEWS_OFFLINE, MACRO_OFFLINE
ve EVENT_REJECTED kapsam incelemesi gerektirir. Uyarıların yokluğu
getiri kanıtlamaz. Geçmiş sürümün ekranda taşımadığı alanlar eksik kalır.
Yazma hatasında mevcut dosyalar geri alınır. Eksik paketi kopyalayarak,
yeni geçmiş üreterek veya saat değiştirerek kontrol geçilemez.

## Kademeli dağıtım ve geri alma

1. Entegre paket raporunu ve 18 Aralık salt okunur kontrolünü değerlendir.
   Bu PR zincirinden otomatik yayın başlatma. Kök sohbetin yeni yayın
   koşulunu bekle. Her aşamada güncel taban, gerçek baş SHA, izinli
   değişiklik kapsamı, sıfır yasaklı alan ve yeşil CI yeniden doğrulanır.
2. #344 kabul ve geri yükleme, ardından #345 kaynaklı kartlar ve #346
   sektör oranları. Sonraki adıma geçmeden önce her sürümün doğal
   koşusunu ve o sürüme özgü kapsamını doğrula.
3. #347 sanal sepetler ve #348 vade mutabakatı. Yeni olay tiplerini
   okumayan eski sürüme dönme. 24 Aralık ve 20 Ocak sonuçları açık kaldığı
   sürece performans iddiası yoktur.
4. #349 kayıt bütünlüğü, #350 olay dizini, #351 ağsız deney ve son
   entegrasyon denetimleri. Bir sürümün zorunlu güvenlik düzeltmesi
   sonraki PR'daysa ilk canlı adımdan önce bağımlılıkları birlikte
   sınayıp güvenli paket oluştur. Tek tek eski kusurları canlıya çıkarma.
5. #353 RSS makbuzu, #354 kart ve SEC kesimi, #355 sektör kapsamı
   ve pazar sözleşmesi aynı kabul dizisinde sınanır. İlk canlı sürümün
   zaman ve kapsam düzeltmelerini içerdiğini doğrula. İkinci bir tarama
   aynı seansın ilk kabul edilmiş satırlarını değiştiremez.
6. Hata halinde ilerlemeyi durdur. Son geçerli paketi, SHA ve çalışma
   kimliğiyle sakla. Yalnız kod için yeni düzeltme veya geri alma PR'ı
   hazırla. Son defter sürümünü okuma ve tekrar deneme testleri geçmeden
   yayına dönme. Defter geçmişini geri sarma. Gerçek emir ve canlı evren
   değişiklikleri bu paketin kapsamı dışındadır.
