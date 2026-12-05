# ABD ileri test: bağımsız kıyas raporu

Kullanım:

```bash
PYTHONPATH=src python scripts/forward_benchmarks.py \
  --journal journal.jsonl \
  --as-of 2026-12-08T02:00:00+03:00 --out forward-benchmarks.json
```

Defterin hash zinciri okunur; geçmiş kayıt eklenmez, düzeltilmez veya
silinmez. Çıktı ayrı ve yeni, salt okunur dosyaya yazılır. Vadesi gelmemiş kayıtlar sonuç
kanıtı sayılmaz. Piyasa kanıtı olmadan da ilk koşunun `nothing_matured_yet`
çıktısı üretilebilir. Vadesi gelmiş fakat fiyat kanıtı yoksa sonuç
`market_evidence_missing`; bazı ölçümler eksikse `evaluation_report_partial`.
`evaluated_count` fiyatı olanları, `fully_compared` iki kıyaslı kayıtları sayar.

İleri veri sağlayıcısının onaylı düzeltilmiş veri paketini `--market` ile verin.
Beklenen kök alan `source_verification: reviewed_adjusted_bundle`, `symbols`
sembolden günlük satır listesine eşler. Satırda `date`, pozitif `close`,
`adjustment: splits_and_dividends`, `source_url`, `source_sha256`, `currency: USD`
bulunur. `high`/`low` aynı düzeltme serisinde sınırlar; kararın referans fiyatı
günün ayarlanmamış kapanışı `raw_close` ile kanıtlanırsa hedef o serinin
bazına dönüştürülür. Kapanışın bir hedefi geçtiği pozitif kanıt olabilir;
eksik gün içi aralıkla “değmedi” denmez. Kaynak işareti bir doğrulama makbuzu
yerine geçmez: sağlayıcı düzeltmesi ve ham kaynak hash'i paketi hazırlarken
bağımsız doğrulanmalıdır. Otomatik veri beslemesi bu değişiklikte yoktur.

Takvim, borsanın onaylı tarih aralığından alınır. Tüm getiriler yayın anından
kesin olarak sonraki ilk normal kapanıştan başlar (`evaluate_adjusted_shadow`).
Kıyaslar aynı zaman aralığındaki SPY ve aynı seanstaki puan anlık
görüntülerinin tamamından eşit sayılı 1.000 örneklemedir (sabit tohum
20261205, her portföyde geri koymadan). Eksik fiyatlı evreni sonradan
ayıklayarak rastgele portföy kurulmaz. Brüt ve %0,2 işlem maliyetli getiri
hem gözlemler hem kıyaslarda görünür. Muhafazakâr başarı kıyası, maliyetli
hipotezi brüt kıyas getirileriyle karşılaştırır. İki fazla getiri de
pozitif olmalıdır; hedefe temas tek başına başarı değildir. Gelir,
satım/izleme etiketleri dahil dayanak hissenin getirisi olarak okunur;
açığa satış veya emir üretilmez.

Beşlikler yayım skorlarıyla sabitlenir; çok düşük güvenli salt izleme
satırları sıralama beşliklerine girmez. Çıktı gerçekleşen beşlik sayısı,
kapsamı ve üst-alt net getiri farkını içerir. Orijinal karar hipotezi
izlenir; eklemeli düzeltmeler orijinal yayımı yeniden yazmaz. Kurgusal test
sonuçları canlı ölçüm olarak kullanılamaz.

## Bağımsız aylık örnek

Yalnız NYSE'nin ayın ilk işlem gününde gerçekten yayımlanan, doğru
`kohort_tarihi`, `puan_hesap_tarihi` ve sıfır dolgulu SEC CIK taşıyan kayıtlar
başarı hesabına alınır. İlk canlı yayın ayın açılışından sonraysa kayıt defterde
kalır ama o ayın istatistiğine geriye dönük katılmaz. Giriş fiyatı yine gerçek
yayım anından sonraki ilk kapanıştır. Sonraki günlük kayıtlar ve eksik eski
satırlar fiyat/hedef tanısı gösterebilir, fakat fazla getiri, beşlik veya
30 karar sayısına eklenmez. Daha geç bir ayda hisse sembolü değişse de aynı
CIK'in ilk uygun kaydı, olay türü ve vade başına yalnız bir kez sayılır.
Çok düşük güvenli yalnız-izleme notları çıkarıma girmez.

`etkin_ornek_sayisi`, her vade ve olay türü için ayrı CIK adedi verir: uygun
kayıt, düzeltilmiş fiyatla olgunlaşmış kayıt, iki kıyası da tamamlanan kayıt.
Bu sayımlar ham `evaluated_count` değildir, vadeler birbirine eklenmez.
Rastgele kıyasın aynı tarihteki tekil CIK'li karşılaştırma havuzu yeni bir
etkin örnek sayılmaz. `independent_decision_threshold_met` ancak aynı vadede
30 ayrı, olgunlaşmış ve iki kıyası da kanıtlanmış karar varsa doğrudur.
Bu eşik öğrenmenin yalnız bir ön koşuludur; ağırlık değişmez ve CIK tekilliği
tek başına ekonometrik bağımsızlık kanıtı değildir.
