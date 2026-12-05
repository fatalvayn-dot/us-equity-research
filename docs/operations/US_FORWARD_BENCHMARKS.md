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

## Bileşen ağırlığı için altı olgun aylık kohort

Aynı vadede her olgun aylık kohort için yayımdaki puan ile ayarlı ileri
getirinin bağlarda ortalama sıra kullanan Spearman korelasyonu yazılır.
Yalnız aynı giriş ve bitiş seansını paylaşan, puanı ve ayarlı getirisi eksiksiz
tekil ihraççılar kanıta alınır. Aynı vadede en az altı olgun kohort, her
olgun kohortta hesaplanmış korelasyon ve kohortların yarısından fazlasında
pozitif işaret gerekir. Sıfır pozitif değildir. Vade dolmuş ama eksiği olan
bir kohort sessizce dışarı atılmaz. `weight_change_gate` bu koşulları ayrı yazar.

Genel puanın pozitif sonucu tek bir bileşenin ağırlığını değiştirmeye yetmez.
Aynı kayıtların `component_rank_scores` alanında o bileşene ait sayı,
`source_sha256`, yayım öncesi veya yayım anındaki `observed_at_utc`, ve
`review_status: verified_component_provenance` yoksa bileşen kapalıdır.
Bu onay işareti pakete girmeden önce bağımsız kaynak incelemesi gerektirir.
Bileşen ve genel puan aynı olgun kohortların çoğunda birlikte pozitif
olmalıdır. Geçen koşul ancak değerlendirme başlatabilir. Ağırlık ayarlamaz,
emir üretmez, ileri koşulları (walk-forward ve diğer öğrenme sınırları)
yok saymaz. Altı işaret mutlak istatistiksel anlamlılık kanıtı değildir.
30 tekil ve iki kıyaslı olgun karar eşiği yalnız münferit karar etiketleri
araştırmasına aittir; bir ağırlık şartı veya ikamesi değildir.

`first_cohort_maturity_projection` onaylı NYSE takvimine göre şu tahmini verir:
4 Ocak 2027 NYSE kohortu, 5 Ocak ilk uygulanabilir kapanış; 21 seans
4 Şubat, 63 seans 7 Nisan, 126 seans 8 Temmuz (NYSE tarihleri). Yayımın kohort
kapanışından sonra olduğu varsayılır. Türkiye saati çıktıda ayrıca yer alır.
İlk vade geçmeden hiçbir karar başarı kanıtı olarak gösterilmez. Beklenen
vade tarihi gerçekleşen fiyat veya sonuç kanıtı değildir.
