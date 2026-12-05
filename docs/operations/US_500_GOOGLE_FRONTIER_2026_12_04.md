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

## 5 Aralık 2026 — ABD 500 aday keşfi, ikinci paket

[Kaynak izleri ve sonuç](../evidence/us500-google-frontier-pass02-2026-12-05.json): 58 iz incelendi (54 yeni, dört geçici erişim hatası yeniden denendi). 54 yeni şirket araştırma adayı oldu; 4 kayıt bu pakette dışarıda kaldı. Nedenler: quote_or_submission_unavailable: 1, bank_or_insurance_policy: 1, entity_type_review: 2. Birikimli sayı **296 araştırma adayı**, puan sayısı **101** olarak kaldı. Katılım onayı veya alım önerisi yok. Yeni takip kuyruğu 65 ham Google Finance izi; bunlar aday sayısına dahil değil.

Canlı Google Finance ve SEC kimlik kanıtı ile güncel resmi liste yalnız kaynak doğrulaması için kullanıldı. İlk 242 aday ve eski puanlar tekrar taranmadı. Ham sağlayıcı dosyaları yayımlanmadı. Sonraki adım: iki önceki kabul dosyasını tekilleştirmeye vererek yeni izleri tara; önceki geçici hataları ayrı tut ve Google Finance keşfini diğer sektörlerde genişlet.

## 5 Aralık 2026 — üçüncü aday paketi

[Doğrulama ve keşif kanıtı](../evidence/us500-google-frontier-pass03-2026-12-05.json). 65 yeni iz ve bir geçici kaynak hatası işlendi. **62** yeni araştırma adayı, birikimli **358** aday ve değişmeyen 101 puan kaydı. Yeni puan, uygunluk veya alım onayı yok. Dışarıda kalanlar: 4; nedenler: entity_type_review: 3, alcohol_or_tobacco_activity_review: 1.

Yeni kuyruk **76 ham iz**: 67 doğrulanan aday sayfalarından, 9 farklı sektörlerden seçilen 20 mevcut Google Finance şirket sayfasından. Yeni keşif SEC/Nasdaq dizininden yapılmadı; bu dizinler yalnız kimlik ve aktif adi hisse kontrolündeydi. Sıradaki çalışmada üç geçmiş paketi birlikte tekilleştir; sadece geçici kaynak hataları ayrı ele alınabilir.

## 5 Aralık 2026: ABD genişletme paketi 4

[Kaynak izleri ve doğrulama](../evidence/us500-google-frontier-pass04-2026-12-05.json). 76 yeni izden **65** araştırma adayı doğrulandı; birikimli **423 aday**, puanlı şirket sayısı **101**. 11 kayıt dışarıda: bank_or_insurance_policy: 7, entity_type_review: 3, investment_vehicle_or_activity_review: 1. Puan veya alım onayı eklenmedi.

Sonraki kuyruk **72 ham iz**: 70 yeni aday sayfalarından, 2 farklı sektörlerden 14 mevcut Google Finance şirket sayfasından. SEC ve Nasdaq Trader yalnız doğrulama kanıtı olarak kullanıldı. Geçmiş paketler ve mevcut puanlar değişmedi.

## 5 Aralık 2026: Beşinci ve altıncı ABD aday paketleri

[us500-google-frontier-pass05-2026-12-05](../evidence/us500-google-frontier-pass05-2026-12-05.json): 72 iz, 58 yeni araştırma adayı, birikimli 481, 14 ayrı bekletme.

[us500-google-frontier-pass06-2026-12-05](../evidence/us500-google-frontier-pass06-2026-12-05.json): 28 iz, 21 yeni araştırma adayı, birikimli 502, 7 ayrı bekletme.

500 araştırma adayı eşiği geçildi: birikimli 502. [Benzersiz aday ve kaynak dosyası](../evidence/us-500-research-milestone-2026-12-05.json). Bu, 500 şirketin puanlandığı ya da uygun bulunduğu anlamına gelmez. Sonraki kuyruk 63 ham iz; 101 şirket puanlı.
