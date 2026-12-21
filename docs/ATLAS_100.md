# ATLAS 100 için kabul ve geri dönüş

21 Aralık 2026. Ana dal tabanı [#356](https://github.com/fatalvayn-dot/us-equity-research/pull/356).
Bu taslağın #357 SEC gölgesi, #358 SIP ve Fiscal provaları veya #359 eğitim koduna bağımlılığı yok.
Canlı pilot, zamanlayıcı ve 25 şirketlik defter değişmez. Bu paket tarama yetkisi vermez.

## Önceden seçilmiş örneklem

İlk 25 satır mevcut PILOT ile aynı sırada. 75 ek şirketi yedi mevcut yönteme göre elle,
getiri, fiyat serisi ve sonuçları incelemeden seçtik. Ek dağılım yazılım 17, yarı iletken
15, sağlık 14, tüketim 9, sanayi 10, enerji 8 ve iletişim 2. Profiller araştırma için
seçilmiştir. Örneklem ABD piyasasını temsil etmez. Başarısız şirket yerine yenisi konmaz.
Gelecekteki kimlik değişikliğinde bu sürümü koruyup yeni kanıtla yeni sürüm açın.

- Seçim dosyasının SEC sorgusu öncesindeki SHA-256 özeti
  `57a356dc77c823c39ea4333a6fc68ffad2b8de4338cc94fa08dd5a4ec3bfdddb`.
- Kimlik kaynağı [SEC sembol ve borsa dizini](https://www.sec.gov/files/company_tickers_exchange.json).
  21 Aralık 09.47 UTC anlık kontrolünde her CIK ve sembol çifti tek borsayla eşleşti.
  57 Nasdaq, 43 NYSE. Önceki 200 şirketlik araştırma listesindeki 99 eşleşme ayrıca kontrol edilir.
  NKE listede yok. Bu nedenle eski borsa sütunu boştur. SEC doğrulaması NYSE.
  Ham dizin kaydedilmedi. Kaynak özeti ve gözlem zamanı atlas100.json içindedir.
  Gelecek taramalarda sec_matches ile güncel dizini tekrar doğrulayın.
- Nihai manifest SHA-256 değeri
  `b8bf843ddbe0525a8fdb94fcbe71a8e48a4d0143e3e8e856bb2abaacc1fb53da`.
  Tarihli kimlik doğrulaması IEX gözlemi, pay dönüşüm geçmişi, model eğitimi veya fiyat kapsamı sağlamaz.

## Ağsız komutlar

```sh
export PYTHONPATH=src:.
python -m scripts.atlas_scale --rehearse
python -m unittest discover -s tests -p 'test_atlas*.py'
python -m scripts.atlas_lab --companies 25
python -m scripts.atlas_lab --companies 100
```

Gerçek sembol listesini kullanan prova geçici bir dizinde 28 ve 29 Aralık tarihlerini
canlandırır. Seri, takvim geçmişi, SEC belgeleri, mali alanlar ve puanlar temsilidir.
CLI yalnız sayaç döndürür. Üretim girişindeki analiz, tahmin, dört vade, sepet, kart,
HTML, JSON, defter ve mutabakat çalışır. Aynı günün sağlıklı tekrarı üç dosyayı da
bayt düzeyinde korur. Eksik defter veya atlanmış seans yeni başlangıç sayılmaz.
Kısmi mali puan açık gösterilir. Eksik seri veya SPY, beklenmeyen gün, yetersiz kota
ve zaman aşımı yayın öncesinde durur. Mevcut laboratuvarın 396→400 ve 96→100
tekrarları ayrıca sınanır. Sentetik süre ağ gecikmesi ölçmez.

## Aşama 1 — 25 çekirdeğinin bağımsız kontrolü

Güvenilir gözlemcinin GitHub'dan sağladığı özgün ZIP ile aynı koşuya ait run ve
artifact üstverilerini kullanın. Keyfî yerel JSON bağımsız kaynak doğrulaması sağlamaz.

```sh
python -m scripts.atlas_scale --check-core "$ZIP" --run-meta "$RUN_META" --artifact-meta "$ARTIFACT_META"
```

Sadece 22 Aralık UTC doğal schedule, birleşik ana dal SHA, 21 Aralık seansı,
doğru giriş, ilk üç günün zinciri, tam 25×4, üç dosya, 25 kaynaklı kart ve sıfır
yasaklı alan geçer. 18 Aralık zincir başı [50475465951](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50475465951)
koşusunun 17304529724 paketinden gelir. Yerel özgün ZIP özeti GitHub SHA-256
`ad0fa46646c97067b9ec58a17694f46c09eef0bcb365159a0d540072ec530f9e` ile karşılaştırıldı.
[50493339044](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50493339044)
günlük adımı atladı ve paket üretmedi. Yeni seans kabulü açık.
Gün veya SHA değişirse kod kendiliğinden başka koşuya geçmez. Yeni kanıtı inceleyin.

## Aşama 2 — Ayrı IEX gözlemi ve geri dönüş

İlk aşamadan sonra bağımsız, izinli bir IEX gölge okuyucusu ve güvenilir sayaç kaydı gerekir.
Bu dalda gerçek istemci veya çalıştırıcı bağlanmadı. Mevcut pilotun toplayıcısı ve
değerleme paydası SIP kullanır. Bunları 100'e yönlendirmeyin. 25 okuyucusunun
122 SEC istek tavanı, 100 şirketin ikişer belge istediği durumda yetmez.
Ayrı MeteredReader aynı belge yorumlayıcısını tek toplam bütçeyle sınar.
Gerçek taşıyıcı gecikmeyi yönetmeli, hız sınırında durmalı ve tüm sayfaları saymalı.

Önerilen ön kabul koşulları aşağıdadır. Bunlar hesap kotası veya sağlayıcı taahhüdü değildir.

- Bağımsız takvim, 100 şirket ve SPY için en az 316 ortak kesintisiz seans,
  karar anından önceki son gözlem, doğrulanmış şirket olayları, sıfır boşluk ve tekrar.
  Tarihsel takvim sağlayıcısı gerekir. Mevcut gözden geçirilmiş takvim Aralık 2026'da başlar.
- Toplam 1.080 saniyenin altında, en fazla 40 IEX isteği, 200 SEC belge ve 200 mali alan
  isteği, saniyede en fazla 4 SEC isteği. 24 dakikalık zarfın 6 dakikası teslim için ayrılır.
  Prova 20 sembollük dilimler ve yapay bir saat kullanır. Gerçek sayfalama bilinmiyor.
- Yalnız ayrı 100 gölge dizini ve bağımsız sıfır başlangıçlı durum zinciri.
  Sürüm atlas-100-iex-shadow ve inputs.forward alanında manifest özeti gerekir.
  Her seans 400 çift, 100 kaynaklı kart, zaman ve karşılaştırma doğrulaması,
  sıfır yasaklı alan ve kesintisiz zincir zorunludur.
- Güvenilir gözlemci dışarıdan sağladığı kanıtla scripts.atlas_scale.review çağırır.
  Bu fonksiyon doğal 25 kabulü olmadan kapasite aşamasını değerlendirmez. Gözlemci
  sayaçlarını ve hesap hakkını tek başına doğrulayamaz. Veri kaynağı, kota, şirket
  olayları, ayrı kalıcı depo ve zincirin sonraki seansa gerçekten aktarılması canlıda ölçülür.
  Başarı otomatik yayım yapmaz. 100 kaydın ikinci doğal seansa geri yüklenmesini ve
  aynı gün tekrarıyla değişmediğini ayrıca doğrulayın.
- Geri dönüş için 100 gölge işini durdurun. Hiçbir kaydı 25'e aktarmayın, silmeyin veya
  üzerine yazmayın. Ana pilot kendi paketiyle devam eder. Bu taslak aşamasında 25 zaten aktiftir.
