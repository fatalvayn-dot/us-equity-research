> **Güncel yönetişim:** Bu belge yalnız 100 şirketlik IEX ölçek deneyinin teknik kabul ve geri dönüş koşullarını tanımlar. Genel Atlas geliştirme sırası, test yükü ve modüller arası bağımlılık için [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) geçerlidir. Bu deneyin canlı kabul koşulları 25 şirketlik pilotu, 667 sembollük V1'i veya bağımsız finansal/katılım geliştirmelerini durdurmaz. Ağsız prova teknik hazırlıktır; gerçek veri/performans kabulü değildir.

# IEX 25 → 100 geçişi kapalı

#362 yalnız temsili bir okuyucu sağlar. Üretim sürümü henüz yoktur.
Aşağıdaki eski atlas-us kontrolü yalnız geçmiş paket incelemesidir. 100 istemcisini açamaz.
Yeni observe girişi iki ardışık doğal 25 seansı, bağımsız geri okuma, 100'er çift,
kimlik, zaman, kaynaklı kart ve zincir devamı arar. Bu yapısal kontroller tek başına
yetki sağlamaz. Henüz bağımsız imzalı üretici ve hesap/depo kanıtı yoktur.
Bu nedenle prerequisite tüm canlı denemeleri istemci oluşmadan reddeder.
Sıradaki adım gerçek üretici sürümünü, yetkili çalıştırıcıyı, özel kalıcı depoyu
ve geri okuma kanıtını bağımsız doğrulayıcıya bağlamaktır. Tekrar kayıt sayılmaz.
Değerleme doğrulaması #362 4f5817e1 sürümündeki iex_operand ile aynıdır.
Eski fiyat etiketi taşınmaz. Yalnız doğrulanmış IEX girdisi ve SEC payı kullanılır.

# ATLAS 100 için kabul ve geri dönüş

21 Aralık 2026. Ana dal tabanı [#356](https://github.com/fatalvayn-dot/us-equity-research/pull/356).
Bu taslağın #357 SEC gölgesi, #358 SIP ve Fiscal provaları veya #359 eğitim koduna bağımlılığı yok.
Canlı pilot, zamanlayıcı ve 25 şirketlik defter değişmez. Bu paket tarama yetkisi vermez.

## Önceden seçilmiş örneklem

İlk 25 satır mevcut PILOT ile aynı sırada. 75 ek şirketi yedi mevcut yönteme göre elle,
getiri, fiyat serisi ve sonuçları incelemeden seçtik. Ek dağılım yazılım 17, yarı iletken
15, sağlık 14, tüketim 9, sanayi 10, enerji 8 ve iletişim 2. Profiller araştırma için
seçilmiştir. Örneklem ABD piyasasını temsil etmez. Başarısız şirket yerine yenisi konmaz.
Gelecekteki kimlik değişikliğinde bu sürümü koruyup yeni kanıtla yeni sürüm açın.

- Seçim dosyasının SEC sorgusu öncesindeki SHA-256 özeti
  `57a356dc77c823c39ea4333a6fc68ffad2b8de4338cc94fa08dd5a4ec3bfdddb`.
- Kimlik kaynağı [SEC sembol ve borsa dizini](https://www.sec.gov/files/company_tickers_exchange.json).
  21 Aralık 09.47 UTC anlık kontrolünde her CIK ve sembol çifti tek borsayla eşleşti.
  57 Nasdaq, 43 NYSE. Önceki 200 şirketlik araştırma listesindeki 99 eşleşme ayrıca kontrol edilir.
  NKE listede yok. Bu nedenle eski borsa sütunu boştur. SEC doğrulaması NYSE.
  Ham dizin kaydedilmedi. Kaynak özeti ve gözlem zamanı atlas100.json içindedir.
  Gelecek taramalarda sec_matches ile güncel dizini tekrar doğrulayın.
- Nihai manifest SHA-256 değeri
  `b8bf843ddbe0525a8fdb94fcbe71a8e48a4d0143e3e8e856bb2abaacc1fb53da`.
  Tarihli kimlik doğrulaması IEX gözlemi, pay dönüşüm geçmişi, model eğitimi veya fiyat kapsamı sağlamaz.

## Ağsız komutlar

```sh
export PYTHONPATH=src:.
python -m scripts.atlas_scale --rehearse
python -m unittest discover -s tests -p 'test_atlas*.py'
python -m scripts.atlas_lab --companies 25
python -m scripts.atlas_lab --companies 100
```

Gerçek sembol listesini kullanan prova geçici bir dizinde 28 ve 29 Aralık tarihlerini
canlandırır. Seri, takvim geçmişi, SEC belgeleri, mali alanlar ve puanlar temsilidir.
CLI yalnız sayaç döndürür. Üretim girişindeki analiz, tahmin, dört vade, sepet, kart,
HTML, JSON, defter ve mutabakat çalışır. Aynı günün sağlıklı tekrarı üç dosyayı da
bayt düzeyinde korur. Eksik defter veya atlanmış seans yeni başlangıç sayılmaz.
Kısmi mali puan açık gösterilir. Eksik seri veya SPY, beklenmeyen gün, yetersiz kota
ve zaman aşımı yayın öncesinde durur. Mevcut laboratuvarın 396→400 ve 96→100
tekrarları ayrıca sınanır. Sentetik süre ağ gecikmesi ölçmez.

## Aşama 1 — 25 çekirdeğinin bağımsız kontrolü

Güvenilir gözlemcinin GitHub'dan sağladığı özgün ZIP ile aynı koşuya ait run ve
artifact üstverilerini kullanın. Keyfî yerel JSON bağımsız kaynak doğrulaması sağlamaz.

```sh
python -m scripts.atlas_scale --check-core "$ZIP" --run-meta "$RUN_META" --artifact-meta "$ARTIFACT_META"
```

İlk hedef 22 Aralık UTC doğal schedule, birleşik ana dal SHA, 21 Aralık seansı,
doğru giriş, ilk üç günün zinciri, tam 25×4, üç dosya, 25 kaynaklı kart ve sıfır
yasaklı alan geçer. 18 Aralık zincir başı [50475465951](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50475465951)
koşusunun 17304529724 paketinden gelir. Yerel özgün ZIP özeti GitHub SHA-256
`ad0fa46646c97067b9ec58a17694f46c09eef0bcb365159a0d540072ec530f9e` ile karşılaştırıldı.
[50493339044](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50493339044)
günlük adımı atladı ve paket üretmedi. Yeni seans kabulü açık.
Gün veya SHA değişirse otomatik geçiş olmaz. Kaçırılan gün için geriye dönük kayıt üretmeyin.
Gözlemci GitHub Actions API üzerinden gerçek koşuyu ve artifact nesnesini yeniden alır.
Yeni tarih için ayrı kod incelemesiyle atlas_scale.REVIEWED_REPLACEMENTS tablosuna
tam ana dal SHA, UTC koşu tarihi, run ID, artifact ID ve GitHub paket özeti ile birlikte
gerçek seansı ve varsa tek tek incelenmiş tarih boşluklarını yazın. Tablo şu an boştur.
Komut satırından bu denetim atlanamaz. Yalnız ilk doğal deneme kabul edilir. Kaynak depo,
iş akışı, ana dal, zaman, gerçek ZIP özeti ve 18 Aralık zincir başlangıcı yine doğrulanır.
Boşluklar historyGaps içinde görünür. Doldurulmaz ve sürekli geçmiş olarak yorumlanmaz.

## Aşama 2 — Ayrı IEX gözlemi ve geri dönüş

İlk aşamadan sonra bağımsız, izinli bir IEX gölge okuyucusu ve güvenilir sayaç kaydı gerekir.
[IEX okuyucusu](../scripts/atlas_shadow_iex.py) ve [çalıştırıcı](../scripts/atlas_shadow_run.py)
varsayılan kapalıdır. Özel gözlemci ve yetkili kimlik bağlantısı yapılmadı. Mevcut pilotun toplayıcısı ve
değerleme paydası SIP kullanır. Bunları 100'e yönlendirmeyin. 25 okuyucusunun
122 SEC istek tavanı, 100 şirketin ikişer belge istediği durumda yetmez.
Ayrı MeteredReader aynı belge yorumlayıcısını tek toplam bütçeyle sınar.
Gerçek taşıyıcı gecikmeyi yönetmeli, hız sınırında durmalı ve tüm sayfaları saymalı.

Önerilen ön kabul koşulları aşağıdadır. Bunlar hesap kotası veya sağlayıcı taahhüdü değildir.

- Bağımsız takvim, 100 şirket ve SPY için en az 316 ortak kesintisiz seans,
  karar anından önceki son gözlem, doğrulanmış şirket olayları, sıfır boşluk ve tekrar.
  Statik takvim aralığı 2 Eylül 2025 ile 30 Haziran 2027 arasındadır. Yeni istisna kontrolü zorunludur.
- Toplam 1.080 saniyenin altında, en fazla 40 IEX isteği, 200 SEC belge ve 200 mali alan
  isteği, saniyede en fazla 4 SEC isteği. 24 dakikalık zarfın 6 dakikası teslim için ayrılır.
  Prova 20 sembollük dilimler ve yapay bir saat kullanır. Gerçek sayfalama bilinmiyor.
- Yalnız ayrı 100 gölge dizini ve bağımsız sıfır başlangıçlı durum zinciri.
  Sürüm atlas-100-iex-shadow ve inputs.forward alanında manifest özeti gerekir.
  Her seans 400 çift, 100 kaynaklı kart, zaman ve karşılaştırma doğrulaması,
  sıfır yasaklı alan ve kesintisiz zincir zorunludur.
- Güvenilir gözlemci dışarıdan sağladığı kanıtla scripts.atlas_scale.review çağırır.
  Bu fonksiyon doğal 25 kabulü olmadan kapasite aşamasını değerlendirmez. Gözlemci
  sayaçlarını ve hesap hakkını tek başına doğrulayamaz. Veri kaynağı, kota, şirket
  olayları, ayrı kalıcı depo ve zincirin sonraki seansa gerçekten aktarılması canlıda ölçülür.
  Başarı otomatik yayım yapmaz. 400 kaydın ikinci doğal seansa geri yüklenmesini ve
  aynı gün tekrarıyla değişmediğini ayrıca doğrulayın.
- Geri dönüş için 100 gölge işini durdurun. Hiçbir kaydı 25'e aktarmayın, silmeyin veya
  üzerine yazmayın. Ana pilot kendi paketiyle devam eder. Bu taslak aşamasında 25 zaten aktiftir.

## Operatör adımları

1. Ağsız doğrulama için `PYTHONPATH=src:. python -m scripts.atlas_shadow_run --rehearse`
   çalıştırın. Mevcut tarama mantığı ayrı bir Python modülünde çalışır. 100 şirket ve
   SPY için 316 tarih, üç düzeltme türü, altı sembol grubu ve grup başına iki sayfa
   kullanılır. Her seans 36 temsili sayfa ve 400 çift oluşur. İlk seans tekrarında
   ek sayfa veya yazma yoktur. İkinci seans ayrı geçici dizinde ilk arşivi açar.
   Bellek deposu ve yapay saat kalıcı teslim veya hizmet süresi kanıtı sağlamaz.
   Prova, mali değerleme dayanağını eksik bırakır. Testler gerçek veri kullanmaz.
2. İlk aşama geçince güvenilir özel gözlemcinin core() metodu özgün ZIP yolunu, gerçek
   run ve artifact üstverisini sağlamalıdır. Gözlemci dışında tutulmuş bir JSON dosyası,
   beyan veya test makbuzu yetki sağlamaz. Eksik izin veya entegrasyonda durun.
3. verified_inputs(session, LOCK, coreDigest) yalnız teyitli girdileri üretir.
   Güncel SEC dizini, tarihli puanlar, bunların özet ve görülme zamanları, yalnız izinli
   SEC belgelerine erişen document(url, accept) ve facts(url, accept) gerekir.
   İkincisi yanıt ve hata çiftini döndürür. Her iki okuyucu da hata mesajı veya belgeyi
   kaydetmemelidir. Kanıt alanları check_evidence ve observe işlevlerinde tanımlıdır.
   421733 kapsamı özel ticari olmayan Paper Only IEX araştırmasıyla sınırlıdır.
   Yetki süresi ve geri alma, kimlik, takvim, olaylar ve önceki defter özeti güvenilir
   gözlemciden gelmelidir. Kod belge imzasını veya lisansı kendi başına doğrulamaz.
   316 seanslık pencere 2025'e uzanabilir. Kilitli eğitim değerlendirmesiyle veri
   ayrımı kanıtlanmadan historyIsolated işaretlenemez. Bu paket geçmiş sınavı açmaz.
4. private_checkpoint(name, session) izole, özel, kalıcı depoyu ve bağımsız son
   SHA-256 özetini sağlar. Başlangıçta sıfır özeti yalnız doğrulanmış boş defter için
   kullanılır. Anahtar atlas-100-iex/observed/ ve manifest özetiyle sınırlıdır.
   read ve compare_and_set ile eski özet doğrulanır. Başarı için yazılan paketin yeniden
   okunması şarttır. Yazma sonrası hata varsa yeniden denemeden önce uzak durumu okuyun.
   Kalıcı depoda yalnız üç doğrulanmış türetilmiş dosya vardır. Ana defter yolu alınmaz.
5. Operatör yalnız bu bağımlılıklar doğrulanınca izole süreçte
   `observe(session, enabled=True, observer=observer)` kullanır. CLI'da canlı seçenek yoktur.
   authorized_headers() hazır yetkili başlıkları yalnız gerekli anda bellekte verir.
   Çalıştırıcı HTTP taşıyıcısını, doğrulanmış ana paket, özel depo, kaynak, zaman ve olay
   kontrollerinden sonra başlatır. Hata veya 429 durumunda yeniden deneme yapılmaz.
   İlk ve son IEX gözlem saati karar zamanından sonra olamaz. Veri çekimi seans
   kapanışından en erken 16 dakika sonra başlar. Bu, ihtiyatlı bir tasarım tercihidir.
6. Bağımsız gözlemci iki ardışık doğal paket, tekrar ve sayaçları doğrular.
   Kalıcı depoya ve çalıştırıcıya fiilî erişim, gerçek 316 gün, mali alanlar ve kota
   henüz ölçülmedi. Başarı durumunda bile otomatik ana dal değişikliği yapılmaz.

## Kaynak ve kapsam sınırları

- [NYSE](https://www.nyse.com/trade/hours-calendars), [Nasdaq 2025 Şükran Günü](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2025-92)
  ve [Nasdaq 2025 yıl sonu](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2025-99)
  normal ve erken kapanışlar için takvim girdisidir. Saatler America/New_York ile çevrilir.
  Olağanüstü kapanışlar için ayrıca güncel teyit gerekir. [Alpaca takvim belgesi](https://docs.alpaca.markets/us/reference/legacycalendar)
  tarihsel seansları tarif eder. Bu uç nokta çağrılmadı. Hesap erişimi varsayılmadı.
- [Günlük barlar](https://docs.alpaca.markets/us/reference/stockbars) için sadece iex, USD,
  1Day, asof=seans ve all/raw/split kullanılır. Semboller arasında boşluklar gizlenmez.
  Kurumsal olaylar [Alpaca belgesine göre](https://docs.alpaca.markets/us/reference/corporateactions-1)
  gecikebilir. Boş yanıt yeterli kanıt oluşturmaz. Her şirket ve SPY için bölünme, nakit
  dağıtım, ayrışma, isim değişimi, birleşme ve çıkış kapsamını tarihli ihraççı, SEC,
  borsa veya fon sponsoru kanıtlarıyla doğrulayın. Pay sınıfı ve dönüşüm sürekliliği,
  geçerlilik tarihi, gerekiyorsa teslim/çıkış bedeli ve düzeltme temeli belirsizse durun.
  all serisine temettü ikinci kez eklenmez. Olay veri hizmetine erişim veya saklama
  hakkı bu çalışmada varsayılmadı.
