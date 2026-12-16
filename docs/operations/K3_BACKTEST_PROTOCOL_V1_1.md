# K3 — Nokta-zamanında geriye dönük test protokolü v1.1

Durum: **Kullanıcı kabulü bekleyen protokol.** 16 Aralık 2026. Bu belge uygulama, workflow, canlı emir veya performans sonucu değildir. Protokol ve önceden sabitlenecek koşu makbuzu onaylanmadan K3 kodu yazılmaz ve backtest çalıştırılmaz. V1, 667 evreni, kapanış defteri, Journal, Watchdog, learning-v2 ve aday kayıt defteri değişmez.

## 1. Araştırma sorusu ve dondurma

Dondurulmuş V1 puanının, formasyon tarihinde erişilebilir bilgilerle sonraki seans getirilerini sıralayabilme yeteneğini ölç. V1 kod/model, evren dosyası ve girdi politikalarının commit ve SHA-256 kimliklerini koşu öncesinde bağla. Geçmişe bugün bilinen puanı veya bugünkü katılım bilgisini taşıma; ağırlıkları, eşikleri ve bileşen tanımlarını sonuçlara bakarak değiştirme. Bir bileşenin geçmişte yeniden üretilememesi, yeni bir modelin V1 diye adlandırılmasına izin vermez. Kapsam eksikse bunu ölç ve ilgili iddiayı sınırla.

## 2. Zaman sıralı bölme ve hedef

- Hedef ufuk H seans: koşu öncesi sabitlenir. Birincil öneri H=21 (mevcut aday deneyinin ufkuyla uyumlu); başka ufuklar ayrı, keşifsel ve çoklu deneme olarak etiketlenir. Tarihleri borsa takviminden hesapla.
- Tercih edilen toplam tarihsel kapsam en az 36 ay; daha uzun süre tercih edilir. Yalnız 12 ay varsa yalnız **pilot**; genellenebilir avantaj iddiası yok. Kullanılabilir ay sayısı ham tarih aralığından ayrı raporlanır.
- Geliştirme/kalibrasyon, doğrulama, son dokunulmamış test bölümleri kesin kronolojik sıradadır. Rastgele zaman bölmesi, karıştırma ve gelecekteki bilgilerle geriye dönük seçim yasak.
- Bölme sınırlarında boşluk G = max(21 seans, H). Bir formasyonun hedef gözlem aralığı diğer bölüme veya boşluğa taşarsa o örneği çıkar. Birincil değerlendirmede her ay bir önceden belirlenmiş formasyon (ayın ilk işlem seansı, aynı karar kesim saati); sonuç pencerelerinin örtüşmesini kaydet, örtüşen ufuklarda bağımlılık duyarlılığı raporla. Yalnız ileri yönde ilerleyen doğrulama kullanılabilir. Nihai test bölümüne bir defa bakılır.
- Önerilen asgari 36 aylık takvim için başlangıç düzeni: ilk yaklaşık 12 ay geliştirme, sonraki yaklaşık 6 ay doğrulama, kalan yaklaşık 18 ay nihai test; boşluklar ve tamamlanmamış hedefler nedeniyle gerçek örnek daha az olabilir. Kesin tarihler, boşluklar ve örnek sayısı protokol kabulü sonrası koşu öncesi makbuzda dondurulur. Hiçbir eşik, test sonuçlarına göre geriye dönük seçilmez.

## 3. Nokta-zamanı ve evren

Karar kesim saati, giriş ve vade seansları önceden belirlenir. SEC 10-K/10-Q ve diğer bilgi yalnız kabul/yayın zamanından sonra kullanılabilir; kabul saati belirsizse ilgili yayım tarihinden sonraki ilk işlem seansından itibaren kullanılabilir say. Yeniden düzenlenmiş finansalları ilk rapor tarihine geriye yazma; o tarihte mevcut sürümü kullan. SEC CIK, accession, form, yayım tarihi/saat kanıtı ve girdi dönemini doğrula.

Her V1 bileşeni için nokta-zamanında yeniden üretilebilirlik matrisi: tanım/sürüm, kaynak, geçerli bilgi kesim zamanı, dönüşüm, uygunluk ve eksik nedenleri, seans kapsamı, yeniden üretim kararı (kanıtlı / kısmi / yeniden üretilemedi). Temel, teknik, makro, risk ve diğer varsa bileşenlerin her biri ayrı denetlenir; erişilemeyen bileşenleri sıfır veya sonradan öğrenilmiş verilerle doldurma. Kapsamı, güveni ve sıralamaya girebilen örnek sayısını formasyon bazında raporla.

Tarihsel üyelik, birleşme, sembol değişimi ve işlemden kalkma bilgisi o tarihteki durumuyla doğrulanır. Mevcut 667 evreni değiştirilmez; tarihsel evren kanıtı yoksa **hayatta kalma yanlılığı: mevcut evrenle sınırlı** etiketi zorunludur. İşlemden kalkmış veya vade verisi eksik şirketleri sonuç görüldükten sonra eleme; önceden belirlenen eksik-sonuç politikasını uygula, kapsamı ve duyarlılığı açıkla. Tarihsel katılım doğrulanamıyorsa uygun sayma; belirsiz olarak etiketle. Araştırma sonucu gerçek AL/SAT yetkisi vermez.

## 4. Karşılaştırma ve null

Her formasyon tarihinde, puan ve sonuçlara bakılmadan belirlenen aynı tarihsel uygun aday havuzundan **1.000 rastgele 5 hisselik portföy** üret. Her portföy içinde tekrar olmadan örnekle, eşit ağırlık kullan; portföyler arasında tekrar olabilir. Havuzda beşten az aday varsa formasyonu yetersiz olarak raporla, başka tarihten şirket ekleme. Deterministik seed ve algoritma sürümü koşudan önce sabit; örneklem yalnız null içindir, zaman bölmesi rastgele değildir.

V1 ilk beş ile null portföyleri aynı giriş/vade, ağırlık, kur, maliyet ve eksik gözlem politikası altında kıyasla. Her formasyonda 1.000 null portföyün türetilmiş dağılımı (ortalama, medyan, yüzdelikler, V1 ilk beşin yüzdelik sırası) ve karşılaştırılabilir kapsam raporlanır. SPY karşılaştırması ayrıca gösterilir; birincil null yerine geçmez. Ampirik kuyruk olasılığı = (1 + V1 kadar veya daha yüksek sonuç veren null sayısı) / 1.001. Aylar arası bağımlılık korunur; 1.000 örneklem, 1.000 bağımsız ay gibi yorumlanmaz. İşlem maliyeti/kayma varsayımları ve brüt/net sonuç ayrımı koşu öncesi sabitlenir.

## 5. Birincil istatistik

Her uygun ayın formasyon tarihindeki kesitte V1 puanı ile sonraki H-seans getirisinin Spearman sıra korelasyonunu (IC_m) hesapla; eşit değerlerde ortalama sıra. Puan veya getiri sabitse, yetersiz eşleşme varsa IC ölçülemez; nedeni ve sayı raporlanır. Her geçerli aya eşit ağırlık ver:

- Ortalama IC = geçerli aylık IC toplamı / geçerli ay sayısı M.
- Aylık IC örnek standart sapması s = sqrt(sum((IC_m - ortalama IC)^2)/(M-1)).
- SE = s / sqrt(M), M en az 2. Planlama için aylık IC std 0,05–0,10 varsayılır. Tek korelasyon için 0,45 varsayımı kullanılmaz.
- Örnek: M=12 ise varsayımsal SE 0,0144–0,0289; M=36 ise 0,0083–0,0167. Bunlar ölçülmüş sonuç değildir. M toplam takvim ayı değil, ilgili değerlendirme bölümündeki geçerli ay sayısıdır.
- Birincil belirsizlik: ay bazlı t aralığı, %95 iki taraflı; ayrıca zaman bağımlılığı/örtüşme için önceden belirlenmiş blok uzunluğu veya HAC gecikmesiyle duyarlılık (aylık IC serisi, kesin yöntem önceden dondurulur). Kesitteki şirket sayısını bağımsız ay sayısı gibi kullanma. Null portföy sonuçları da formasyonlar üzerinden değerlendirilir.

## 6. Koşudan önce başarı ölçütleri ve karar

Önerilen kabul kapıları aşağıdadır; kullanıcı bu belgeyi kabul etmeden kesinleşmez. Koşu öncesi makbuz: tarih aralığı, bölmeler/boşluk, H, karar ve giriş saati, evren/puan sürümleri, PIT bileşen matrisi, benchmark, kur/maliyet, seed, asgari kesit kapsamı, istatistik yöntemi, tüm başarı/başarısızlık/belirsiz kapıları, eksik veri kuralları ve hash. Bu makbuz görülmeden hiçbir gerçek koşu yapılmaz.

- Birincil başarı önerisi: nihai testte ortalama aylık IC pozitif ve %95 güven aralığının alt sınırı pozitif; bağımlılık duyarlılığı tersine dönüyorsa başarı ilan edilmez.
- Ekonomik doğrulama önerisi: V1 ilk beşin aynı formasyonlardaki maliyet sonrası getirisi null medyanından yüksek; net göreli sonuç ve null yüzdelikleri ayrıca raporlanır. Birincil sonuca ters düşerse sonuç karışık olarak etiketlenir; alternatif metrikle başarı ilan edilmez.
- Veri kapısı: öneri formasyon başına en az 30 eşleşmiş şirket ve o tarihteki doğrulanabilir uygun havuzun en az %80'i; nihai testte en az 12 geçerli aylık IC, 36+ aylık toplam veri tercih edilir. PIT denetimi başarısız veya kapsama kapısı sağlanamazsa sonuç BELİRSİZ / PİLOT, avantaj iddiası yok. Hayatta kalma yanlılığı çözülmemişse yalnız mevcut evrene ilişkin sınırlı sonuç.
- Yetersiz süre, negatif sonuç, çoklu hipotez, veri eksikliği ve doğrulama başarısızlığı açıkça raporlanır. Hiçbir sonuç gerçek portföy geçişi veya ağırlık değişikliği için otomatik yetki değildir.

## 7. Veri lisansı ve yayım sınırı

Alpaca verileri koşu anında belleğe alınır; ham fiyat/hacim/piyasa değeri, mutlak hedef/adil değer ve sağlayıcı yanıtları yeni dosyalara, cache'e, loglara, artifact'lere veya GITHUB_STEP_SUMMARY'ye yazılmaz. Döviz ve diğer fiyat benzeri operandlar da kalıcılaştırılmaz. Kurumsal işlem ve kur dönüşüm politikaları önceden belirlenir; hata/istisna ile sağlayıcı gövdesi sızdırılmaz. Yalnız türetilmiş yüzde sonuçları, puan, IC, belirsizlik, kapsam, kimlik/tarih/hash ve izinli makbuzlar yayımlanır. Ham veri eksikse koşu ölçülemez olarak kalır; geriye doldurma yapılmaz. V1 ve korunan defterlere yazılmaz.

## 8. Uygulama kapısı

Bu PR yalnız protokol belgesidir. Kabul edilmeden backtest kodu/workflow'u yazılmaz, veri çekimi yapılmaz. Kabul sonrası ayrı yetkilendirilmiş uygulama PR'ı önce ağsız nokta-zamanı, bölme, null, istatistik, yayım ve korunan sınır testlerini içermelidir. CI yeşil ve yasaklı yeni çıktı alanı sıfır olmadan birleştirme yoktur.
