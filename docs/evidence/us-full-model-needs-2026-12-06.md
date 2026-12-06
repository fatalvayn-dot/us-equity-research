# Tam puan engelleri ve sektör modülü ihtiyacı · 6 Aralık 2026

Yedi ilk kaynak/risk incelemesinin doğrulanmış engelleri aşağıda. Bunlar yeni hisse sınıfı incelemesinden **önceki sürümlü karşılaştırma**; incelemesi yapılmamış şirketlere engel/neden tahmin edilmedi. A-v2’de bu yedi şirketin beşi var; A-v2’de daha önce 5 tam puan var, kalan diğer 10 şirket bu yedi raporda yer almıyor. Öncelik: kontrol, sektör, pay sınıfı, diğer, fiyat. Bir şirket birincil sütunda bir kez, kesişimde birden fazla sınıfta sayılabilir.

| Neden | 7 inceleme birincil | 7 inceleme herhangi | A-v2’deki 5 inceleme birincil | A-v2’deki 5 inceleme herhangi |
|---|---:|---:|---:|---:|
| Sektör modeli yok | 3 | 3 | 1 | 1 |
| Çok sınıflı değerleme | 2 | 3 | 2 | 3 |
| Önemli kontrol zayıflığı | 1 | 1 | 1 | 1 |
| Düzeltilmiş fiyat geçmişi | 0 | 7 | 0 | 5 |
| Diğer kanıt/dönem/yönetim engeli | 1 | 4 | 1 | 2 |

## SEC SIC ile model sicili eşlemesi

666 puanlı şirketin 284’ünde mevcut kesin SIC modeli yok. A-v1’de 6, A-v2’de 4. Buradaki evren sayısına yalnız izleme puanlılar da dahildir; sıralanabilir şirketlerin sayısı ayrıca kaydedildi. Modelin yokluğu tek tek şirketlerde tam puan verilememesinin tek nedeni değildir. Yasaklı veya özel hukuki kapsamdaki araçlar, geliştirilecek model önceliği dışında tutulur.

| SIC | Sektör | Puanlı evren | A-v1 | A-v2 |
|---|---|---:|---:|---:|
| 3841 | Cerrahi ve tıbbi aletler | 21 | 0 | 0 |
| 7374 | Bilgisayar işleme ve veri hizmetleri | 8 | 1 | 1 |
| 8731 | Ticari fiziksel ve biyolojik araştırma | 5 | 1 | 1 |
| 4931 | Elektrik ve diğer hizmetler | 5 | 2 | 0 |
| 2870 | Tarım kimyasalları | 2 | 1 | 1 |
| 3350 | Demir dışı haddeleme/işleme | 2 | 1 | 1 |

En fazla şirketi kapsayan ilk yeni modül adayı **3841** (21 puanlı, 19 sıralanabilir). A ilerlemesinde en geniş kol **7374** (A-v2’de RDDT; 8 puanlı), ancak model tek başına fiyat veya diğer kapıları kaldırmaz. Mevcut kullanıcı dışlamaları gevşetilmedi ve yeni sektör modeli bu denetimde etkinleştirilmedi.

Kimlik eşlemesi SEC sınıflandırma kayıtlarından; tam tablo, kesişimler ve denetleme kapsamı [JSON kanıtında](us-full-model-needs-2026-12-06.json).

## Aynı gün: üç pay sınıfı kanıtı doğrulandıktan sonra

[Pay sınıfı kanıtı](us-reviewed-multiclass-zm-regn-rddt-2026-12-06.md) ile ZM, REGN ve RDDT için yalnız bu engel kaldırıldı. [Güncel sayım](us-full-model-needs-post-multiclass-2026-12-06.json): yedi eksik incelemenin birincil dağılımı sektör 3, fiyat geçmişi 2, kontrol 1, diğer 1, pay sınıfı 0. Bunların A-v2’deki beşinde birincil fiyat 2, sektör 1, kontrol 1, diğer 1. Fiyat geçmişi yedi incelemenin yedisinde ortak eksikti. Bu kapsam 15 bekleyen A adayının tümüne neden atamaz; onunun bu turda bireysel engel incelemesi yok.

Yeni modül geliştirmesi sırasında **öncelik 3841**; 7374 A sırasındaki özel bağımlılık olarak izlenir. 3841 hemen üretime alınmış sayılmaz; örnek ihraççı doğrulaması ve ayrı test gerekir.
