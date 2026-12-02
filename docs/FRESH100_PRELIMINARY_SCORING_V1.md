# Fresh100 ortak çekirdek ön puanlama v1

Yürürlük: 2026-12-02. Model kimliği: `fresh100-common-core-preliminary-v1`.
Bu sürüm, mevcut tam puanı değiştirmez. Tam puan kapılarından geçmeyen şirketlerde
yalnızca dönem ve para birimi uyumlu, kaynak izi bulunan gözlemlerle ön puan üretir.

## Kapsam ve ağırlıklar

Tam puan, mevcut sektör modeliyle altı bileşenin tümünün hesaplanmasıdır.
Ön puan, gözlenebilen bileşenlerin puan ağırlıklarını kullanır. Eksik bileşen
sıfıra çevrilmez ve ortalama ile doldurulmaz. Kullanılan ağırlıklar, şirket
satırında ilk 100 puanlık dağılıma göre gösterilir. Kapsam yüzdesi, kullanılan
orijinal ağırlıkların toplamıdır. Kapsam <%50 ise güven `düşük`, %50–79 ise
`orta`, %80 ve üzeri ise `yüksek` olarak yazılır.

Ön puan için sektör modeline ihtiyaç yoktur. Kârlılıkta dönem uyumlu faaliyet,
net veya brüt kâr marjlarından mevcut olanı kullanır; seçilen marj türü ve
XBRL tanımları kaydedilir. Finansal güç için toplam ve kısa vadeli bilanço
oranlarının tamamı; nakit akışı için aynı döneme ait faaliyet nakdi, yatırım
harcaması ve gelir; büyüme için aynı gelir tanımıyla önceki dönem; değerleme
için nakit akışı, fiyat ve bildirilen hisse adedi gerekir. Risk bileşeni,
finansal inceleme tamamlandığında tam puanlanır. Yıllık piyasa geçmişi varsa
oynaklık ve likidite alt bileşenleri 5/10 ağırlıkla kullanılabilir. Bu da
yoksa doğrulanmış beş seanslık kotasyon yalnızca likiditenin 2/10 ağırlığını
üretir; bayrakta kısa gözlem penceresi açıkça yazılır.

İki yıllık dönem, para birimi veya tanım uyuşmuyorsa bileşen hesaplanmaz.
İşlem bazlı Yahoo verisi, SEC verisi yok diye otomatik kabul edilmez; alana
bağlı açık tanım ve dönem uyumu aranır. Mevcut toplayıcıda Yahoo kapsamı
sınırlıdır ve bu sınır rapordaki eksik alanlara yansır.

## Eleme ve risk

Bu sürümde puanlamadan kesin çıkarma yalnızca banka ve sigorta faaliyetidir.
Negatif öz sermaye, eksik finansal veri, sektöre özgü model eksikliği, fiyat
geçmişi ya da hisse adedi yokluğu eleme değildir. Negatif öz sermaye risk
bayrağıdır. Katılım ve alkol faaliyet incelemesi sonuçlanmamışsa şirket
elenmez; ilgili risk bayrakları görünür ve skor yatırım uygunluğu anlamına
gelmez. Gerçek emir, kaldıraç, ücretli API veya ücretli LLM kullanımı yoktur.

Hiçbir sayısal finansal veya piyasa bileşeni gözlenmiyorsa dürüst bir sayısal
puan üretilemez. Bu satır `unscored` olarak kalır; eksik veriden 50/100 gibi
varsayılan puan türetilmez. Fresh100 kabul ölçütü böyle bir satır varsa
sağlanmamış sayılır ve kaynak/kimlik düzeltmesi gerekir.

## Sınırlamalar ve değişiklik kaydı

Paylaşılan marj eşikleri hipotezdir; geçmiş başarı testiyle doğrulanmamıştır.
Tam puan mevcut sürümünü kullanır; ön puan model kimliği satır bazında ayrı
kaydedilir. Katılım uygunluğu, gelir kaynaklarının faaliyet bazlı tasnifi,
hisse sınıfı ve tüm sermaye değişiklikleri bu skorda onaylanmış sayılmaz.

- v1 (2026-12-02): sektör dışı ve eksik veri için ağırlıkları yeniden ölçekleyen
  ortak çekirdek ön puan eklendi; `companies.csv` dışa aktarımı ve skor
  kapsam/güven/risk alanları eklendi. Uzun dönem geçmişi olmayan satırlarda,
  uygun kotasyon varsa 5 seanslık likidite 2/10 risk ağırlığıyla işaretli
  olarak kullanılabilir. Fresh100 listesindeki XOM CIK eşleşmesi
  ana şirket CIK'i `0000034088` olarak düzeltildi; aday ticker kümesi değişmedi.
