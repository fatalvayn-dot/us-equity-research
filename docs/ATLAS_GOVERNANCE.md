# Atlas — Yetkili Çalışma ve Geliştirme Politikası

**Durum:** Yetkili politika önerisi; bu dosya PR ile ana dala alındığında önceki çelişen Atlas geliştirme kurallarının yerine geçer.  
**Kapsam:** `fatalvayn-dot/us-equity-research` deposundaki Atlas ve onun kullandığı araştırma altyapısı.  
**Dil:** Operatör raporları Türkçe; kod, API alanları, kaynak etiketleri ve makine sözleşmeleri özgün dilinde kalır.

## 1. Yetki ve öncelik

1. Bu belge Atlas için tek yetkili çalışma politikasıdır. Eski belgelerdeki çelişen geliştirme, kabul, puan ağırlığı veya aşama sırası hükümleri geçersizdir.
2. Çelişki halinde sıralama: güvenlik ve veri bütünlüğü → bu politika → modül sözleşmesi → eski doküman.
3. Ana depo `fatalvayn-dot/us-equity-research` olarak kalır. `fatalvayn-dot/radar-agent` bu çalışmanın kapsamı dışındadır; değiştirilmez veya silinmez.
4. Çalışan V1, 667 sembollük evren kanıtları, mevcut karar kayıtları, Kapanış Defteri, Journal, Watchdog, V1 defterleri ve `private-snapshot.cms` korunur. Bunlar için açık ve ayrı bir migrasyon planı, doğrulama ve geri dönüş yolu olmadan değişiklik veya silme yapılamaz.
5. Hiçbir kural, PR sayısını, test sayısını veya belge sayısını başarı ölçütü yapmaz. Başarı çalışan davranış ve kanıtla ölçülür.

## 2. Geliştirmeyi bloke etmeyen mühendislik akışı

1. Bağımsız modüller ve şirketler paralel geliştirilebilir. Bir modülün tamamlanması, bağımlılığı olmayan diğer modüllerin başlaması için ön koşul değildir.
2. Gerçek bağımlılık varsa yalnızca bağımlı iş bekler. Bağımlılık grafiği kod veya görev tanımında açıkça belirtilir; varsayılan olarak bütün sistem birbirine bağımlı sayılmaz.
3. Her şirketin veri, kimlik, katılım, finansal analiz, değerleme, risk ve karar durumu ayrı tutulur. Tek semboldeki hata bütün evreni durdurmaz.
4. Hata mümkün olan en dar kapsamda izole edilir: sembol, alan, kaynak, modül, koşu veya defter. Yalnız bütünlüğü etkileyen hata ilgili bütünlüğün kapsamını durdurur.
5. Bir kaynak geçici olarak bozulduğunda diğer bağımsız ve izinli kaynaklar/şirketler çalışabilir. Kaynak sırası ve veri semantiği ihlal edilemez.
6. Bir oturumda tek ana iş kuralı kaldırılmıştır. İşler bağımlılık, risk ve kullanılabilir kapasiteye göre bölünür; küçük ve bağımsız işler paralel yürütülebilir.
7. Yeni özellik eklemeden önce mevcut kod, arayüz ve veri sözleşmeleri incelenir. Aynı işi yapan ikinci altyapı gerekçesiz oluşturulmaz.
8. Geliştirme hedefi önce çalışan dikey dilimdir: veri al → doğrula → analiz et → sonucu üret → kaydet → raporla. Tüm evren veya bütün sektörler hazır olana kadar çalışan modüller bekletilmez.
9. Prova, sentetik test, gerçek veri entegrasyonu ve yatırım performansı ayrı kabul sınıflarıdır. Birinin başarısı diğerinin kanıtı değildir.
10. Başarısız bir modül diğer modüllerin teknik kabulünü geçersiz kılmaz; ancak ona bağlı yatırım kararı veya yayın açıkça engellenir.

## 3. Test, PR ve kabul standardı

1. Her davranış değişikliği için önce hatayı/istenen davranışı gösteren test yazılır (RED → GREEN → REFACTOR).
2. Test kapsamı değişiklik riskine göre seçilir; her PR'da tüm sistemi ve gerçek piyasa bağlantılarını çalıştırma zorunluluğu yoktur.
3. Dokümantasyon değişikliği içerik/bağlantı kontrolü; saf hesaplama birim/regresyon; veri eşleme kaynak sözleşmesi; ağ/DB/defter değişikliği entegrasyon, hata ve tekrar testleri gerektirir.
4. Finansal hesaplama, karar, tarih kesimi, veri kaynağı, kimlik veya kayıt bütünlüğü değişikliklerinde ilgili regresyon testleri zorunludur.
5. Gerçek servis testi yalnız dış servis davranışını doğrulamak gerektiğinde ve mevcut izin/kota ile yapılır. Sentetik test gerçek servis kanıtı gibi etiketlenemez.
6. Testler değişiklik öncesi ve sonrası anlamlı biçimde seçilir. Değişiklik yokken aynı testi tekrar çalıştırmak kabul koşulu değildir.
7. PR küçük, tek amaçlı ve geri alınabilir olmalıdır. Birbirinden bağımsız işleri tek PR'da birleştirmek zorunlu değildir.
8. PR açıklaması değişikliği, riskleri, test kanıtını, canlı doğrulama gereksinimini ve geri dönüş yöntemini belirtir.
9. Merge öncesi ilgili CI zorunludur. Merge sonrası ana dal doğrulaması yalnız ilgili workflow ve değişiklik riskine göre yapılır.
10. Açık/başarısız eski PR'lar otomatik olarak tekrar çalıştırılmaz, birleştirilmez veya kapatılmaz. Önce benzersiz katkısı ve bağımlılıkları incelenir.
11. “Tamamlandı” ifadesi yalnız commit/PR, test sonucu, workflow veya gerçek çıktı ile destekleniyorsa kullanılır.
12. Güvenlik, erişim yetkisi, veri lisansı, ücretli servis veya gerçek işlem gerektiren adımlar kullanıcı onayı/uygun yetki olmadan başlatılmaz.

## 4. Veri bütünlüğü — değiştirilemez korumalar

1. Veri uydurulmaz; eksik veya bilinmeyen değer sıfır yapılmaz.
2. Gerçek sıfır, eksik, desteklenmeyen, erişilemeyen, çelişkili ve eski veri ayrı statülerdir.
3. Her finansal gözlemde şirket kimliği, kavram, muhasebe tanımı, dönem, para birimi, birim/ölçek, kaynak, kaynak URL'si, yayın/erişilebilirlik zamanı ve edinim zamanı korunur.
4. Dönem, para birimi, ölçek, hisse sınıfı veya muhasebe anlamı uyuşmayan değerler birleştirilmez.
5. Karar anından sonra erişilebilir olan bilgi geçmiş kararın girdisi yapılamaz. Yayın zamanı ve sistemin edinim zamanı ayrı denetlenir.
6. Kaynak sırası maliyet/verimlilik için kullanılabilir; fakat “ilk geçerli yanıt her zaman doğrudur” anlamına gelmez. Kritik alanlarda bağımsız doğrulama gerekir.
7. Kaynak başarısızlığı veri yokluğu veya finansal kötüleşme olarak yorumlanamaz.
8. Ham fiyat, hacim, piyasa değeri, ham sağlayıcı yanıtı, mutlak hedef/fair value ve yasaklanmış ham alanlar yeni rapor, log, artifact veya özetlere eklenmez. İzinli türetilmiş metrikler ve kaynak kanıtı kullanılır.
9. API anahtarları, tokenlar ve kişisel erişim bilgileri kaynak koduna, loglara, fixture'lara veya raporlara yazılmaz.
10. Gerçek emir, kaldıraç, marjin, opsiyon, vadeli işlem veya kullanıcı adına yatırım işlemi yapılmaz.

## 5. Şirket ve modül bazlı ilerleme

1. Araştırma evreni, kohort, sektör grubu ve yatırım kararı ayrı kavramlardır.
2. 667 sembollük V1 evreni, 25 şirketlik pilot ve 100 şirketlik deney ayrı sürüm ve kabul kapsamlarıdır. Birinin kanıtı diğerine otomatik taşınmaz.
3. Bir şirketin eksik kritik olmayan alanı diğer şirketleri ve o şirketin bağımsız analizlerini durdurmaz.
4. Her modül `ready`, `partial`, `blocked`, `unsupported`, `stale`, `conflict` gibi açık durum üretir. Durumlar sessizce “başarılı”ya çevrilmez.
5. Ön araştırma mevcut güvenilir verilerle yapılabilir. Derin analiz ve yatırım kararı için ilgili sektörün kritik girdileri zorunludur.
6. Bir veri alanının eksik olması, otomatik şirket dışlama gerekçesi değildir. Yalnız ilgili hesaplama veya karar güvenini sınırlar.
7. Kimlik, yasal enstrüman türü, aktif kotasyon veya kritik finansal kanıt belirsizse ilgili onay kapısı kapalı kalır.
8. 25 ve 100 şirket deneyleri ana 667 evreninin kabulünü bloke etmez; ana evrenin verileri de pilot başarısı olarak gösterilmez.

## 6. Yatırım uzmanı ve 100 puanlık modelin yetkisi

1. 100 puanlık mevcut dağılım (finansal güç 20, değerleme 20, büyüme 20, kârlılık 15, nakit akışı 15, risk 10) yalnızca başlangıç hipotezidir; değişmez anayasa değildir.
2. Atlas'ın yatırım uzmanı/model yöneticisi; kanıt, sektör ihtiyaçları, ölçüm hataları, piyasa rejimi ve kullanıcı hedefleri doğrultusunda kriterleri, ağırlıkları, eşikleri, yorumları ve sektör modellerini güncelleme yetkisine sahiptir.
3. Bu yetki; yeni kriter ekleme/çıkarma, ağırlıkları değiştirme, sektör bazlı alt modeller oluşturma, bir metriği yardımcı veya zorunlu yapma, risk veto koşulları koyma ve puan-karar eşlemesini değiştirmeyi kapsar.
4. Her sektör için ayrı kriter seti, oran tanımı, normalizasyon, eşik, ağırlık ve kritik riskler belirlenebilir. Aynı oran her sektörde aynı anlamda kullanılmak zorunda değildir.
5. Banka, sigorta, REIT, emtia/deniz taşımacılığı, yazılım, yarı iletken, sağlık, tüketim, sanayi ve enerji gibi sektörler kendi ekonomik ve muhasebe dinamiklerine uygun modellerle ele alınır. Uygun model yoksa genel model zorla uygulanmaz.
6. Model değişikliği için gerekçe, kanıt, kapsam, sürüm, önceki-yeni sonuç farkı ve beklenen yan etki kaydedilir.
7. Model yöneticisi araştırma ve öneri aşamasında otonomdur. Üretimde kullanılan modelin değişimi sessiz/geriye dönük yapılamaz: yeni sürüm oluşturulur, önceki kararlar korunur, eski ve yeni model karşılaştırılır, ileriye dönük gözlem ve regresyonla doğrulanır.
8. Öğrenme döngüsü; sonuçları ölçer, hata türlerini sınıflandırır, kriter/ ağırlık/yorum önerir, challenger sürümünü sınar ve kanıt yeterliyse champion sürümüne terfi ettirir. Yetersiz örneklemde değişiklik “öneri” olarak kalır.
9. Model, kendi tahminlerini kendi başarısının kanıtı sayamaz. Zaman kesimi, örneklem sızıntısı, hayatta kalma yanlılığı, sektör/şirket yoğunlaşması ve piyasa rejimi etkileri kontrol edilir.
10. Ağırlıklar toplamı, puan ölçeği, eksik veri davranışı ve sektör normalizasyonu her model sürümünde açıkça tanımlanır. Ağırlıklar 100'e normalize edilebilir; toplamın 100 olması tek başına kalite kanıtı değildir.
11. Puan, yatırım kararı değildir. AL/TUT/SAT/BEKLE kararı değerleme, finansal kalite, risk, katılım uygunluğu, zaman ufku ve veri güveniyle birlikte verilir.
12. Katılım uygunluğu belirsizse sistem şartlı araştırma yapabilir; uygunluk teyit edilmeden AL kararı veremez.
13. Yatırım performansı yalnız yeterli olgunlaşmış ileriye dönük gözlemlerle değerlendirilir. Sentetik veya aynı eğitim verisindeki sonuçlar başarı kanıtı değildir.
14. Kullanıcı hedefleri ve yasakları (kaldıraçsız, gerçek işlem yok, katılım filtresi vb.) model optimizasyonuyla kaldırılamaz.

## 7. Kabul kapıları — yalnız gerçek riskte

1. Teknik kabul: kodun tanımlı davranışı testlerle doğrulanmıştır.
2. Veri kabulü: gerçek kaynak ve alan kapsamı doğrulanmıştır.
3. Araştırma kabulü: analiz/puan/karar mantığı kanıt ve sektör tanımlarıyla tutarlıdır.
4. Performans kabulü: yeterli ileriye dönük sonuçlarla ölçülmüştür.
5. Bir kabul türü diğerinin yerine geçmez.
6. Bir modül teknik olarak kabul edildiğinde bağımsız modüller ilerleyebilir. Yalnız o modülün çıktısına bağlı karar/yayın bekler.
7. 100 şirket/IEX genişlemesi, 25 şirketlik pilotun veya ana araştırma sisteminin ilerlemesini bloke etmez.
8. Canlı erişim, özel gözlemci, sağlayıcı kotası ve özel kalıcı depo bulunmayan bir özellik “hazır” değil “altyapı/prova hazır, canlı kabul bekliyor” olarak etiketlenir.

## 8. Eski kural ve kalıntıların temizliği

1. Bu politika ana dala girdikten sonra çelişen eski kural metinleri yetkili kaynak olarak kullanılmaz.
2. Eski proje dokümanları, deney çıktıları, fixture'lar ve PR dalları içerik/bağımlılık envanteri çıkarılmadan topluca silinmez.
3. Silme öncesi her aday için: son referanslar, workflow bağımlılığı, test/fixture kullanımı, aktif defter veya kanıt içerip içermediği, başka PR'da benzersiz kod bulunup bulunmadığı kontrol edilir.
4. Yalnız doğrulanmış kopya, terk edilmiş geçici çıktı, artık çağrılmayan kod veya çelişen kural dokümanı silinir. Tarihli kanıt ve karar geçmişi silinmez.
5. `radar-agent`, 667 evren kanıtları, mevcut karar kayıtları, defterler ve `private-snapshot.cms` silme kapsamı dışındadır.
6. Eski PR kapatma/branch silme işlemleri içerik karşılaştırması sonrası ayrı temizlik PR/işi olarak yapılır. Açık PR'daki tekil katkı kaybolamaz.
7. Temizlik değişikliği ayrı PR olmalı; dosya silme listesi ve her silmenin gerekçesi PR gövdesinde bulunmalıdır.

## 9. Uygulama önceliği

1. Önce bu politika ve eski kural çatışmalarının çözümü.
2. Sonra mevcut 25 şirket pilotunun teknik zinciri ve gerçek veri kabulünün eksiklerini kapatma.
3. Paralel olarak katılım uygunluğu, finansal veri kapsamı ve sektör bazlı analiz/puanlama.
4. Ardından karar motoru, değiştirilebilir model sürümleri ve kalıcı karar günlüğü.
5. Sonra 100 şirket/IEX ölçek deneyi.
6. Son olarak uzun dönemli öğrenme/performans kabulü ve geniş evren otomasyonu.

Bu sıra bağımsız modüllerin paralel geliştirilmesini engellemez. Sıralama yalnızca gerçek bağımlılık ve canlı yayın yetkisi içindir.

## 10. Bitti tanımı

Bir iş ancak aşağıdakilerden kendisi için geçerli olanlar sağlandığında tamamdır:

- Kod/doküman ana dala alınmış veya açık PR olarak net biçimde tanımlanmış.
- İlgili testler çalıştırılmış ve sonuçları kayıtlı.
- Gerçek veri gerektiren iddia gerçek kaynak kanıtıyla desteklenmiş.
- Veri kapsamı, eksikler ve hata statüleri raporlanmış.
- Güvenlik ve gizlilik ihlali yok.
- Önceki çalışan davranışlarda regresyon yok.
- Geri dönüş yöntemi tanımlı.
- Tamamlanmayan canlı koşullar açıkça beklemede gösterilmiş.

**Bu politika hiçbir testin, gerçek veri kanıtının veya yatırım performansı doğrulamasının atlanmasına izin vermez; yalnızca bunların ilgisiz işlerin önünde gereksiz engel olmasını kaldırır.**
