# 6 Aralık, tur 11: çekirdek-tam ve ağırlıklı sektör önceliği

## Dondurulmuş öncelik hesabı

A: 20; puanlı ABD evreni: 666; sıralanabilir: 549; ilk dilim: aynı A-v2 eşitlik kuralıyla ilk 110 (%20 yukarı yuvarlandı). Her SIC için **puanlı şirket sayısı × (SIC’in A içindeki payı + SIC’in ilk dilimdeki payı)**; eşitlikte daha geniş puanlı erişim, sonra SIC kodu. A aynı zamanda ilk dilimin içindedir: bu, A üyeliğini özellikle ağırlıklandırır ve iki listenin bağımsızlığına dair iddia içermez. Banka, sigorta ve özel yatırım araçları için model önerilmez.

| Sıra | SIC | Sektör | Puanlı / sıralanabilir | A payı | İlk dilim payı | Öncelik |
|---:|---|---|---:|---:|---:|---:|
| 1 | 7374 | Bilgisayar işleme ve veri hizmetleri | 8 / 8 | 1/20 (%5) | 3/110 (%2,73) | 0,61818 |
| 2 | 3841 | Cerrahi ve tıbbi aletler | 21 / 19 | 0/20 | 2/110 (%1,82) | 0,38182 |
| 3 | 8731 | Ticari fiziksel ve biyolojik araştırma | 5 / 4 | 1/20 (%5) | 1/110 (%0,91) | 0,29545 |
| 4 | 3350 | Demir dışı haddeleme/işleme | 2 / 2 | 1/20 (%5) | 2/110 (%1,82) | 0,13636 |
| 5 | 2870 | Tarım kimyasalları | 2 / 2 | 1/20 (%5) | 1/110 (%0,91) | 0,11818 |
| 6 | 3561 | Pompa ve pompalama ekipmanı | 5 / 3 | 0/20 | 2/110 (%1,82) | 0,09091 |
| 7 | 4931 | Elektrik ve diğer hizmetler | 5 / 4 | 0/20 | 2/110 (%1,82) | 0,09091 |

İlk araştırma modülü adayı **7374**. Bu ağırlıklı öneri önceki sırf erişim tablosunu geriye dönük değiştirmez. Modül bu aşamada etkinleştirilmedi. [Tam sıralama ve kaynaklanmış sayılar](us-core-full-priority-round11-2026-12-06.json.gz).

## Çekirdek-tam, mevcut araştırma ve engeller

Çekirdek-tam yalnız açık V3 araştırma parametresiyle açılan, ayrı sıralı ve en çok orta güvenli bir hipotezdir. Altı doğrulanmış bileşen, dokuz SEC finansal kalemi ve karşılaştırılabilir önceki gelir, aynı borsa/pay/doğrudan fiyat değerleme doğrulaması, yeterli ve bölünme kontrolü yapılmış düzeltilmiş fiyat geçmişi aynen gerekir. Faaliyet kârı / gelir için genel araştırma eşiği %25 / %15 / %8 / ≥0, sırasıyla 15 / 10 / 5 / 2 puandır; sektöre özgü kalibrasyon iddiası yoktur. Kesin dışlama, finans/shell/fon gibi uygun olmayan yapı, kritik mali durum ve yakın SEC iflas/denetçi/güvenilemezlik veya geç bildirim kapıları gevşemez. Nitel risk/katılım belirsizse olumlu karar oluşmaz. Bayrak: **no_sector_model**. Canlı karar, puan girdisi ve V1’e yazılmaz; mevcut sektör tam puanı ve sıralaması değişmez.

Yedi belgeli önceki incelemede, çok sınıflı kanıt güncellemesinden sonra sektör-tam açısından birincil engeller: sektör 3, fiyat 2, kontrol 1, diğer 1. Örtüşmeli: fiyat 7, sektör 3, kontrol 1, diğer 4. Sektör modeli eksik olan üçü (RDDT, WEC, PEG) için çekirdek-tam niyetiyle **sektör kapısı** ayrıştırıldı, ancak üçü de doğrulanmış düzeltilmiş fiyat geçmişi kapısında kaldı; WEC ve PEG’de ayrıca finansal girdi eksikleri var. Böylece çekirdek-tam rotasının birincil engelleri **diğer 2, fiyat 1**; örtüşmeli **fiyat 3, diğer 2**. **0 gerçek yükseltme.** Bu, belgelenmiş engellerin yeniden sayımıdır, canlı veya yedi şirketlik tam tekrar koşusu değildir. 8 Aralık canlı kabulünden önce V1 belgeleri değişmedi.

SIC modülü doğrulanıp yayımlandığında aynı şirketin sektör-tam puanı ayrı model sürümü, tarih ve girdi parmak iziyle yeniden hesaplanır. Önceki çekirdek-tam kanıtı üzerine yazılmaz. 8 Aralık kabulinden önce canlı akışa veya dondurulmuş puan girdisine bağlanmaz.
