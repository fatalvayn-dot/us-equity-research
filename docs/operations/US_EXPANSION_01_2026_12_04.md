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
