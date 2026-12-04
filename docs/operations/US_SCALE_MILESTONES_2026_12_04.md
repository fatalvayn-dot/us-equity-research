# ABD radar ölçeği: 200 → 500 → 1.000 → 2.000

[İlk 200 benzersiz aktif araştırma adayı](../../data/expansion/us-200-research-roster-2026-12-04.json),
sembol ve SEC CIK bazında tekil. Fresh100'den 96 şartlı araştırma kaydı,
önceki ayrı partiden 5, arşivden 83 ve Google Finance'ten 16 yeni aday
alındı. SEC güncel kimlik eşlemesi 200/200. Bilinen 15 dışlama ve faaliyet/
kimlik kanıtı bekleyen 6 aday 200'e dahil değil. Katılım onayı 0.

200'ün mevcut durumu: 8 tam puan, 93 ön puan, 65 arşiv finansal kanıtı
(güncel puan değil), 34 finansal kanıt kuyruğu. Arşiv kanıtı değerlendirilmeden
güncel kabul edilmez. 200 bir araştırma evrenidir; 200 tamamlanmış puan
veya 200 uygun şirket değildir.

- Dış kilometre taşları 200, 500, 1.000, 2.000. Sonraki sayılar erişilen ve
  doğrulanan aday sayısına bağlıdır. Beşli teslim tekrarı yok.
- Dahili çalışma: en çok 100, varsayılan 25 yeni kimliklik toplu paket.
  Her çalışmada sembol+CIK doğrulanır; kanıtlı biten kayıt çıkartılır,
  paket sırası sabit kalır. Fresh100 ve mevcut puanlar tekrar koşturulmaz.
- Yeni şirket keşfi Google Finance; SEC kimlik ve finansal bilgiyi doğrular.
  Sonraki ölçek için aynı 200 kayıt korunur; yalnız net ilaveler işlenir.
- İlk 34 adayın varsayılan planı 25 + 9. 65 arşiv kanıtı yeni fiyat/puan için
  ayrı doğrulama gerektirir. Sonraki 500 aday keşfi bu sırada ilerleyebilir.
  AL öncesinde ayrıntılı katılım ve faaliyet kanıtı zorunlu.

Plan çıkarmak için (ağ isteği yapmaz):

```sh
PYTHONPATH=src:. python -m scripts.plan_us_scale \
  data/expansion/us-200-research-roster-2026-12-04.json
```

Doğrulanmış tamamlanan kimlikleri `--completed` ile ver. Yeni aşama bir
adaya yeniden veri çekmek yerine mevcut SEC kanıtını kullanabildiği
ölçüde kullanmalıdır.
