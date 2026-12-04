# ABD evreni: ayrı beş şirketlik ilk genişleme

[Ek aday dosyası](../../data/expansion/us-expansion-01-2026-12-04.json):
ENSG, EXP, GGG, MLI, TREX. Şirket sayfaları Google Finance'ten
açıldı (5/5 HTTP 200, başlıkta sembol eşleşti); SEC dizininde beş sembolü
CIK ve borsa ile eşleştirdik. SEC aday keşfi için kullanılmadı.
Ham yanıtlar depoya eklenmedi; URL, başlık ve SHA-256 izleri dosyada.

Fresh100 ve daha eski 100 şirket, sembol ve CIK bazında kesişim olmadan
korundu. Fresh100 + yeni grup **105 aday kaydı** eder; eski 100 arşiv
ayrı kalır. Bu sayı 105 puan veya uygunluk demek değildir.
Yeni beş şirket ayrı işlenecek; katılım belirsiz, alım onayı yok.
Ayrıntılı faaliyet ve mali uygunluk denetimi yalnız alım değerlendirmesine
ulaşan adaylar için zorunludur.

İlk kabul: iki yerel test yeni adayların ayrılığını, eski kohortların
hash'lerini, kaynak bağlantılarını ve katılım/alım koşulunu doğruladı.
Sıradaki kabul: mevcut finans ve puan hattında yalnız bu beş kimliğin
sonucunu kanıtla, ön puanı ve eksikleri açık işaretle. Sonraki grubu
yalnız ilk küçük sonuç incelendikten sonra genişlet.

## İlk ayrı puan sonucu

[Makine okunabilir kanıt](../evidence/us-expansion-01-financial-preliminary-2026-12-04.json):
5/5 finansal ön puan, tam puan 0; 49 doğrulanmış finansal veri alanı.
Fiyat isteği ortamın erişim politikası nedeniyle çalışmadı. Yeni ağ isteği
yapmadan arşivdeki doğrulanmış SEC finans girdileriyle mevcut ön puan
modeli çalıştırıldı. Piyasa fiyatı, değerleme ve dönem karşılaştırması
bu sonuca girmedi. EXP'nin özgün belge dönem ayrıştırması geçmedi.
Veri kapsamı %15–60; %15 veya %45 veriyle üretilen 100 ön puan tam not
ya da sıralama değildir. Alım onayı yok. Bu çalışma Fresh100'ü değiştirmedi.

Sıradaki iş: erişilebilir ve doğrulanabilir fiyat kaynağı ve özgün dönem
kanıtı, önce bu beş adayla ve yeniden finans taraması başlatmadan.
