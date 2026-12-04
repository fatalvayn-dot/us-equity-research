# ABD 500 aşaması: kaynaklı aday keşfi

200'lük liste ve mevcut finans/puan kayıtları olduğu gibi kalır.
Yeni aday yalnız Google Finance şirket sayfasındaki halka açık hisse
bağlantısından gelir. SEC dizini ve SEC şirket kaydı kimlik/faaliyet
kontrolü, Nasdaq Trader dizinleri ise yalnız aktif liste ve adi hisse
sınıfı kanıtı olarak kullanılır; bu kaynaklardan yeni sembol eklenmez.

İz, kaynak sayfası ve gövde SHA-256 ile tutulur. Doğrudan şirket sayfası
ve SEC CIK/sembol/borsa eşleşmesi, güncel resmi liste kaydı, adi hisse
etiketi ve SEC faaliyet sınıfı kontrol edilir. Banka/sigorta ve diğer
engeller araştırma ekine girmez. Katılımı belirsiz olmak taramayı
durdurmaz, fakat uygunluk ve alım kararı anlamına gelmez.

[İlk doğrulama ve sonraki aday kuyruğu](../evidence/us500-google-frontier-pass01-2026-12-04.json).
Bu dosya 500 kabulü veya 500 puanlama değildir. `accepted` yalnız
kimlik/sınıf kapısından geçen, henüz finansal puanı olmayan adaydır.
`held_out` aktif sayılmaz. `next_leads` önceki ve mevcut listelerle
tekilleştirilmiş ancak faaliyet kontrolü tamamlanmamış adaydır.
Bir sonraki çalışmada `--previous` ile önceki kabul edilmiş ve bekletilen kimlikleri
de tekilleştirme tabanına ekle; 200'lük değişmez listenin üzerine yazma.

Ağ erişimi olmadan tekrar doğrulama: `python -m scripts.google_finance_frontier`
komutuna 200 roster dosyası, Google Finance aday izleri JSON dosyası,
ham kanıt dizini ve `--as-of` zamanı verilir. Ham HTML ve SEC yanıtları
depoya yazılmaz. Kullanılan ham kanıtın URL ve özet değerleri çıktıda.

Geçici erişim hatası yaşayan adayı yeniden denemek gerekirse, önceki
çıktının sadece geçici hata satırını yeni aday girdisi yap ve o kimliği
önceki *bekletilenler* girdisinden çıkar; kesin dışlamaları yeniden açma.

## 200 listesindeki finans kuyruğu

[Arşiv yeniden kullanım eşlemesi](../evidence/us200-archive-reuse-2026-12-04.json)
34 bekleyen adaydan 17'si için mevcut, tarihli ve sembol + CIK eşleşen
finans girdilerini buldu. Bunlar yeni veya güncellenmiş puan değildir.
Diğer 17 adayda aynı taramada yeniden kullanılabilir arşiv bulunmadı.
Kalan çalışmada yeniden kullanım eşlemesini kontrol et ve 17 satırın
tüm verisini refleks olarak yeniden indirme. Eski 200 listesinin dosya
içeriği ve skorları değiştirilmedi.

İlk 49 aday arasından **42** şirket kimlik/faaliyet ön kontrolünü geçti ve
puanlanmamış araştırma adayı oldu. 200 temel kayıt + 42 yeni aday, **242**
araştırma adayı eder. Yedi kayıt dışarıda: dört kaynak zaman aşımı, bir
banka/sigorta kuralı (ELV), bir faaliyet tipi (ASND) ve bir adi hisse
etiketi yetersizliği (TT). Sonraki 54 Google Finance izi henüz sayılmadı.
