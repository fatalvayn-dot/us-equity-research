# Finansal ön puan v2: en az iki kanıtlı bileşen

Yeni ABD araştırma koşuları `fresh100-common-core-preliminary-v2` kullanır.
İki ayrı hesaplanabilir çekirdek bileşen olmadan toplam puan ve sıralama yazılmaz.
Tek bileşen kendi kanıtıyla görünür; gözlenen kapsam sıfırlanmaz.
Hiç bileşen yoksa `no_observable_core_component`, tek bileşen varsa
`insufficient_supported_components` kaydedilir. Kanıtla hesaplanan sıfır
gerçek bir gözlemdir; eksik verinin yerine sıfır yazılmaz. Finansal risk
incelemesinin yokluğu tek başına bir risk puanı sağlamaz.

V1 arşivi değişmez ve yeniden oynatma özgün modeli açıkça kullanır.
Canlı toplu puanlama önbelleği kaynak özeti ve model sürümü ikisi de
eşleşmeden kabul edilmez. Önceden korunmuş V1 puanlarının adedi, V2
puan sayısı olarak raporlanmaz. Eski aday evreninin yeniden sayımı:
584 doğrulanmış, 8 tam, 457 ön ve 119 puansız
(95 tek bileşen, 15 doğrulanmamış yıllık USD dönemi, 9 bileşen yok).
Bu sayım yeni bir tarama ya da V2 ile alınmış yeni canlı fiyat değildir.

Hisse sınıfı değerleme kanıtı yoksa finansal bileşenler yine çalışabilir;
doğrulanmış ihraççı kimliği ve kabul edilmiş aday kaydı gereklidir.
Hızlı katılım elemesi keşifle aynı dar birincil SEC faaliyet kuralını
kullanır; geniş sektör işaretleri tek başına eleme değildir. Negatif
özsermaye tek başına kesin dışlama sayılmaz. Ön puan yatırım onayı,
tam değerleme veya katılım teyidi değildir. Puansız kuyruk için haftalık
hedefli kaynak denemesi ayrı işletim adımıdır; arşivi baştan taramayın.
