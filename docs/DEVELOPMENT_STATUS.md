> **Arşiv notu (29.12.2026):** Bu dosya tarihli teslim ve kanıt geçmişidir; eski öncelik, tek-sonraki-iş veya aşama kilitleri güncel geliştirme kuralı değildir. Güncel politika [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) ve [RESEARCH_OPERATING_POLICY.md](RESEARCH_OPERATING_POLICY.md) içindedir. Tarihli kanıtlar silinmez veya geriye dönük değiştirilmez.

## 21 Aralık 2026 • ATLAS 100 ayrı IEX hazırlığı

[#360](https://github.com/fatalvayn-dot/us-equity-research/pull/360) için
[operatör adımları](ATLAS_100.md). Önceki 6a0169a sürümüne varsayılan kapalı
IEX okuyucu, bağımsız seans takvimi ve ayrı paket geri yüklemesi eklendi.
Erken kapanış negatif testinde girdi zamanının önce reddedildiği görüldü.
Temsili zamanlar düzeltilince hedeflenen kontrol doğrulandı. Yerelde 72 test geçti.
İki temsili seansta 36'şar sayfa, 400'er tahmin, aynı gün tekrarı sıfır ek istek.
Doğal 25 paketi, gerçek IEX ve olay kapsamı, bağımsız özel depolama kanıtı açık.
Sıradaki işlem doğal paket kontrolü. Ana dal ve mevcut canlı işlerde değişiklik yok.

## 21 Aralık 2026 • ATLAS 100 için ayrı kabul provası

[Geçiş kılavuzu](ATLAS_100.md) ve [kilitli adaylar](../scripts/atlas100.json).
#356 ana dalı üzerinde mevcut 25 + 75 yeni aday, 100 SEC kimlik eşleşmesi.
Yerel ATLAS testlerinde ilk bütünleşik denemede eksik datetime içe aktarımı düzeltildi.
62 test ve ağsız iki seans geçti. Gerçek IEX kapasitesi, şirket olayları, kaynaklı kart
kapsamı ve doğal 25 kabulü açık. Canlı kapsam, takvim ve tüm eski kayıtlar korunuyor.
Sıradaki işlem 22 Aralık doğal 25 paketini kontrol etmek.

## 17 Aralık 2026 • Atlas ABD prototipi

[PR #343](https://github.com/fatalvayn-dot/us-equity-research/pull/343) bağımsız bir pilot kurdu.
[İlk canlı koşu](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50103158072)
16 Aralık seansı için 25/25 şirketin fiyat serisi ve SEC bildirimlerini okudu. 100 tahmin kaydının
96'sı sayısal hedef, 4'ü kararsız. Dil modeli 10/25 şirkette geçerli inceleme başlığı verdi.
İlk kayıt zinciri doğrulandı. Paket 17139407444. [İkinci koşu](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50104217100)
aynı günü tekrar yazmadı. Yerel ilk regresyon 1.617 test, sonraki sınır paketi 12 test.
Geçersiz vade kontrolü düzeltildi. V1, 667, K2, Learning V2 ve K3 değişmedi.
Üç gölge sepet için ileri tarihli plan kaydedildi. Henüz sonuç veya isabet kanıtı yok.
Sıradaki kabul ilk olgunlaşan beş seanslık kayıtların bağımsız fiyat ve SPY kontrolüdür.
Ayrıntılar [Atlas rehberinde](ATLAS_PILOT.md).

## 6 Aralık 2026 — İzole 4 Aralık V1 kapanış replay kanıtı

GitHub Actions run [47646453997](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47646453997), artifact [15986371320](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47646453997) gerçek Alpaca SIP günlük fiyatlarıyla, yalnız `us-forward-ledger-dryrun` dalına tarihsel replay yazdı. Main/live dalı öncesi ve sonrası boş referans olarak doğrulandı; dry dalı önce `ce4b95ebbad8353c40b6c52d655171be9aa9d43b`, sonrasında `7e896ca4d486ad0de45f5a01057c5fd097345427`. Replay clock 04.12.2026 23:00 UTC; gerçek veri erişim zamanı 06.12.2026 11:56:39 UTC. Bu canlı kapanış, gerçek eski tahmin veya backtest kabulü değildir.

- Giriş puanı SHA-256 `975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be`; V1 evren SHA-256 `84cb7a7078655db6c35282c9d87655597a40fc91849ffd8eec78e3c46451a978`. Eski V1, SPY ile 667 sembollük sabit hedef olarak korundu.
- Replay journal: 666 `shadow_prediction`, 666 `score_snapshot`, 1 `closing_run`; 1.333 olaylık hash zinciri geçerli. 189 kayıt kararsız; ağırlık 0, emir 0. `observation_close` kaydı yok; Alpaca kapanış alanı yayımlanmadı.
- Gözlenen 666/667 (%99,85); kalan tek sembol TECH. Kanıt: Nasdaq'ın 01.12.2026 merger kalıcı işlem durdurma bildirimi, etkin tarih 03.12.2026; sınıf `halt`. Günlük Alpaca kaynağı 14 adet HTTP 200, 401/403/429 sıfır; süre 9,924 sn. Minimum kapsam kontrolü geçti.
- `verify_forward_close_proof` artefakt adımı başarılı ve hash zinciri doğrulandı; live/ordinary verifier replay'i doğru olarak reddetti. `session_complete=false`, completion run ID yok; dolayısıyla sonuç yalnız izole replay provasıdır.

İlk 20 A değerlendirmesi son main durumunda 4/20 tam inceleme; bu replay yeni şirket incelemesi veya tam puan üretmedi. Güncel sonuç ve kabul sayıları birbirine karıştırılmamalıdır. 08.12.2026 ilk gerçek kapanış kabulü hâlâ beklenmektedir; canlı V1 ve genişleme bu kanıtla tamamlanmış sayılmaz.

**Tek sonraki iş:** 08.12 ilk gerçek kapanışını V1 hash'i ve bu replay'de doğrulanan kabul maddeleriyle denetle; tarihli üyelik/evren değişim makbuzunu, hedef/erişilen/kararsız sayılarını, en az bir shadow ve snapshot'ı ve canlı hash zincirini kontrol et. İlk 20 A incelemesi PR #292 ile sürüyor; eşdeğer incelemeyi kopyalama. Genişleme dondurulmuş kalır.

## 6 Aralık 2026: Sekizinci tur, A/B ayrımı ve SEC denetimleri

- [A/B seçim izi](evidence/us-forward-review-selection-2026-12-06.md): A kesin eleme/çok düşük güven hariç puan sırasındaki gerçek ilk 20; B eski Pass12 temalı ek kıyas. A ve B, tüm puanlı evrenin aylık kohortunu değiştirmez. İki listenin beş ortak şirketi var.
- [A incelemesi](evidence/us-rank-a-first-review-2026-12-06.md): 7 yeni özgün kaynak/risk incelemesi; tam puan 4/20, yeni tam puan 0. Sonraki iş: araştırılmış şirketlerin kesin kapılarını ayrı çöz, kalan A şirketlerini sırayla incele. A tamamlanmadan genişleme kilidi kalkmaz.
- [SEC mali yıl denetimi](evidence/us-fiscal-calendar-audit-2026-12-06.md) ve [gelirsiz evre ek kanıtı](evidence/us-gelirsiz-evre-supplement-2026-12-06.md): V1 ve evren dokunulmadan araştırma/staging. Gölge karar ağırlığı sıfır, yatırım emri yok.
- 6 Aralık 13:24 TRT kontrolünde zamanlanmış prova kaydı veya prova dalı yok: deneme doğrulanmadı. Yerel fixture ya da PR doğrulaması, kalıcı GitHub prova kanıtı değildir.

## 1 Aralık 2026 — Fresh100 run 6 handoff ve skor zinciri başarılı

Yeni Fresh100 [run 46611758147](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46611758147), main `0224372ce812d465ae4319d5b666514eace0150f` üzerinde 01.12.2026 08:57–09:43 UTC arasında tamamlandı. Bu koşu eski run'ın Re-run işlemi değildir; ayrı push tetiklemeli run'dır. Finansal, değerleme, karşılaştırma, skor, aynı-kohort handoff ve dört artifact yükleme adımının tamamı başarılıdır.

- Canlı finansal/değerleme: 100 aday; 98 şirkette finansal fact; 987 kabul edilmiş fact; 100/100 CIK-sembol eşleşmesi; 100 geçerli fiyat. Pay sınıfı 78 şirkette tarihli doğrulandı, 19 geçersiz veri ve 3 açıklanmış pay adedi eksiği kaldı. Geçmiş fiyat 78 geçerli, 22 başlamadı.
- Aynı-run handoff makbuzu: `companies=100`, `cohort_match=true`; aday SHA-256 `da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34`; finansal batch `c045653c8f02a41be72da073f13a5f0b42ff503f461317c13eb0f52f2b57146c`; finansal kaynak manifesti `54da8d42d4ee82bb3c3c1c8da5e672dfd6a0ab3593fd79973d3ad2a82bf9f002`; değerleme raporu `6f7f326f500a3fdaeaf85fb6e9ef6fefe1f6c8dec43521ddf9f948f8f75dea3b`; değerleme kaynak manifesti `5b27d9da1721d85e30a4e1f611f9297d62c43c07d39a12967d81b410f62f205d`.
- Artifact'ler: canlı kanıt **15472310365** (`sha256:c0478e93ef56ef030f5222159583e012ad923a34d70fb9db646143492a872238`); finansal state **15472056294**; finansal evidence **15471877852**; değerleme state **15471737256**. Bunlar run 46611758147'ye bağlı ve süresi dolmamıştır.
- Ardışık skor [run 46619292684](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46619292684) aynı finansal ve değerleme run kimliği **46611758147** ile başarılı oldu. Skor artifact'i **15470629341**, digest `sha256:717b093f710a9c503c5ebf5de743f487f6004657601f76ce303bb262ea96cd23`. Skor üretiminde yeni HTTP isteği 0'dır.
- Puanlanan 8 araştırma hipotezi: EW 69; ALGM 54,5; ACLS 51; VIAV 50; LSCC 49; DOCU 48; ECL 45; MPC 28,5. Puanlar yatırım onayı değildir.
- Puanlanmayan 92: 51 desteklenmeyen/özel sektör modeli, 22 tamamlanmamış finansal inceleme, 14 değerleme/pay kanıtı, 5 kritik finansal inceleme. Kritik 5: LOW, OTIS, SBUX, YUM, DPZ. Değerleme/pay engelli 14: IBM, XOM, AEP, D, APD, EIX, ES, REGN, INDI, CNP, PTC, FE, CAVA, ZM. INDI ve ZM'de açıklanmış pay adedi yok; diğer 12'de pay kanıtı geçersiz. Bu kategoriler skor raporundaki son blocker sınıflarıdır ve toplamı 100 şirketi kapsar.
- Kabul: `mvp_accepted=false`, `hundred_active_common_shares_accepted=false`, yatırım onayı yok. #136 kalite kapısı kapanmadı ve #137'ye geçilmedi. Banka/sigorta veya katılım sınırı değiştirilmedi.
- Canlı/yerel ayrımı: 46611758147 ve 46619292684 gerçek GitHub Actions çalışmalarıdır. Bu oturumda yeni sağlayıcı taraması çalıştırılmadı; yalnız Actions logları ve artifact içeriği indirildi/okundu.
- Tek sonraki iş: 14 değerleme/pay engelini şirket bazında ilk-geçerli kaynak sırasıyla çöz; 12 geçersiz pay kanıtını hata türüne göre, INDI/ZM eksik pay bildirimini ayrı ele al. Yeniden tüm 100 şirketi tarama.

## 30 Kasım 2026 — Fresh100 handoff artifact'i ağsız kurtarıldı

#136 kaynak run [46145748107](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46145748107), artifact **15265385581**, SHA-256 `203c0d4a192de35c8b718be54a8c315a8820b64d051a359ef270f1e43f35aca2`. PR #220 düzeltmesi main'de; PR head CI [46264670535](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46264670535), merge sonrası main CI [46264887830](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46264887830) geçti. Durum dosyası PR #221 [46265192970](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46265192970) ve merge sonrası [46265441817](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46265441817) testlerinden geçti; main HEAD `230e6fc6d4e49d2c26e6029ed38239e203b26434`.

Bu oturumda 15265385581 artifact'i indirildi ve main'deki `recover_fresh100_score_handoff.py` ile yerel/ağsız olarak kurtarıldı. Kaynak pinine yalnız geçici yerel manifestte run/artifact kimlikleri, artifact digest'i ve kaynak manifest SHA değerleri verildi.

- 100 aday, finansal batch, metadata ve valuation raporunun CIK-sembol kümeleri aynı.
- Finansal kaynak manifesti: 398 gözlem; `bfa71711d3c900788802b25826b594b4d6c2ef76cc566afd6c69705dbc57ac7d`. Valuation kaynak manifesti: 657 gözlem; `f478fd692fadc67be736a6297cde3134fe3a14c4bd5d60d1041da2feb3376837`.
- 99 CompanyFacts gözleminden 97 geçerli tekil snapshot, 2 geçersiz gözlem bulundu. Batch SHA-256 `e53bd5b4dcaeaccfebc63482e6646a1b5b139960a04daae587dd42e67f2dee04`. Recovery makbuzunda ağ isteği 0, yeni skor 0, yatırım onayı yok.
- Bu kurtarma yerel testtir; üretilen yerel dosyalar Actions artifact'ine yüklenmedi. Puan kanıtı önceki artifact'ten 8/100; 92 puansız. `mvp_accepted=false`, `hundred_active_common_shares_accepted=false`; #136 açık ve sonraki aşama kabul edilmedi.
- Başarısız valuation run [46292155240](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46292155240), eski durum run [46053502860](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46053502860) inceleme istediği için eski duruma dönmeden durdu; artifact üretmedi. Bu mevcut handoff kurtarmasından ayrı bir koşudur.
- Sonraki tek iş: `.github/workflows/fresh100-handoff-recovery.yml` ve recovery pinini 46145748107 / 15265385581'e geçirerek aynı ağsız kurtarmayı Actions artifact'i olarak yayımla; yeniden SEC/Yahoo taraması başlatma.

## 26 Kasım 2026 — beş bilanço açığı uyarısının resmî SEC dosyalarıyla incelenmesi

Kapsam, canlı tam-model run [45691125903](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/45691125903) artifact'i **15058947030** içindeki beş `critical_financial_review` bayrağıdır: LOW, OTIS, SBUX, YUM, DPZ. Beşi de yalnız `balance_deficit` kontrolünden geliyordu. Her şirketin daha güncel en son erişilebilir resmî SEC raporundaki kimlik, dönem, nakit, kısa vadeli varlık/yükümlülük, kâr ve faaliyet nakdi incelendi. Bu salt-okunur çalışma yeni canlı tarama, yeni puan, model girdisi veya yatırım kararı değildir; rapor dosyalarının SHA-256 arşiv doğrulaması yapılmadığından tutarlar finansal batch'e aktarılmadı.

- **LOW** — CIK 0000060667; 10-Q accession `0000060667-26-000130`, dönem 30.10.2026. (Milyon USD) toplam varlık 56.635, yükümlülük 63.043, özkaynak açığı 6.408; önceki 30.01.2026 açığı 9.917 idi. Dönen varlık 24.228 / kısa vadeli yükümlülük 21.688 (cari oran yaklaşık 1,12); 9 aylık net kâr 5.699, faaliyet nakdi 8.690. Bu rapor bilanço açığının küçüldüğünü ve pozitif faaliyet nakdini gösteriyor; tek başına ağır sıkıntı kanıtı değil.
- **OTIS** — CIK 0001781335; 10-Q accession `0001781335-26-000127`, dönem 30.09.2026. (Milyon USD) varlık 11.310, yükümlülük 16.468, özkaynak açığı 5.430; dönen varlık 6.918 / kısa vadeli yükümlülük 8.052 (yaklaşık 0,86). 9 aylık ana ortaklığa ait net kâr 1.182, faaliyet nakdi 1.017. 2026 Mayıs'ta ihraç edilen 700 milyon USD borç, Aralık 2026 vadeli euro tahvillerin geri ödemesini finanse etmeye yöneliktir. Likidite ve vade izlemi gerekir; zarar/negatif nakit akışı görünmüyor.
- **SBUX** — CIK 0000829224; 10-K accession `0000829224-26-000162`, mali yıl sonu 27.09.2026. (Milyon USD) varlık 28.389,9, yükümlülük 36.051,7, özkaynak açığı 7.669,1; dönen varlık 7.671,4 / kısa vadeli yükümlülük 10.113,8 (yaklaşık 0,76). 2026 mali yılında faaliyet nakdi 4.988,4 ve net kâr 2.526,1. Bilanço yükümlülüklerinde faaliyet kiraları 7.792,4 ve ertelenmiş gelir 5.582,6 ayrı kalemlerdir; açığın tarihsel geri alımlardan etkilendiği görüşü tek başına bu dosyadan çıkarılamaz. Kafe kapatma/yeniden yapılandırma maliyetleri ve işletme dönüşümü derin risk analizinde izlenmeli.
- **YUM** — CIK 0001041061; 10-Q accession `0001041061-26-000210`, dönem 30.09.2026. (Milyon USD) varlık 8.769, yükümlülük 14.933, özkaynak açığı 6.165; dönen varlık 3.305 / kısa vadeli yükümlülük 3.431 (yaklaşık 0,96), nakit 2.108. 9 aylık faaliyet nakdi 1.398. Net kâr 2.908, Pizza Hut satışından kaynaklı 1.683 vergi öncesi kazanç içerir; bu tutar tekrarlayan kâr gibi okunmamalı. Toplam borç yaklaşık 11,5 milyar, şirketin bildirilen orta vadeli hedefi yaklaşık 4x net kaldıraçtır. Yüksek borç ve satış-kazancı ayrıştırması risk takibidir, tek başına ağır sıkıntı kanıtı değildir.
- **DPZ** — CIK 0001286681; 10-Q accession `0001286681-26-000040`, dönem 06.09.2026. (Bin USD) varlık 1.766.373, özkaynak açığı 3.955.098; dönen varlık 916.775 / kısa vadeli yükümlülük 1.879.450. 229.035 nakit serbest nakit; ayrıca 167.958 kısıtlı nakit ve 97.983 reklam fonu kısıtlı varlığı vardır. Dokuz aylık net kâr 427.740. Borç notları yaklaşık 4,89 milyar USD borcun 1,33 milyarının 2027 beklenen ödeme tarihi nedeniyle kısa vadeli sınıflandığını; ilgili not serileri için dönemde anapara ödemesini erteleme testlerinin sağlandığını bildiriyor. Şirket 2027 beklenen ödeme tarihinden önce refinansman bekliyor; yapamazsa en az 5 yüzde puan ek faiz ve menkul kıymetleştirilmiş nakit akışının borca yönlendirilmesi riski belirtilmiş. Bu **gerçek bir refinansman/likidite izlemi** gerektirir; mevcut rapor tek başına temerrüt/ağır sıkıntı sonucunu kanıtlamaz.

**Ön puanlama kararı:** Bu beş şirketin hiçbiri yalnız negatif özkaynak bayrağıyla otomatik reddedilmemeli. Beşi de eldeki verilerle 3. aşama ön değerlendirmesinde kalabilir; DPZ daha yüksek refinansman riskiyle, OTIS/SBUX/YUM ise 1'in altındaki cari oranlarıyla açık risk notu taşımalı. Katılım uygunluğu ayrı bir eksendir ve bu denetim onu değiştirmedi. Bu sonuç yeni bir skor değildir ve eksik/stale hisse-sınıfı, değerleme veya sektör modeli engellerini çözmez.

**Canlı/yerel ayrımı ve kabul:** SEC'nin özgün rapor HTML'leri salt okunur araştırma için açıldı; yerel test, yeni Actions, canlı sağlayıcı sorgusu, finansal import ve SHA eşlemesi yapılmadı. Dolayısıyla **yeni puan 0**, mevcut tam-model sonucu **0/100**, kullanıcıya ait ayrı ön puan/katılım ekranı **60 kabul / 37 ret / 3 bekle** olarak kalır; 100/100 ayrıntılı puanlama yoktur. #136 açık ve kabul edilmedi.

**Tek sonraki iş:** 3. aşamadaki mevcut 100 satırlık ön puan/katılım çıktısını şirket bazında 4. aşama derin araştırma kuyruğuna bağla; mevcut artifact'teki kritik eksikleri çözülemeyen şirketleri yalnız derin analiz dışında bırakıp kalanları ilerlet. Yeni tam-model çalıştırması, kaynak hash'li güncel veriler hazır olana kadar başlatılmasın.

## 26 Kasım 2026 — kullanıcı tanımlı 8 aşamalı akış ve mevcut artefakt denetimi

Kullanıcı, ürün işleyişini 8 aşama olarak güncelledi: mümkün olduğunca geniş şirket keşfi; katılım uygun/ret/belirsiz ve çözülemeyene şartlı kabul; mevcut finansal veri/haberle eksik kritik olmayan girdileri tolere eden ön puan; kalanlar için ayrı derin %0–%100 puan; tarihsel backtest yok; erişilebilir tüm şirket/fon/haber/hedef kaynaklarıyla özetli araştırma; raporlu şirkete AL/TUT/SAT/BEKLE çıktısı; bu kararların tarihlenmiş kısa/orta/uzun vadeli ileriye dönük takibi. Ön puan ile derin puan farklı ürün alanlarıdır. Eksik veri sıfıra çevrilmez. Katılım ve güvenlik sınırları korunur.

GitHub yönetimi: #134'e bu ürün akışı eklendi. Tarihsel Deepnote backtest isteği olan #138, kullanıcı kararıyla `not_planned` kapatıldı; bu test başarısı veya aşama kabulü sayılmıyor. #136 açık kaldı ve 3. aşama ön puanı ile 4. aşama derin puanını ayıracak şekilde güncellendi. #137 ve sonraki işler için kabul iddiası yok.

Mevcut gerçek artefakt denetimi: canlı skor run [45691125903](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/45691125903), artifact 15058947030, digest `sha256:72d32d2da1a49f8515a2d70db5f8e2c048ef82dd1e9f6dbee8d61d6be8bc7193`, veri kesimi 2026-11-25T20:03:24.483528Z. 100 aday, 0 derin model puanı, 100 puansız. Engeller örtüşüyor: 51 desteklenmeyen sektör modeli, 44 değerleme kaynak engeli (42 eski CompanyFacts pay verisi + 2 diğer kanıt), 5 kritik finansal inceleme. Bu mevcut tam-model sonucu, ön puanlamanın durması gerektiği anlamına gelmez.

Arşiv replay run [45693968872](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/45693968872), artifact 15059409362, digest `sha256:8e1df81eb3c8a729bc26da0a9bb57c90e07189fb1c070148e3f8fe5651914af5`, yalnızca 2026-11-23T14:13:54Z tarihli arşiv için ağsız tekrar üretimidir: 9/100 arşiv puanı, 91 puansız; güncel tarama/karar değildir. Kullanıcının ayrı 100 şirket ön puan/katılım raporunda 60 kabul, 37 ret, 3 bekle görünür; bu sayı canlı derin model sonucundan ayrıdır.

Bu oturumda yeni SEC/finansal canlı tarama, yeni skor, yeni yatırım kararı veya kod değişikliği yapılmadı. Çalışma mevcut GitHub Actions artefaktını salt okunur inceledi; test çalıştırılmadı. Yapılan değişiklikler dokümantasyon/issue kapsamını kullanıcı tanımına uydurur.

Tek sonraki iş: mevcut 100 şirket ön puan/katılım çıktısından derin araştırma sırasını kullan; şirket bazında kritik engelleri çözülemiyorsa yalnız o adayı çıkar ve diğerleri için erişilebilir verilerle detaylı puan/rapor üretimini ilerlet. Backtest başlatma.

# Development status

## 25 Kasım 2026 — fresh100 arşiv kesim zamanı ve güncel analiz ayrıldı

PR #213 (merge 5a74abdc686c07bf286f535b0e075ae4cfbcb9f8) sonrası recovery run 45690963105 başarılıdır; dört artifact yayımlandı, 100 kimlik kohortu doğrulandı. Otomatik first-live-score run 45691125903 teknik olarak başarılı fakat 0/100 tam puan üretmiştir. Nihai ilk engeller: 42 stale_share_companyfacts, 2 diğer değerleme kanıtı, 51 sektör modeli, 5 kritik finansal inceleme. Ön elemedeki dokuz şirketin tamamı 23 Kasım snapshot'lerinin 25 Kasım kesiminde altı saat sınırını aşması nedeniyle durmuştur.

Düzeltme: recovery artık özgün skor manifestinin SHA ile bağlı 2026-11-23T14:13:54.074758+00:00 kesiminde ayrı, sağlayıcı erişimsiz arşiv replay raporu üretir. Özgün Yahoo→SEC önceliği, gözlem tarihleri, şirket kimlikleri ve bütünlük kapıları korunur. Güncel skor akışı recovery olayından tetiklenmez; manuel recovery paketi de güncel skor girdisi olarak reddedilir. Altı saat sınırı gevşetilmedi. HTML/Markdown/JSON ve makbuz arşiv niteliğini açıkça gösterir.

Gerçek arşiv ZIP SHA-256 değeri sabit digest ile eşleşti: 42db775244bcefb4d0056f48769330a9d0633fd01528fa029520f771714d8db1. Yerel gerçek-artifact yeniden hesaplamasında 9/100 puan, tüm sıralama ve şirket/puan eşleşmeleri özgün raporla aynıdır; 91 puansız kaldı. İlk eşitlik kontrolünde Decimal/JSON metin temsil farkı yakalandı; değerler değiştirilmeden standart JSON kodlamasıyla karşılaştırma düzeltildi. 23 odaklı regresyon/bütünlük/ayrım testi geçti. Fixture testleri canlı kabul değildir. GitHub CI ve yeni recovery workflow sonucu henüz doğrulanmadı; güncel yatırım çıktısı veya #136 kabulü yoktur.

Sıradaki tek iş: PR CI sonrası doğrulanmış düzeltmeyi main'e almak ve tek yeni recovery workflow_dispatch ile fresh100-archived-score-replay artifact'ini doğrulamak. Daha sonraki güncel analiz, gerekli piyasa ve SEC kaynaklarının yeni gözlemlerini gerektirir.


## 25 Kasım 2026 — kurtarma workflow adım çıktısı düzeltmesi

Canlı run 45690183876 main üzerinde başarısız: source adımı kendi GITHUB_OUTPUT değerini aynı adımda tükettiği için artifact kimliği boş kaldı ve gh api HTTP 404 döndürdü. Uzak artifact doğrulaması sonraki adıma taşındı; boş ARTIFACT_ID açık hatayla reddedilir. Kimlik/digest/SHA kapıları korundu. Dört odaklı workflow testi yerelde geçti; canlı kurtarma ve yeni skor henüz doğrulanmadı. Sonraki iş: PR CI doğrulaması ardından main üzerinde tek yeni workflow_dispatch ve artifact/skor kontrolü.


## 25 Kasım 2026 — #136 mevcut fresh100 artifact’inden ağsız devir kurtarması

PR [#211](https://github.com/fatalvayn-dot/us-equity-research/pull/211), fresh100 run [45187005935](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/45187005935) tarafından üretilmiş mevcut artifact’i yeni SEC/değerleme isteği yapmadan doğrulayan kurtarma yolunu ekledi. Kaynak artifact kimliği `14825474340`, GitHub digest’i `sha256:42db775244bcefb4d0056f48769330a9d0633fd01528fa029520f771714d8db1` ve kaynak head `ac056f50b53c0f83c6f8802d333600525ea027f7` sabitlendi.

Yerel gerçek-artifact doğrulamasında 100 şirket kimliği, 398 finansal ve 661 değerleme gözlemi ile tüm parça/body SHA zinciri geçti. Özgün arşiv byte’larından 97 geçerli CompanyFacts önbelleği yeniden kuruldu. SEC şemasına uymayan iki CompanyFacts gözlemi otomatik fact/skor girdisi yapılmadı. Kurtarma makbuzu `network_requests=0`, `scores_generated=0`, `investment_approved=false` kaydetti. Odaklı regresyon paketi 20/20 başarılıdır.

PR head `453976005abdfd3a78d8a28d21855b3878374783` için Foundation run `45619840897`, Python 3.11/3.12/3.13 başarılıdır. Squash merge `37dc285d391549c09063f07983ab8d52c3517a8a`. Eski run Re-run edilmedi, ikinci toplayıcı ve yeni SEC taraması başlatılmadı.

Canlı/yerel ayrımı ve engel: kurtarma kodu gerçek artifact üzerinde yerelde ve PR CI’da doğrulandı; yeni `Fresh100 aynı-kohort artifact kurtarma` Actions koşusu henüz başlamadı. Bağlı GitHub erişimi workflow dispatch işlemi sunmuyor ve bulut tarayıcı GitHub oturumu girişsizdir. Güvenlik kapısını gevşetmek veya push ile dolaylı tetikleme eklemek yerine canlı kalite kapısı açık bırakıldı. Son gözlenen gerçek sonuç değişmedi: 9/100 puanlı, 91/100 puansız; yeni skor yoktur ve #136 kabul edilmedi.

Sıradaki tek iş: main’de `Fresh100 aynı-kohort artifact kurtarma` workflow’unu bir kez `run_attempt=1` olarak çalıştırmak; üç standart artifact’in aynı 100 kimlik/SHA zincirini taşıdığını ve otomatik tek `first-live-score` sonucunu doğrulamak.


## 24 Kasım 2026 — #136 fresh100 skor devir giriş noktası düzeltildi

Canlı fresh100 run [45187005935](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/45187005935) tamamlandı fakat genel sonuç başarısızdır. Gerçek toplama adımları 100 yeni CIK+sembol için çalıştı: 98 şirkette SEC finansal fact, 100/100 geçerli fiyat, 79/100 doğrulanmış tarihli pay sınıfı ve 9/100 tam araştırma puanı gözlendi. Puansız 91 şirketin ana nedenleri: 59 finansal inceleme, 23 desteklenmeyen sektör/varlık türü, 8 dokuz-model finansal fact eksikliği ve 1 piyasa/pay kanıtı eksikliği. Bu 9/100 sonucu önceki kabul sayısını artırmaz.

Devir adımı canlı veriden sonra `ModuleNotFoundError: No module named 'scripts'` ile durdu. Bu nedenle `live-acceptance-state`, `live-acceptance-evidence` ve `valuation-source-state` artifact'leri yayımlanmadı; bağlı `first-live-score` başlamadı. Korunan kanıt artifact'i `14825474340`, ZIP digest'i `sha256:42db775244bcefb4d0056f48769330a9d0633fd01528fa029520f771714d8db1`.

PR [#204](https://github.com/fatalvayn-dot/us-equity-research/pull/204), doğrudan çalıştırılan devir betiğinin kardeş modül içe aktarımını düzeltti ve aynı çağrıyı kapsayan regresyon testi ekledi. Yerel odaklı testler 6/6 başarılı. Kesin head `78ef46bc89499a99760c996d9eb7765a4051a92f` için Foundation run `45393527971`, Python 3.11/3.12/3.13 başarılıdır. Squash merge `bc34a9e36d3cb7ccae42ad38f4e0934596ce7b7c`; main Foundation run `45394018289` aynı üç sürümde başarılıdır.

Canlı/yerel ayrımı: bug düzeltmesi CI ve yerel testle doğrulandı; düzeltme sonrası yeni canlı SEC taraması veya yeni skor üretilmedi. Eski koşu Re-run edilmedi, ikinci toplayıcı başlatılmadı. #136 kalite kapısı henüz kabul edilmedi.

Sıradaki tek iş: mevcut run `45187005935` kanıtını yeniden indirmeden kurtarabilen, ağ isteği yapmayan kontrollü bir artifact-recovery yolu tasarlayıp test etmek; aynı 100 kimlik ve SHA zincirinden üç standart devir artifact'ini üretip yalnız ardından tek `first-live-score` sonucunu doğrulamak.


## 23 Kasım 2026 — #136 aynı-kohort canlı doğrulaması başlatıldı

PR #198, `fresh100-live-request.json` dosyasını
`fresh100-score-handoff-20261123-1` tek-seferlik istek kimliğiyle
güncelledi. İş akışı yalnız `github.run_attempt == 1` olduğunda
toplama yapar; eski koşuların Re-run işlemi veri toplamayı başlatamaz.
Eski finansal checkpoint, sequence sınırı, kaynak sırası, skor modeli,
katılım durumu ve yatırım kararı değiştirilmedi.

İlk PR CI run `45186252848`, test dosyasına gerçek satır sonu yerine
`\\n` metni yazıldığı için Python sözdiziminde başarısız oldu; canlı
SEC adımına geçilmedi. Aynı dalda dosyalar main tabanından yeniden
üretildi. Kesin head
`90fa08ab18181457c5348b180bb30ff7a62e807f` için Foundation run
`45186600025` Python 3.11/3.12/3.13 başarılı oldu. Squash merge
`ac056f50b53c0f83c6f8802d333600525ea027f7`; main Foundation run
`45187005795` aynı üç sürümde başarılıdır.

Canlı/yerel ayrımı: canlı fresh100 run `45187005935` başlatıldı.
100 yeni kimlik/0 eski kimlik kapısı geçti; bu kayıt yazılırken SEC
finansal toplama adımı çalışıyordu. Henüz üç standart skor-devir
artifact'i, bağlı `first-live-score` sonucu veya yeni skor
gözlenmedi. Son kabul edilen sonuç 9/100 puanlı, 91/100 puansızdır;
#136 kabul edilmedi.

Sıradaki tek iş: run `45187005935` tamamlanınca
`live-acceptance-state`, `live-acceptance-evidence` ve
`valuation-source-state` artifact'lerinin aynı run ve tam 100
CIK+sembol kohortunu taşıdığını doğrulamak; ardından yalnız otomatik
tetiklenen tek `first-live-score` koşusunun sonucunu ve şirket bazlı
engelleri kaydetmek.


## 23 Kasım 2026 — #136 fresh100 aynı-kohort skor devri hazır

PR #196, aktif `common100` listesinin finansal batch, değerleme raporu ve
aday dosyasındaki 100 CIK+sembolü birebir doğrulayan
`prepare_fresh100_score_handoff.py` aracını ekledi. Aynı fresh100 koşusu
artık yalnız skor için gereken üç sınırlı artifact'i yayımlayabilir:
`live-acceptance-state`, `live-acceptance-evidence` ve
`valuation-source-state`. Finansal run işareti aynı `GITHUB_RUN_ID`
değeridir; eski sequence-11 checkpoint'i yeni kohorta taşınmaz.

`first-live-score.yml`, yalnız main'deki fresh100 iş akışının ilk
`run_attempt=1` sonucunu kabul eder. Eski commit Re-run işlemleri ve farklı
kohortlar fail-closed kalır. Kaynak sırası, mali değerler, skor ağırlıkları,
`MAX_REVIEWED_SEQUENCE`, katılım durumu ve yatırım kararı değişmedi.

Yerel dar test: 5/5 başarılı. PR head
`e1e6832b1f42d9cd955d11621eca2b6a827c9dae`; Foundation run
`45178566556` Python 3.11/3.12/3.13 başarılı. Merge
`594e08b6e76bee56bb20ba3b6647dcd0d43794a2`; main Foundation run
`45179212522` aynı üç sürümde başarılı.

Canlı/yerel ayrımı: bu oturumda yeni 100 şirket SEC/değerleme taraması
başlatılmadı ve yeni artifact/skor üretilmedi. Son geçerli canlı sonuç
9/100 puanlı, 91/100 puansızdır. #136 kabul edilmedi. Aynı günkü
`US five issuer evidence expansion` run `45178797946` başarısızlığı,
PR #195'in 2/5 kabulü yeşil göstermeme amaçlı fail-closed sonucudur ve bu
100 şirket devir hattının CI sonucu değildir.

Sıradaki tek iş: `fresh100-live-request.json` değerini yeni, açık bir
tek-seferlik talep olarak güncelleyip ilk deneme fresh100 koşusunu başlatmak;
üç artifact'in aynı run/100 kimlik zincirini ve ardından tek skorlama
sonucunu doğrulamak.


## 23 Kasım 2026 — Beş şirket canlı tam zincir kabulü için yanlış-pozitif giderme

`scripts/audit_us_five_live_run.py` beş şirketin gerçek SEC batch, skorlu rapor, eksik GAAP ve son kabul arşivlerinin aynı GitHub Actions çalışmasında üretilmesini açıkça kontrol eder. Eksik dosya, 5/5 dışında puan, tamamlanmamış karşılaştırma veya açık kaynak boşluğu için makine okunabilir `us-five-stage-audit.json` dosyası üretir ve iş akışını başarısız sonlandırır. Önceki iş akışındaki eksik SEC_USER_AGENT gizlisinin başarıyla atlanması engellenir. Geçmişten gelen ve beşli pilot için geçerli olmayan canlı test sayıları yeni puan diye gösterilmez.

**Test/kabul kanıtı:** PR CI, ana dal canlı koşum ve bunların arşivleri ayrı ayrı raporlanacak. Bu değişiklik tek başına NVDA/AMZN/GOOGL finansal kapsam / GOOGL çoklu hisse sınıfı modelini çözmez. Araştırma genişlemesiyle yatırım uygunluk onayı aynı şey değildir; hiçbir otomatik emir/katılım onayı eklenmedi.

**Sonraki öncelik:** Canlı run artefaktlarından en dar gerçek engeli düzelt; gereksiz 14 alan toplama/karşılaştırma tekrarlarını önle; beşlik kritik kaynak ve skor zinciri kanıtlanmadan 25'in kabulünü ilan etme.

# Development status

## 23 Kasım 2026 — genel SEC eksik-veri işçisi, araştırma kanıtı (PR / CI doğrulaması bekleniyor)

Genel `plan_missing_financial_data.py` çıktısındaki ABD/SEC eksiklerini sınırlı CIK grupları halinde araştıran `run_sec_gap_recovery.py` eklendi. Mevcut `SecCompanyFacts` ve kısıtlı HTTP taşıyıcısı kullanılır; şirket başına bir CompanyFacts snapshot'ı, eski gözlemleri tekrar indirmemek için SQLite kayıtları, özgün yanıt SHA-256'sı, accession/filing tarihleri ve exact/scope/missing durumları bulunur. Bu ilk işçi SEC kaynaklarını sorgular, fakat değerleri skor motoruna yazmaz; BIST/EU işçileri henüz yoktur. `unified_us_five_source_gaps.py` kayıp alanın dönem başlangıç/bitişini yeniden taşır. `unified-us-five-proof.yml` ana dal canlı raporundan sonra araştırma kanıtını/artifact'ini saklayacak.

**Kabul durumu:** Bu commit için PR CI ve gerçek ana dal SEC çalıştırması henüz doğrulanmamıştır; canlı 5/5, 100 şirket veya otomatik tamamlama iddiası yok. GitHub Actions geçici çalışma diskindeki SQLite, sonraki Actions oturumuna otomatik geri yüklenmiyor; iş akışları arası kalıcı checkpoint için ayrı restore+kanıt veya onaylı kalıcı depo zorunlu. Testlerde ağsız sahte CompanyFacts yanıtı kullanıldı; bu canlı kaynak doğrulaması değildir.

**Tek sonraki öncelik:** PR CI başarı, merge sonrası canlı SEC evidence artifact; sonra kontrollü checkpoint restore ve kaynaklı exact fact'lerin sürümlü doğrulama sözleşmesi. Katılım ve gerçek emir kapalı.

## 22 Kasım 2026 — #136 kohort kapısı canlı zincirde doğrulandı

21 Kasım zamanlanmış [değerleme run 44926547883](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/44926547883)
başarıyla tamamlandı ve `valuation-source-state` artifact `14716514284`
üretildi; GitHub digest'i
`sha256:53c07e8eadd39ebf423347c575bf8d6cfe1a693890872c70949d8b1119167693`.
Bu paket finansal kaynak olarak run `44526775886` kimliğini taşıdı.

Bağlı [skor run 44928723229](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/44928723229)
gerçek artifact'leri indirdi. PR #162 ile eklenen kohort kapısı,
`finansal=100`, `değerleme=100`, `değerlemede_eksik=100`,
`değerlemede_fazla=100` sonucuyla fail-closed durdu. SEC staging,
dönem planı, karşılaştırma, skorlama ve değerleme boşluk denetimi adımlarının
tamamı atlandı. Yeni skor veya geçersiz 0/100 raporu üretilmedi; skor artifact'i
yok. Bu, yerel fixture değil gerçek GitHub Actions/artifact zinciri
doğrulamasıdır.

Son geçerli canlı sonuç değişmedi: aktif yeni kohortta 9/100 puanlı,
91/100 puansız; 51 model dışı sektör, 22 finansal inceleme,
13 değerleme kanıtı ve 5 kritik finansal inceleme engeli. #136 kabul edilmedi.
Bu oturumda yeni SEC isteği, toplayıcı, MotherDuck yazımı, ücretli servis
ve yatırım işlemi yoktur.

Sıradaki tek iş: aktif `common100` CIK+sembol kümesiyle birebir eşleşen
yeni finansal state/evidence üretim yolunu, sequence sınırını veya eski
checkpoint'i gevşetmeden tasarlayıp test etmek; ancak bundan sonra aynı
kohorta ait değerleme ve tek canlı skorlama çalıştırılabilir.


## 21 Kasım 2026 — #136 eski finansal kohort fail-closed kapısı

#136 için önceki canlı hatanın kök nedeni skor öncesinde kapatıldı. Yeni
`scripts/verify_score_input_cohort.py`, finansal batch ile değerleme raporunun
tam CIK + sembol kümesini karşılaştırır; boş, yinelenen, geçersiz veya farklı
kohortta skor başlamadan hata verir. `first-live-score.yml` bu denetimi
finansal ve değerleme artifact'leri indirildikten hemen sonra çalıştırır.
Kaynak sırası, finansal fact eşlemesi, skor ağırlıkları ve yatırım kararı
değişmedi.

Yerel: `python -m unittest -v tests/test_verify_score_input_cohort.py`, 3/3
başarılı. GitHub: PR #162'nin kod head'i `96fbfbc742d950d17bc61980119e1f3e58ed64d1`,
Foundation run `44903708568`; Python 3.11/3.12/3.13 başarılı. Bu oturumda
canlı SEC/değerleme taraması, MotherDuck yazımı veya yeni skor yapılmadı.
Son doğrulanmış canlı sonuç değişmedi: yeni aktif kohortta 9/100 puanlı,
91 puansız; 51 model dışı sektör, 22 finansal inceleme, 13 değerleme kanıtı,
5 kritik finansal inceleme engeli.

Sıradaki tek iş: aynı aktif 100 şirket kümesine ait finansal ve değerleme
artifact'lerini ortak kaynak zincirinde üretip bu kapıdan geçirmek; ardından
tek canlı skorlama ile şirket bazlı kalan #136 engellerini doğrulamak.


## 20 Kasım 2026 — #135 canlı skorlama kaynak kapısı kabul edildi

En düşük açık zincir kapısı #135'in son koşulu gerçek `first-live-score.yml`
çalışmasında doğrulandı. [Run 44589474319](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/44589474319)
genel sonuçta başarısız olsa da önce sabitlenmiş
`sec-stage1-original-raw-evidence` arşivini indirdi; artifact kimliği, ZIP
digest'i, iki CIK/accession ve özgün SEC CompanyConcept SHA-256 değeri
başarıyla doğrulandı. Skor manifestindeki `supplemental_sec_evidence`:
2 özgün kaynak doğrulandı, SWKS için 1 seçilmiş finansal fact eşleşti,
NVDA seçilmiş dönemle uyuşmadığı için değiştirilmedi; `financial_facts_substituted=0`,
`provider_order_changed=false`, `scoring_weights_changed=false`,
`investment_approved=false`. Kanıt artifact `14563731611`, ZIP SHA-256
`677806fb65935289b996ea1aa8a844fea2affe5d6f2a6da18ec32706e99b3673`.

Canlı/yerel ayrımı: bu sonuç gerçek GitHub Actions ve gerçek arşiv indirme
kanıtıdır; bu oturumda yeni yerel fixture testi veya MotherDuck yazımı yoktur.
#135'in ham SEC → kontrollü staging → finansal batch replay → canlı skor
SHA kapısı zinciri kabul edilmiştir.

Aynı run'ın sonraki `audit_score_valuation_gaps.py` adımı
`skor ve değerleme şirket kimlikleri uyuşmuyor` hatasıyla durdu. Nedeni,
aktif 100 şirket değiştirildikten sonra yeni değerleme kohortunun eski
100 şirketlik finansal batch ile eşleştirilmesidir. Rapor 0/100 üretmiştir;
bu yeni skor veya veri kalitesi sonucu değildir ve kabul edilmez.
Yeni bağımsız kohort run `44554274252` ise artifact
`14548736470` içinde 9/100 puan üretmiştir; bu ayrı test #136/#137
kabulü değildir.

Sıradaki tek iş: #136 kapsamında aktif yeni 100 kohort için finansal ve
değerleme artifact kimliklerini aynı kaynak zincirine bağlamak; eski
checkpoint'i yeni kohorta taşımadan kimlik eşleşmesini test etmek ve sonra
tek canlı skorlama çalıştırmak.


## 19 Kasım 2026 — 1. aşama SEC gerçek ham SHA ve puanlama kaynak koruması

**Gerçek kaynak kanıtı:** PR #150 CI Python 3.11/3.12/3.13 başarılı,
main commit `4d93cab29b7e221d6c3e21cfc1976225d2167db5`.
Ana dalın açık istek dosyası ile SEC CompanyConcept'den iki doğrudan
orijinal JSON indirmesi [GitHub run 44543645240]
(https://github.com/fatalvayn-dot/us-equity-research/actions/runs/44543645240)
**success**. `sec-stage1-original-raw-evidence` artifact ID
`14539511083`, zip digest
`sha256:9e9221a0f4cd98faaa02508b28538f25f83d4baa9fe1982b58bfb9eaf3234576`.
CIK 0001045810, 10-K `0001045810-26-000021`, 2026-01-25,
Liabilities 49.510.000.000 USD: SEC ham yanıt 11924 bayt,
SHA-256 `640d99b08c00320f488a48cd60c75258d57ddf7d6fea86a6490b8cd718551c03`.
CIK 0000004127, 10-K `0000004127-26-000055`, 2026-10-02,
Liabilities 3.721.100.000 USD: 18180 bayt,
SHA-256 `999be6a1a9188eb8d085f48f1a1b25976926ca318384d0db2b0d79001cbba379`.
SEC kaynak gövdelerinin kimlik/accn/dönem/filing/tutar eşleşmesi
**iki kez aynı arşivden** başarıyla doğrulandı. Bu, SEC
CompanyConcept HTTP yanıtı hash'idir, tüm 10-K HTML hash'i değildir.

**Veritabanı:** Kullanıcı onayıyla, yalnız bu 2 kamusal kayıt
`my_db.main.sec_evidence_staging` içinde `source_verified`
ve özgün SHA-256 ile güncellendi; SELECT iki kaydı doğruladı.
Kişisel portföy/anahtar ve gerçek emir yok.

**Puanlama koruması:** PR #150 ile `sec_attestation.py` ve
`build_current_scores.py` isteğe bağlı resmî SEC ham kaynak
eşleştirmesini ekledi; seçilmiş `liabilities` mevcut fact'i
tam accession/dönem/tutar eşleşirse kontrol eder, çelişirse
başlamadan durur. Hiçbir yeni mali fact ikame edilmez,
Yahoo > SEC > Nasdaq > Finnhub sırası ve ağırlıklar değişmez.
PR #151 (bu dal), doğrulanmış arşiv ID/digest'i mevcut
`first-live-score.yml` akışına bağlar ve eski gerçek 100 şirket
finansal paketinde iki kez ağsız replay için ayrı onaylı iş akışını
oluşturur. **CI ve gerçek finansal batch replay sonucu henüz
doğrulanmadan kabul edilmiş sayma.** 100/100 puan veya katılım
uygunluğu otomatik onay değildir.

Sonraki tek iş: PR #151 CI; başarılıysa merge ve kullanıcı yetkili
bir defalık `sec-stage1-financial-replay-request.json`
çalıştırması; orijinal finansal seçili satırlar eşleştiğinde
kanıt/engelleri issue #135'e kaydet.


## 19 Kasım 2026 — 7. aşama Türkçe karar destek görünümü (CI bekliyor)

#141 araştırma ön hazırlığı: mevcut `scoring`, `score_html`
ve Türkçe rapor çıktıları korunarak ayrı bir kanıt-koruyucu
`decision_report.py` eklendi. Finansal/büyüme/kârlılık/nakit
bileşenleri, değerleme, risk, katılım denetimi ve gerçek uzman
kararı ayrı alanlara yazılır. Katılım araştırma kapısı
onaylanmadıysa `bilinmiyor`, koşullu geçmişse sertifika
değil. Karar alanı `null`, yatırım ve otomatik emir `false`.
Verilmemiş komisyon, EUR getirisi ve endeks verisi sıfır
sayılmaz. Puansızların engelleri ve özgün kaynak referansları
korunur; yeni skor, piyasa isteği veya emir yok.

`scripts/export_decision_report.py` verilen yerel zaman damgalı
rapordan salt-okunur Türkçe Markdown üretir, kaynak SHA-256'sını
makbuza koyar. `tests/test_decision_report.py` sentetik karar
sözleşmesini ve daha eski tarihte kaydedilmiş 100 şirket
skor arşivinin görünümünü sınar. Eski arşivin 18 puanı ile
19 Kasım canlı 23/100 sonucu karıştırılmamalı.
#135–#140 üretim kabulü açık, #141 kapanmadı.
PR ve CI durumu ayrı doğrulanacak.


## 19 Kasım 2026 — Aşama 6 katılım araştırma filtresi (CI bekliyor)

#140 kapsamında banka/sigorta kalıcı dışlama korunurken faaliyet,
hisse türü ve borç/faiz getirili nakit/uygunsuz gelir oranları için
**üç durumlu** kaynak denetim prototipi geliştirildi.
`src/equity_research/participation_screen.py` farklı piyasalarda
tam kaynak kimliği, rapor dönemi, SEC/KAP/LEI isim alanı, timestamp,
tam finansal pay/payda tanımı ve SHA-256 referansını kontrol eder.
Kaynak kimliği veya standart/kriter eksikse `bilinmiyor`, kanıtlı
yasak iş/finansal eşik aşımı varsa `uygunsuz`, tüm kullanıcıca
sağlanan değerlendirme kuralları geçerse yalnız
`kosullu_esik_gecisi` sonucu verir. Bu, katılım uygunluğu sertifikası,
endeks üyeliği veya yeni AL izni değildir. Üretim skoru
ve gerçek alım-satım devresi değişmedi.

Sabit yatırım standardı oranı **yoktur**; `tests/test_participation_screen.py`
içindeki numerik örnekler tümüyle sentetiktir. 0 gerçek şirket
uygunluk onayı. Veri sağlayıcı API'sine ağ çağrısı yapılmadı.
`docs/reviews/PARTICIPATION_GATE_STAGE6_2026_11_19.md`
açık kabul kapılarını ve yöntem gereksinimlerini listeler.

Ön koşul #135–#139 açık, #140 üretim için kapatılamaz.
Bu PR'nin CI/merge kaydı ayrıca doğrulanmalıdır.
Sonraki tek iş: tanımlı yayınlanmış bir katılım standardını ve
örnek şirket orijinal faaliyet/finansal raporlarını kanıtlayarak
araştırma filtresini gerçek kaynağa bağlamak.


## 19 Kasım 2026 — Aşama 5 BIST/Avrupa kaynak ve döviz denetimi (CI bekliyor)

#139 hazırlığı, ön koşullar açıkken araştırma seviyesinde yapıldı.
KAP resmî şirket özetlerinde ASELS, TUPRS, BIMAS kimlik bağlantıları;
Avrupa resmî şirket kaynaklarında SAP, IFX, DTE yatırımcı ilişkileri;
ESMA ESEF ve ECB EXR kur sözleşmesi incelendi.
Borsa İstanbul fiyatları lisanslı dağıtıcı ve DataStore şartlarına tabidir.
`src/equity_research/regional_evidence.py`, altı kamusal kaynak
sayfasının tam adres kimliğini ve ECB referans CSV'sinin USD/TRY-EUR
seri kimliğini, tarihini, tutarını ve ham bayt özetini çevrimdışı
denetler. Bu kaynaklar yatırım puanı, uygunluk veya tarihsel getiri
üretmez; resmî tekil bilanço/özgün iXBRL kanıtı ayrıca gerekir.
Regresyon testleri `tests/test_regional_evidence.py`; kapsam notu
`docs/reviews/REGIONAL_SOURCES_STAGE5_2026_11_19.md`.
Bu kod için henüz gerçek ECB döviz yanıtı ya da şirket finansal
kalemi canlı doğrulanmadı. PR, CI ve merge ayrı doğrulanmalıdır.

Aşama 3 SEC yenileme run `44526775886` 19 Kasım 13.00 UTC'de
henüz sürüyordu. #135–#138 kabulü tamamlanmadığından #139
**üretim için geçerli** sayılmaz. Tek sonraki iş: ilk KAP ve ESEF
özgün bildirimlerine kaynak-yayın anı doğrulaması, kota ve lisans
politikası içinde salt okunur tanılama; sonra finansal sınıflandırma.


## 19 Kasım 2026 — Finansal toplama sequence-11 kontrollü yeniden açma (PR/CI bekliyor)

Ana iş: #136 finansal ve değerleme kaynaklarının 8 Kasım'dan yeni SEC bildirimlerine güncellenebilmesi.
#135'teki ham SEC ve MotherDuck uçtan uca kabulü henüz açık; aşama 3 üretim kabulü yok.

Finansal state lineage: root run `42223465006`, sequence-10 son doğrulanmış
run `42455760184`, immutable `live-acceptance-state` artifact
`13608291162`, GitHub SHA-256
`425b11a0eb6143e34a7cb937317b5e41814b0b8a3297483b8db7ff6e2baa0dfd`.
19 Kasım'da GitHub artifact **expired=false** olarak doğrulandı. Bu,
orijinal finansal kaynakların *yeni* olduğu anlamına gelmez;
finansal veri kesimi 8 Kasım. 19 Kasım puan run `44455019457`: 100
adaydan 23 araştırma puanı (77 puansız). SWKS 10-K 10 Kasım tarihli,
eski financial state'de yok.

Kod: `MAX_REVIEWED_SEQUENCE` değerini **11** ile sınırla; sıra-10
devamını yalnızca yukarıdaki özgün run ve artifact hash'i ile doğrula;
yeni birleştirme sonrası `docs/operations/financial-collection-request.json`
ana dala kaydedilirse bir defalık `push` çalışması başlasın. Rate-limit,
SEC User-Agent, SHA-256, SQLite bütünlüğü, kira kontrolü ve kayıp/bozuk
artifact'ten geriye dönüş yasağı değişmez. İş akışı sonucu ve CI
doğrulanmadan bu geliştirme bitmiş sayılmaz. Sequence-11 sonrası
yeni veri toplama yine bloke olacaktır; önce yeni paketi denetle.

Sıradaki tek iş: CI ve inceleme başarılıysa ana dala merge, açık
finansal çalıştırma isteği; gerçek 100 şirket raporundaki yeni kanıt
paketleri ve puansız gerekçelerini incele, sonra #137 aşama 3 geçişini değerlendir.


## 19 Kasım 2026 — Sekiz aşamalı görev zinciri ve SEC veri köprüsü

GitHub #134 ana görev ve #135–#142 sıralı alt görevler açıldı. Etkin günlük
araştırma otomasyonu aynı zincire yönlendirildi; yeni paralel otomasyon eklenmedi.

#143 değişikliği: salt okunur Firecrawl Alexandria denetçisini kullanarak SEC
staging CSV'si ve SHA-256 manifesti üretme, çelişki/kimlik/DECIMAL hassasiyeti
kontrolü. Üç Python sürümünde CI geçti ve main'e birleşti (`8b6337c9`).
MotherDuck `my_db.main.sec_evidence_staging` 15 sütunlu şeması doğrulandı;
salt okunur sorguda 0 kayıt vardı. CSV hazır olması veritabanına aktarım
veya yatırım skoru anlamına gelmez.

Firecrawl Alexandria SEC CompanyConcept üzerinden NVDA `Liabilities`
(2026-01-25, 49.510 milyon USD, accession 0001045810-26-000021) ve
SWKS `Liabilities` (2026-10-02, 3.721,1 milyon USD,
0000004127-26-000055) canlı okundu. Bunlar üçüncü taraf sağlayıcının
SEC-kaynaklı yapılandırılmış sonuçlarıdır; özgün SEC HTTP gövdesi/hash
kontrol edilmedi. Aynı örnekler 29 finansal engelin çözüldüğünü kanıtlamaz.

Bu dalda #144 özgün SEC companyconcept JSON baytlarını hash'leyip kavram,
dönem, birim, accession ve tutarı birebir karşılaştıran salt okunur bir
araç ve ağsız negatif testler hazırlandı. CI ve main merge sonucu ayrıca
doğrulanmadan tamamlandı denmeyecek. Gerçek MotherDuck INSERT için açık
veritabanı yazma onayı gerekli. Son doğrulanmış üretim skoru hâlâ 20/100;
100 uygun şirketlik kabul ve sonraki aşamalar açık.

Sonraki öncelik #135'in gerçek ham SEC verisi doğrulamasını çalıştırmak,
izinli MotherDuck yüklemesi ve tekrar-gözlem denetimini yapmak; #136'ya
ancak kabul kapısından sonra geçmek.


## 18 Kasım 2026 — 100 aday için tam piyasa toplama bütçesi

PR #127 sonrasında ana dal `ac921dfa3ff81e46583c9c37150c3ab7a6792116`.
Gerçek kaynak tekrarında 20 skor ve 35 değerleme engeli var; 20 adayın fiyat
yanıtı eski kaldı. Günlük 250 GET sınırı, boş önbellekte 100 aday için gereken
1 kimlik + 100 × 5 kaynak isteğinin tamamını karşılamıyordu.

Günlük ve elle varsayılan bütçe, mevcut toplayıcının zaten izin verdiği
501 GET üst sınırına alındı. Küçük ve sıfır bütçeli açık seçimler korunur.
Sıradan kod/workflow değişikliği veri toplamayı başlatmaz. Yalnız main'deki
`docs/operations/valuation-collection-request.json` değişikliği, kullanıcının
istediği hemen çalıştırma yoludur. Günlük program, tek çalışma kilidi,
kaynak seçicileri, devam bütünlüğü ve 15 dakikalık canlı önbellek korunur.
Yeni izin, ücretli servis veya para işlemi yoktur.

23 hedefli test geçti. İki yeni sentetik entegrasyon, gerçek kimlik/hisse/fiyat/
geçmiş ayrıştırıcılarıyla 100 adayı sınadı: 501 GET bütün kaynak basamaklarını
tamamladı; 250 GET bazı adayları bekletti. Bu canlı veri başarısı değildir.
CI ve gerçek toplama sonucu henüz bekleniyor; 100 skor/MVP kabulü verilmedi.
Sonraki iş, bu istekle başlayan gerçek değerleme ve bağlı skor sonucunu incelemek.

## 18 Kasım 2026 — Toplu puanlamada fiyat kanıtının aktarımda eskimesi

Son gerçek skor `44369799600`, değerleme `44366041370` ve finansal
`42455760184` kayıtları incelendi. Skor ZIP SHA-256 değeri Actions
makbuzuyla eşleşti. 77 adayda değerleme fiyat aşaması `stale_response`:
AAPL yanıtı 18.13.03 UTC, puan kesimi 18.32.03 UTC. Canlı toplayıcının
15 dakikalık yanıt önbelleği, toplu araştırma raporu için de kullanılıyordu.

Yeni `operating-sector-research-batch-v2`, fiyat ve piyasa geçmişi için
60 dakikalık açık yanıt yaşı politikası kullanır. Canlı toplayıcı ve
eski iki model 15 dakikada kalır. Özgün fiyat/erişim tarihleri ve hash'ler,
4 günlük seans fiyatı yaşı, şirket/döviz/sektör/finansal kontroller korunur.
HTML, Markdown ve JSON bu toplu araştırma politikasını açıkça gösterir.

914/914 yerel test ve kesin kod head `a742e71233752881b52e5bfe90f67df3797e2b8e`
için CI `44387951579` üç Python sürümünde geçti. İlk tam testte görülen
Markdown kaynak tarihi gösterim hatası düzeltildi. PR #127 gerçek kaynak
denemesi `44387418509`, aynı 18 Kasım 18.32 UTC kesiminde 100 adayı
sıfırdan 20 puana çıkardı. Girdi makbuzları ve kaynak paketi özetleri eşleşti.
Bu tarihli yeniden hesaplamadır; yeni finansal veri veya canlı fiyat yenilemesi değildir.

Kalan 80: 35 değerleme kanıtı, 29 tam finansal inceleme/eksik alan,
11 kalıcı finans sektörü dışlaması, 2 kritik finansal inceleme,
2 desteklenmeyen sektör ve 1 son yıllık dönem teyidi. 35 değerleme
engelinin 20'sinde eski yanıt süresi hâlâ aşılmıştır; yeni kaynak toplama
bütçesinin kapsaması ayrıca çözülmelidir. 29 finansal engelin önemli
bölümünde eksik yükümlülük etiketi vardır. Banka/sigorta adayları kabul
hedefine sayılmaz. Tam MVP kabulü açık.

Kanıt: `docs/evidence/batch-market-freshness-2026-11-18.json`.
Sonraki öncelik: 35 değerleme adayının eksik/eski kaynaklarını tamamlamak;
ardından 29 finansal eksik için özgün yıllık belgedeki kesin kavramları işlemek.


## 18 Kasım 2026 — Değerleme devamını başarısız yeniden denemeden kurtarma

Main `ee31816b7043d87d170a8db117b5bb85af313bdc` (#125).
Son skor `44239340024`, 18 Kasım 04.45 UTC kesiminde 0 puan,
100 puansız: 85 değerleme, 11 kalıcı finans sektörü dışlaması,
2 kritik finans incelemesi ve 2 sektör modeli engeli. Finansal kaynak
`42455760184`. ZIP ve rapor dosya özetleri doğrulandı.

`44237805936` deneme 1 başarılı, toplama, kaynak devamlılığı
ve artifact yayını geçti. Deneme 2 mevcut yeniden-deneme korumasında
toplama başlamadan durdu ve run sonucunu başarısıza çevirdi.
`44281295470` bu nedenle devam paketini reddetti. Düzeltme yalnız
incelenen run/commit/artifact/digest bileşimini, ilk denemenin
başarısını, tam iş listesini ve sonraki denemede toplamanın atlandığını
doğrular. Aynı yeni toplayıcıyı tekrar çalıştırma koruması sürer.

Gerçek GitHub metadata'sıyla ağsız seçici entegrasyonu son paketi
`44237805936` olarak seçti. Büyük değerleme ZIP'i 512 MiB indirme
aracı sınırına takıldı. Bu oturumda SQLite/source gövdeleri tekrar
doğrulanamadı. Normal Actions indirmesinden sonraki bütünlük adımı
çalışmadan yeni üretim kabulü verilmez. 68 Crible adayı için mevcut
finansal arşiv ve depo kaynakları ayrı denetim kuyruğuna alındı.

## 17 Kasım 2026 — 100 aday karşılaştırma bütçesi için PR (CI bekliyor)

İlk gerçek skor iş akışındaki `--maximum 14` sınırı, mevcut 14 şirketlik
değerleme inceleme grubuna göre sabitlenmişti. Aday evreni 100 olsa da
karşılaştırma planlayıcısı daha fazla uygun şirketi alamıyordu. Ayrı dalda
iş akışı sınırı 100'e çıkarıldı ve 14'ü aşan uygun adaylarla regresyon
testi eklendi. Var olan SEC kaynak hash'i, tam dönem, SIC/finans dışlama,
piyasa kanıtı ve 9 finansal alan kapıları **değiştirilmedi**.

Bu değişiklik mevcut 13 puanı artırdığı veya eksik alanları tamamladığı
anlamına gelmez. PR/CI ve yeni gerçek skor çalışması tamamlanmadan
100 şirketlik MVP kabul edilmez. Dış Crible değerleri kaynak kanıtı
yerine geçmez. Sonraki tek iş: başarılı CI sonrası aynı 100 adayın
kaynaklı yeniden puanlaması ve puansızların nedenlerini raporlama.

## 17 Kasım 2026 — SWKS mali yıl kanıtı

Başlangıç main `1a58ef3a2d4f2ffaeb0eecab81786d7645570c94` (#122).
Son Foundation `44064150138` başarılı. Açık Crible #121 ve
sağlayıcı/değerleme PR'ları bu SEC araştırmasıyla çakışmadı.

SWKS CIK `0000004127`, 10-K accession `0000004127-26-000055`.
SEC kabulü 10 Kasım 21.17.18 UTC. Özgün iXBRL ve CompanyFacts,
aynı accession, USD ve bağlamda 2025-10-04–2026-10-02 ve
2024-09-28–2025-10-03 dönemlerinde 12/14 alanı birebir doğruladı.
İki dönem sırasıyla 52 ve 53 hafta. `ProfitLoss` ve
`PaymentsToAcquireProductiveAssets` iki dönemin de tam bağlamında
yok. `NetIncomeLoss` ve maddi duran varlık alım ödemeleri ayrı
kavramlardır. Hasılat %3,11, faaliyet nakit akışı %57,73 azaldı.
Hafta farkı nedeniyle bunlar bildirilen yıllık tutarların ham
karşılaştırmasıdır. Yerel karşılaştırma planı kabulü ve tam
etiket eşleştirmesi geçti. Üretim arşivi ve skorlar değişmedi.

Sonraki öncelik SWKS için kaynak sırası korunarak tek adaylı
aday veri paketi oluşturmak ve tamamlama öncesi puan girdileriyle
uyumunu doğrulamak. Katılım uygunluğu ve kota ölçümü mevcut değil.

[Özgün SEC belgesi](https://www.sec.gov/Archives/edgar/data/4127/000000412726000055/swks-20261002.htm)

## 16 Kasım 2026 — SEC bildirimleri ve finansal yenileme kapsamı

Başlangıç main `17e13de418a052fd673db530c8b6c574e6ce5535`.
16 Kasım skor koşusu `43861287516`, 100 aday ve 13 skor içeriyor.
Skor arşivi SHA-256 ve iç dosya özetleri doğrulandı. Kaynak
makbuzundaki finansal batch özeti, `42455760184` arşivindeki
8 Kasım 07.01 UTC kesimiyle eşleşti. `43859075620` koşusu
toplama adımını atladı ve yeni finansal paket üretmedi.

8 Kasım kesiminden sonra, EDGAR'ın 9, 10, 12 ve 13 Kasım
günlük endeksleri eski evrendeki sektör filtresinden geçen
89 CIK ile eşleştirildi. 11 Kasım EDGAR tatili. 16 Kasım
endeksi deneme sırasında HTTP 503 döndürdü ve kapsama alınmadı.
13 şirkette 16 seçili form bulundu. Bunlardan tek dönemsel
bildirim SWKS'nin `0000004127-26-000055` sayılı 10-K'sı.
SEC kabulü 10 Kasım 21.17.18 UTC, dönem sonu 2 Ekim 2026.
Kayıtlı yıllık girdilerin dönem sonu 3 Ekim 2025. Diğer 15
form 8-K veya 8-K/A ve olay incelemesi için ayrı tutuldu.

Uygulama kodu, skor ve üretim arşivi değişmedi. Sonraki tek iş,
SWKS'nin 10-K'sını kullanarak 14 finansal alanı ve yıllık
karşılaştırma dönemini ayrı bir aday çalışmasında doğrulamak.
Kullanım oranı ölçülemedi.

## 15 Kasım 2026 — Günlük özet ile araştırma paketini doğrulama

Main başlangıcı `9ddcc809e72ae5f566fdad38b08a35555e50d177`.
Günlük özet `43710167029` başarılı. Arşiv özet ve CRC
doğrulamasından geçti. 23 fiyatın tamamı 13 Kasım seansına ait
(ABD 13, BIST 6, Avrupa 4). 4 hareket araştırma kuyruğunda.
Son iki günlük özet hatası eski geliştirme dalına ait ve iş adımı
kayıtları dönmedi. Güncel main'de aynı başarısızlık gözlenmedi.

Araştırma paketindeki fiyat veya araştırma kuyruğu, aynı kaynak
zamanını taşısa dahi değiştirilebiliyordu. Analist devri artık günlük
özetten mevcut yöntemle yeniden üretilen paketle tam eşleşme arar.
22 yerel test geçti. Gerçek arşivle günlük giriş komutu özgün JSON
ve Markdown çıktısını birebir üretti. Dal `fix/bind-analyst-handoff-source`.

Skor koşusu `43708399717` arşivinde 100 aday ve 13 puan var.
Finansal paket `42455760184`, veri kesimi 8 Kasım 2026 07.01 UTC.
Günlük fiyat özetinin başarılı olması finansal yenileme veya katılım
uygunluğu kanıtı değildir. Yatırım kararı ve performans üretilmedi.
Kota ölçümü erişilebilir değil. Sonraki öncelik, güncel finansal
bildirimleri kayıtlı finansal kesimle karşılaştırarak yenileme kapsamını belirlemek.

## 14 Kasım 2026 — Araştırma/geliştirme görev paylaşımı
Ana iş yeni çalışma politikasını kalıcılaştırmaktır. Başlangıç main:
f4aa6c4151465ac8f15689c7f4114d72205db69b. Açık PR: #106, #111, #112.
Son sekiz Actions çalışması başarılı; bu metadata veri kabulü değildir.
Son skor koşusu: 43568226404 (2026-11-14T06:49:52Z).
Son başarısız örnekler: 43263530449 ve 43263458957 (günlük özet),
43219432548 (#106 Foundation). Kök nedenleri bu oturumda doğrulanmadı.

Yeni politika ABD/BIST/Avrupa araştırmasını, banka/sigorta dışlamasını,
yatırım uzmanına karar devrini ve oturum başına tek ana işi belirler.
Eski PROJECT_BRIEF kapsamına güncel politika bağlantısı eklendi.
Kod ve finansal sonuç değiştirilmedi; yeni veri veya geçmiş performans
üretilmedi. Dal: docs/research-operating-policy-20261114.
PR/CI/birleştirme sonucu özel oturum raporunda kaydedilecektir.
Kota ölçümü erişilebilir değil. Sonraki tek görev: günlük veri özeti
iş akışının son başarısızlığının güncel main üzerinde sürüp sürmediğini
ve en yeni veri paketinin güncelliğini doğrulamak.

## 10 Kasım 2026 — Eksik skor girdilerini özgün yıllık belgeden ayırma

Başlangıç main `6bf77f3c9ed6a21db4a8a7b3081951d7f3f8023e` (PR #92),
ana dal CI `42768523803` başarılı. Son finansal üretim `42455760184`,
kök `42223465006`, sequence 10. 100 metadata, 100 adi hisse adayı,
98 finansal şirket, 961 kabul edilen değer ve 704 hesaplama.
SEC `42766552291` veri toplamayı atladı. Son denetimli değerleme
`42766626020`, skor `42767003664`: 5 puan, 72 sektör modeli,
19 değerleme, 2 tam ve 2 kritik finansal inceleme engeli.

Bekleyen skor girdisi denetimi, gelir ve maddi duran varlık harcaması
eksikse özgün 10-K içindeki istenen ve ilişkili etiketleri ayrı raporlar.
Dönem, kaynak URL'si, alınma tarihi ve SHA-256 çıktıda yer alır.
İlişkili kavramlar skor girdisi veya sağlayıcı kazananı yapılmaz.

67 hedefli test geçti. Gerçek üretim durumunun ZIP SHA-256 değeri
GitHub'daki `425b11a0eb6143e34a7cb937317b5e41814b0b8a3297483b8db7ff6e2baa0dfd`
değeriyle eşleşti. ZIP CRC, manifest ve SQLite bütünlük kontrolleri geçti.
Ağsız NVDA denetiminde 7 mevcut skor girdisi doğrulandı. Özgün 10-K
`0001045810-26-000021` (`5f16e34c2c3e8f9f8aa8ee4237226dd50d6b40f1b75bbcdee01573d3ae30bf8e`)
2025-01-27–2026-01-25 kesiminde iki dar etiketi bildirmiyor.
İlişkili `Revenues` 215.938.000.000 USD, `PaymentsToAcquireProductiveAssets`
6.042.000.000 USD. Yeni skor veya finansal değer üretilmedi.

Tekrar: `PYTHONPATH=src python scripts/verify_pending_score_inputs.py --state-dir <çıkarılmış-durum> --run-id 42455760184 NVDA`.
Sonraki iş, dar harcama tanımı için ayrı yıllık kanıt aramak ve toplam
gelirle iki dönemli model seçeneğini ayrı bir model incelemesinde değerlendirmek.
Tam MVP kabulü açık.

## 10 Kasım 2026 — Değerleme yayını öncesi kaynak devamlılığı

Başlangıç main `f016d658971e216c655501679781549d987aad69` (PR #91), main CI
`42759463335` başarılı. SEC `42766552291` toplama adımını atladı.
Son finansal üretim `42455760184`, sequence 10. 100 metadata,
100 adi hisse adayı, 98 finansal şirket, 961 değer ve 704 hesaplama.

Değerleme `42766626020` 51 kaynak isteği, 100 kimlik eşleşmesi,
34 tarihli hisse sınıfı, 12 geçerli fiyat ve 9 geçerli geçmiş
raporladı. Öncelik dilimi MRVL, CRM, INTU, NOW ve SNPS oldu.
Değerleme artifact'i `13740765312`, skor `42767003664`, skor
artifact'i `13740126653`. ZIP SHA-256 ve CRC geçti. Beş skor var.
95 puansız adayın 72'si sektör modeli, 19'u değerleme, ikisi tam,
ikisi kritik finansal inceleme bekliyor.

Değerleme önceden doğrulanmış kaynak gözlemlerinin URL, SHA-256
ve zaman üçlülerini toplama öncesinde kaydeder. Yayın öncesinde
yeni SQLite, kaynak paketi ve bu gözlemlerin tamamı doğrulanır.
Başarısız doğrulama skor zincirine geçişi durdurur, inceleme için
durum paketi korunur. 22 yerel test ve Bash sözdizimi geçti.

NVDA özgün 10-K accession `0001045810-26-000021`, kaynak SHA-256
`5f16e34c2c3e8f9f8aa8ee4237226dd50d6b40f1b75bbcdee01573d3ae30bf8e`.
Dönem 2025-01-27–2026-01-25, USD. Gelir `us-gaap:Revenues`
215.938 milyon USD. `us-gaap:PaymentsToAcquireProductiveAssets`
6.042 milyon USD tutarında ve maddi olmayan varlıkları da içeriyor.
Dar maddi duran varlık harcaması alanına alınmadı. Sonraki iş gelir
tanımının kaynağa sadık biçimde modelde ele alınmasını değerlendirmek
ve dar sermaye harcaması için bağımsız yıllık kanıt aramak.
Tam MVP kabulü açık.

## 10 Kasım 2026 — Skor için en güncel değerleme paketini doğrulama

Başlangıç main `8439496987bfa763166f35e594e250326e63f1c5` (PR #90), main CI
`42754214563` başarılı. SEC `42753893586` sequence sınırında veri
toplamadı. Son finansal üretim `42455760184`, sequence 10.
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilen değer ve 704 hesaplama.

Değerleme `42753997785` 51 kaynak GET yaptı. 100 kimlik eşleşmesi,
26 tarihli hisse sınıfı, 10 geçerli fiyat ve 10 geçerli geçmiş
kayıtlı. Artifact `13734722220`; skor `42754328726`, artifact
`13735470576`. İki ZIP'in SHA-256 ve CRC denetimi geçti. Skor makbuzu
değerleme raporu ve kaynak manifestiyle eşleşti. Altı skor üretildi.
94 puansız adayın 72'si sektör modeli, 19'u değerleme kanıtı, biri
tam finansal inceleme ve ikisi kritik finansal inceleme bekliyor.
Değerleme PR #90 öncesi commit'te çalıştı; yeni öncelik imlecinin
canlı etkisi bu koşuyla doğrulanmadı.

Skor iş akışı indirmeden önce ortak değerleme seçicisiyle kaynak
kimliğini güncel ve güvenli ana dal üretimine karşı doğrular.
19 hedefli test ve Bash sözdizimi denetimi başarılı. Gerçek Actions
metadata entegrasyonu yeni değerleme run kimliğini kabul etti ve
önceki kimliği reddetti. Sıradaki iş olağan değerleme koşusunda
öncelik imlecini doğrulamak ve NVDA'nın eksik yıllık gelir ile
sermaye harcaması kanıtını incelemek. Tam MVP kabulü açık.

## 10 Kasım 2026 — Canlı değerleme devri ve öncelik sırası

Başlangıç main `4068ab399e5df1471c37028864fea6758dd33325` (PR #89), main CI
`42746002684` başarılı. SEC `42746934662` sequence sınırında
toplamayı atladı. Değerleme `42747015607` doğrulanmış SEC
`42455760184` kanıtını ve önceki değerleme durumunu kullandı.
51 yeni kaynak GET çağrısı yaptı. 100 kimlik eşleşmesi, 27 tarihli
hisse sınıfı, 14 geçerli fiyat ve 13 geçerli geçmiş kaydı raporlandı.
Bunlar 100 güncel aktif adi hisse kabulü değildir.

Yeni değerleme artifact'i `13731856624`, yeni skor `42747454922`,
skor artifact'i `13732371007`. İki ZIP'in SHA-256 ve CRC denetimi
geçti. Skor arşivi 100 aday ve beş puan içeriyor. 95 puansız adayın
72'si sektör modeli, 17'si değerleme kanıtı, dördü tam finansal
inceleme ve ikisi kritik finansal inceleme bekliyor. Piyasa kanıtı
bekleyen 10 karşılaştırma adayının tamamı bu koşuda sorgulanmadı.
Finansal üretim sequence 10, 100 metadata, 100 adi hisse adayı,
98 finansal şirket, 961 değer ve 704 hesaplama.

51 GET bütçesiyle 14 adaylık öncelik listesinin beşi seçiliyordu.
Öncelik sırası artık normal tarama imlecinden bağımsız kaydedilir.
Aynı aday listesiyle sınırlı dilimler sırayla ilerler. Sıfır
bütçeli tekrar imleci değiştirmez. 72 hedefli test geçti.
Sıradaki iş yeni canlı koşularda öncelik diliminin değiştiğini ve
10 aday için piyasa kanıtı kapsamının arttığını doğrulamak. Tam
MVP kabulü açık.

## 10 Kasım 2026 — Değerlemede güncel SEC devam paketini seçme

Başlangıç main `f9415e20d5d0d09921a39e6c7dc7fa77b20afd0c` (PR #88).
PR head CI `42742523257` ve ana dal CI `42742949039` başarılı.
`42735472737` ve `42723992877` yeni SEC kanıtı üretmedi. Gözlenen
son gerçek finansal üretim `42455760184`, sequence 10. Durum artifact'i
`13608291162`, kanıt artifact'i `13607408956`. 100 metadata, 100 adi hisse
adayı, 98 finansal şirket, 961 değer ve 704 hesaplama kayıtlı.
Son skor `42717115072` beş puan, 21 değerleme, 72 sektör modeli ve
iki kritik finansal inceleme engeli içeriyor.

Değerleme her girişte mevcut SEC durum seçicisinin bulduğu en yeni
başarılı koşunun tek, süresi dolmamış kanıt paketini kullanır. Kayıp
veya kurtarma gerektiren yeni durum eski pakete dönüşü engeller.
Manuel kaynak kimliği aynı en yeni koşuyu doğrular. Kaynak toplaması
ve bütçe ayarları korunur.

42 hedefli test ve Bash sözdizimi kontrolü geçti. İki atlanan SEC
koşusunun ve son doğrulanmış üretimin gerçek Actions metadata'sıyla
ağsız entegrasyon `42455760184` ve eşleşen iki paketi seçti.
Sıradaki iş ana dalda normal değerleme ve skor zincirinin yeni
üretim kanıtını incelemek. Bu deneme yeni veri toplama sayılmaz.

## 10 Kasım 2026 — Atlanan değerleme işinden güvenli devam

Başlangıç main `aedec67a9e2487eb48565b1f4e78f01407232021` (PR #87).
Kesin head Foundation `42724187961` üç Python sürümünde başarılı.
Gerçek arşivlerle 100 aday ve beş puan çevrimdışı yeniden üretildi.
Boş karşılaştırma entegrasyonu tüm 100 adayı gerekçeleriyle raporladı.

Planlı SEC `42735472737` sequence sınırındaki arşivi tekrar
indirmedi ve veri toplamadı. Değerleme `42724077491` ile
`42735560168` kaynak seçerken durdu. GitHub, `42720500779` için
tek ve tamamen atlanan collect işini adım listesi olmadan döndürdü.
Yeni seçici bu durumu, yalnız koşu ve iş birlikte atlanmışsa ve
artifact listesi eksiksiz ve boşsa geçer. Eksik veya belirsiz
durum paketi ve kurtarma arşivi hâlâ inceleme gerektirir.

11 hedefli test başarılı. Gerçek Actions metadata entegrasyonunda
eski seçici hatayı yeniden üretti. Düzeltme son doğrulanmış değerleme
`42716717481` ve artifact `13718147549` kaydını seçti.
Finansal üretim `42455760184`, sequence 10, 100 metadata, 100 adi hisse
adayı, 98 finansal şirket, 961 değer ve 704 hesaplama. Son gerçek skor
`42717115072` beş skor, 21 değerleme, 72 sektör modeli ve iki kritik
finansal inceleme engeli içeriyor. Sıradaki iş olağan ana dal değerleme
koşusunda devam paketinin kullanıldığını ve gerçek toplama sonucunu
doğrulamak. Tam MVP kabulü açık.

## 10 Kasım 2026 — 100 adayın prototip radar çıktısı

Başlangıç main `fcbfc4aa34e98214a99097ae21324c4bfb0ce8f1` (PR #86).
Main Foundation koşusu `42720886983` başarılı. Gerçek skor koşusu
`42717115072`, değerleme koşusu `42716717481` ve sequence 10 finansal
koşusu `42455760184` ile eşleşiyor. Skor, değerleme ve finansal arşivlerin
indirilen dosya SHA-256 değerleri Actions kayıtlarıyla karşılaştırıldı.
100 metadata, 100 adi hisse adayı, 98 şirketten 961 finansal değer ve
704 hesaplama var. Plan 100 adayı değerlendirdi, beşini karşılaştırmaya
aldı ve 14 şirketlik üst sınıra ulaşmadı. INTU 78, MPWR 78, NOW 62,
SNPS 53, ON 51,5 puan aldı. Diğer 95 adayın 72'sinde sektör modeli,
21'inde değerleme kanıtı eksik, ikisi kritik finansal incelemede.

Karşılaştırmaya uygun aday bulunmadığında üretim akışı artık boş
karşılaştırmaları açıkça kaydedip tüm adayların gerekçeli radar raporunu
yayımlar. İki dönemden yalnız biri eksikse giriş reddedilir. İlk tam
yerel yeniden hesaplama bellek sınırında durdu. Kaynak paketinin
doğrulanmış geçici kopyası dosyada tutuluyor ve puanlayıcı her URL'nin
yalnız son geçerli yanıtını bellekte saklıyor. 37 hedefli test başarılı.
İş akışının YAML ve Bash sözdizimi de doğrulandı.

Sonraki adım, piyasa veya özgün hisse kanıtı bekleyen AAPL, MSFT, MU,
PLTR, AMAT, TXN, MRVL, CRM, SWKS ve TYL'yi olağan değerleme hattında
yeniden değerlendirmek. Bu oturumda yeni toplayıcı başlatılmadı.
100 puanlı hisse ve tam MVP kabulü açık.

## 10 Kasım 2026 — Sequence sınırındaki aynı paketi tekrar indirmeme

Başlangıç main `14ac90960d1d5bac680d9fb2c1742c6b0e728e2d` (PR #85).
Kesin PR CI `42719699558` üç sürümde başarılı. Yerelde tam 829
ve uyumluluk 794 testi geçti.

Planlı SEC koşusu, en yeni durumu mevcut seçiciyle bulur. Yalnız
önceden bağımsız denetlenmiş run `42455760184` ve artifact
`13608291162` kayıtlı SHA-256 ve sequence 10 ile eşleşirse
paketi tekrar indirmeden durur. Manuel çalışmada veya eşleşme
değiştiğinde tam SQLite ve kaynak denetimi çalışır. Kurtarma
paketi veya eksik artifact listesi seçimi durdurur. Schedule ve
manuel girişler sürer, push ek üretim koşusu başlatmaz.

38 hedefli test başarılı. Gerçek Actions paket metadata'sıyla
ağsız seçici denemesi, planlı koşuda indirmeyi atladı ve aynı
paketi manuel koşuda tam denetime bıraktı. Son finansal durum
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 değer
ve 704 hesaplama. Son doğrulanmış prototip `42717115072` 5 skor,
21 değerleme, 72 sektör modeli ve 2 kritik finans incelemesi
engeli içeriyor. Sıradaki adım, olağan ana dal koşusunda seçici
çıktısını ve bağlı değerleme paketini doğrulamak.

## 10 Kasım 2026 — Ağır arşiv testlerinin tekrarını azaltma

Başlangıç main `667c1e806d7517a90377472f39cb4399dda62161` (PR #84).
Kesin PR CI `42719052538` Python 3.11, 3.12 ve 3.13'te başarılı.
Yerelde 829 test geçti. Doğrulanmış üretim skor ZIP'inden çıkarılan
Türkçe HTML, manifest özetiyle eşleşti ve 100 aday ile 5 skor içeriyor.

CI tam testi Python 3.12'de sürdürür. Python 3.11 ve 3.13'te
arşiv tekrarına ayrılmış dokuz dosya hariç aynı keşif kapsamı
çalışır. Bütün sürümlerde durum komutu çalışır. Testler silinmedi.

Son prototip kesimi `42717115072`: 5 skor, 21 değerleme,
72 sektör modeli ve 2 kritik finans incelemesi engeli. Son
finansal üretim `42455760184`, sequence 10. 100 metadata,
100 adi hisse adayı, 98 finansal şirket, 961 kabul edilen değer
ve 704 hesaplama. Sıradaki sadeleştirme, doğrulanmış aynı paketin
sequence sınırında yinelenen indirme ve taramasını azaltmaktır.

## 10 Kasım 2026 — Çalışan prototipin teslimi ve değerleme akışının sadeleşmesi

Başlangıç main `3f7ff6ed9316737a1dd9257bf5cdf6c42c461b67` (PR #83).
Kesin PR CI `42712244989` ve main CI `42712768609` başarılı.
Skor `42717115072` (artifact `13717629947`) ve değerleme
`42716717481` bağlı. Skor ZIP özeti doğrulandı. 10 Kasım 02.03
kesiminde INTU, MPWR, NOW, SNPS ve ON puanlandı. 21 değerleme,
72 sektör modeli ve 2 kritik finans incelemesi engeli kaydedildi.
SEC `42716600541` paket üretmedi. Son finansal üretim `42455760184`,
kök `42223465006`, sequence 10. 100 metadata, 100 adi hisse adayı,
98 finansal şirket, 961 kabul edilmiş değer ve 704 hesaplama.

README'deki tek komut doğrulanmış üretim ZIP'inden Türkçe HTML
çıkarır. Gerçek skor paketiyle ağsız denendi. Yanlış özet ve
var olan çıktı dosyası reddedilir. Prototip teslimi tam MVP
kabulünden ayrı tutuldu.

Türetilmiş şirket engel özeti otomatik değerleme akışından ayrıldı.
Gerektiğinde mevcut denetim komutuyla üretilebilir. Günlük, SEC
sonrası ve manuel toplama yolları sürer. Akış dosyası değişikliği
tek başına yeni bir toplayıcı başlatmaz. Kaynak ve durum
bütünlüğü, kira, sequence ve istek bütçesi kontrolleri korunur.

Finansal plandaki 14 alanın tümü mevcut rapor, hesap veya risk
akışında kullanılır. Yahoo geçmiş isteğinin döndürdüğü ayrı
temettü olayları okunmaz. Aynı isteğin düzeltilmiş kapanışı,
fiyatı, hacmi ve bölünmeleri kullanılır. Temettü olayları ayrı
bir ağ çağrısı yaratmaz. Sıradaki sadeleştirme, ağır arşiv
testlerini hızlı PR kontrollerinden ayırmaktır.

## 10 Kasım 2026 — Değerleme kaynak engelinin nedenini koruma

Başlangıç main `3c2405f903ca6398814dc0d6d9e1ed012ed6dc82` (PR #82).
Kesin PR CI `42701468832` ve main CI `42702044421` başarılı.
Son değerleme `42707935093` (artifact `13713904102`) 51 GET,
1.260 kaynak gözlemi, 100 kimlik eşleşmesi, 26 tarihli hisse sınıfı,
15 geçerli fiyat ve 11 geçerli piyasa geçmişi kaydetti. İmleç
PFE'den ETN'ye ilerledi. Değerleme ve skor ZIP SHA-256 özetleri eşleşti.

Kaynak toplama raporu, mevcut hisse ve fiyat ret nedenlerini
`failure_detail` alanında korur. Geçerli fiyat bulunmadığında
geçmişin neden başlamadığını ayrıca kaydeder. Skor engeli izleme
raporu bu nedeni taşır. 35 hedefli test geçti. Son paketin özgün
SQLite yanıtlarıyla yapılan sıfır ağ entegrasyonunda CRWD'nin
sınıfa özgü model gereksinimi ve ADI'nin doğrulanmış hisse sınıfı
yeniden üretildi. İki şirketin son kesiminde fiyat bütçe bekledi.
Eski skor engeli çıktısı kendi doğrulanmış paketiyle birebir eşleşti.

Son skor `42708442946` (artifact `13714806730`), 10 Kasım 01.05
kesiminde INTU, MPWR, NOW, SNPS ve ON'u puanladı. 21 değerleme,
72 sektör modeli ve 2 kritik finans incelemesi engeli var.
SEC `42707792097` yeni paket üretmedi. Son finansal üretim
`42455760184`, kök `42223465006`, sequence 10. 100 metadata,
100 adi hisse adayı, 98 finansal şirket, 961 kabul edilen değer
ve 704 hesaplama. Sıradaki iş, olağan koşuda ADI için fiyat ve
geçmişi aynı kesimde doğrulamak ve CRWD'nin sınıf/bölünme
kanıtlarını model koşullarıyla karşılaştırmak.

## 10 Kasım 2026 — Değerleme devamının üretim kanıtı ve kaynak sürekliliği

Başlangıç main `a6c4fe51a008f49dafb9ff778ac3802b2a012757` (PR #81).
Kesin PR CI `42686337861` ve main CI `42686951113` başarılı.
PR #81 sonrasında değerleme `42690490711` ve `42699671898`
gerçekten toplama yaptı. Her koşu 51 yeni GET kaydetti.
Son koşunun doğrudan üst paketi `42690490711`, Actions iş kaydında
doğrulandı. Paketler `13705949205` ve `13710533407` GitHub
SHA-256 özetleriyle eşleşti. Son pakette üst koşunun 1.158
SQLite gözlemi korundu, 51 gözlem eklendi.

Salt okunur durum denetimine `--previous-state` eklendi.
İki paketin SQLite ve kaynak manifestleri bağımsız doğrulanır.
Bir gözlemin URL, SHA-256 veya alınma zamanı değiştirilirse
toplam kayıt sayısı eşit olsa bile devam doğrulaması durur.
8 durum ve 12 değerleme iş akışı testi geçti.

ADI'nin 9 Kasım 20:13 UTC kesiminde sınıfı, fiyatı ve geçmişi
doğrulandı. Son kesimde CompanyFacts gözlemi özgün tarihiyle korundu,
fiyat yenilemesi ve geçmiş bütçe bekledi. CRWD'nin sınıf engeli sürüyor.
Son skor `42700215861` (artifact `13711975323`), 9 Kasım 21:12 UTC
kesiminde INTU, MPWR, NOW, SNPS ve ON'u puanladı. Engeller 21
değerleme, 72 sektör modeli ve 2 kritik finans incelemesi. Skor
manifesti ve bağlı değerleme raporu doğrulandı, engel çıktısı eşleşti.

Son finansal üretim `42455760184`, kök `42223465006`, sequence 10.
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilmiş değer ve 704 hesaplama. SEC `42699527807` toplama adımını
atladı. Sıradaki iş, ADI için aynı skor kesiminde piyasa kanıtını
tamamlamak ve CRWD'nin sınıf ile bölünme uyumunu incelemek.

## 9 Kasım 2026 — Değerleme devamını iş başlamadan kapanan koşudan kurtarma

Başlangıç main `81706031005c4d69b56c1f4b0138bb8abbcbe221` (PR #80).
Kesin PR CI `42676584894` ve main CI `42677174968` başarılı.
SEC `42681395872` sequence sınırında toplamayı atladı. Değerleme
`42681519876` seçim adımında durdu ve paket üretmedi. Skor
`42681567436` atlandı.

Kök neden: `42671436322` ilk denemede GitHub iç sunucu hatasıyla
kapandı. GitHub hata kimliği `8ab1cd58-e8d4-427a-8c01-11e7e85d880c`.
Tüm denemeler için iş listesi boştu, artifact sayısı sıfırdı.
Seçici yalnız bu run, commit ve deneme numarası eşleştiğinde ve
paket ile iş bulunmadığında koşuyu geçer. Başlamış veya belirsiz
koşular ile kurtarma paketi içeren paket kayıpları durdurulur.
Gerçek Actions yanıtlarının ağsız tekrarında son üretim değerleme
koşusu `42654072673` (artifact `13691815112`) seçildi.
21 hedefli test başarılı.

Son finansal üretim `42455760184`, kök `42223465006`, sequence 10.
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilmiş değer ve 704 hesaplama. Son doğrulanmış skor `42654693840`,
5 puan, 21 değerleme engeli, 72 sektör modeli engeli ve 2 kritik
finans incelemesi içeriyor. Sequence sınırı değişmedi.
Sıradaki adım, olağan Actions koşusunun devam paketini ve yeni
paket oluşursa ADI ile CRWD kanıtlarını doğrulamak.

## 9 Kasım 2026 — CRWD bilanço hisse sınıflarını özgün belgeden denetleme

Başlangıç main `1607232406ee13234b5ce19729d3680aa699e2f0` (PR #79).
Kesin PR CI `42675256689` Python 3.11, 3.12 ve 3.13'te başarılı.
Son finansal üretim `42455760184`, kök `42223465006`, sequence 10.
100 metadata kaydı, 100 adi hisse adayı, 98 finansal şirket, 961
kabul edilmiş değer ve 704 hesaplama. Son sağlam değerleme
`42654072673` ile skor `42654693840` kesiminde 5 skor,
21 değerleme, 72 sektör modeli ve 2 kritik finans incelemesi engeli var.

Değerleme ZIP SHA-256 ve SQLite/kaynak paketi 1.107 gözlemde doğrulandı.
CRWD'nin özgün 10-Q belgesi 31 Temmuz 2026 bilançosunda, bin hisse
hassasiyetinde, Class A için 1.023.845.000 adet ve Class B için açıkça
sıfır bildiriyor. Nasdaq'ta Class A kayıtlı. 20 Ağustos tarihli
boyutsuz kapak sayımı farklı tarihlidir. Yeni çevrimdışı denetim modu
bilanço kesimini, hisse birimini, sınıf eksenini ve açık sıfır dönüşümünü
doğrular. Kaynak bağlantısı, belge özeti ve bağlam kimlikleri
`docs/evidence/crwd-balance-sheet-share-classes-2026-11-09.json` içinde.
30 hedefli test ve doğrulanmış üretim belgesiyle entegrasyon başarılı.
CRWD için üretim değerleme ve skor kapıları kapalı. ADI'nin
CompanyFacts ve fiyat denemeleri son sağlam pakette bütçe bekliyor.

Sonraki iş, yeni doğrulanmış pakette ADI girdilerini denetlemek ve
CRWD için Class B'nin statüsü, değerleme tarihindeki pay adedi ve
Temmuz bölünmesinin fiyat/geçmiş uyumunu birlikte incelemek.

## 9 Kasım 2026 — Skor engellerini üretim paketine bağlama

Başlangıç main `a4917167600ed16d04621a2b5f1484a83d788a0f` (PR #78).
Kesin PR CI `42657768372` ve main CI `42658385783` başarılı.
SEC `42671106542` toplama adımını atladı. Değerleme `42671436322`
başarısız sonuçlandı ve Actions API'de iş veya artifact görünmedi.
Skor `42671602101` atlandı. Bu koşular yeni veri sayılmadı.

Son finansal üretim `42455760184`, kök `42223465006`, sequence 10.
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilen değer ve 704 hesaplama kayıtlı. Sequence 7 koşusu `42309920856`
başarılı ve iki üretim paketi mevcut. Önceki bağımsız denetimde 39
sorgunun 13'ü denenmiş, 26'sı eksik kalmıştı.

Skor engelleri denetimi artık beklenen iki run kimliğini, skor
manifestinin özetini, sıkıştırılmış skor raporunu ve değerleme raporunun
özgün SHA-256 özetini doğrular. Yanlış run veya değiştirilmiş dosya
denetim çıktısı üretemez. 12 hedefli test geçti.
GitHub ZIP özetleri ve CRC doğrulanan `42654072673` (artifact
`13691815112`) ile `42654693840` (artifact `13691940548`) üzerinde
ağsız entegrasyon önceki engel raporunu yeniden üretti. 5 skor, 21
değerleme engeli, 72 sektör modeli engeli ve 2 kritik finans incelemesi
kayıtlı. Bir bayt eklenen değerleme raporu reddedildi.

Sıradaki iş, değerleme koşusu iş üretmediğinde GitHub başlatma
sonucunu incelemek ve yeni doğrulanmış pakette ADI fiyatı/CompanyFacts
ile CRWD sınıf kanıtını kontrol etmek. MVP kabulü açık.

## 9 Kasım 2026 — Hisse tazeliği ve sınıf modeli engellerini ayırma

Başlangıç `main` `f4512a4370d49dd5960dc0b4b254ced74fb81cb3` (PR #77).
Kesin PR CI `42650956481`, ana dal CI `42651577472` başarılı.
SEC `42653907196` yeni finansal paket üretmedi. Üretim finansal durumu
`42455760184`, kök `42223465006`, sequence 10. Kapsam 100 metadata,
100 adi hisse adayı, 98 finansal şirket, 961 kabul edilmiş değer ve
704 hesaplama. Sequence bütçesi değişmedi.

Son değerleme `42654072673` (artifact `13691815112`) 51 GET,
100 kimlik eşleşmesi, 55 tarihli hisse sınıfı, 13 fiyat ve 9 fiyat
geçmişi üretti. İmleç GS'den ANET'e ilerledi. Son skor
`42654693840` (artifact `13691940548`), 9 Kasım 16:26:53 UTC
kesiminde INTU, CRM, MRVL, NOW ve SNPS'yi puanladı.
95 puansız adayda 72 sektör modeli, 21 değerleme ve 2 kritik finans
incelemesi engeli var. Önceki 14 skor ayrı kesimde duruyor.

Hisse değerleme denetimi artık SEC CompanyFacts tazelik süresini,
bildirilen hisse adedinin yaşını ve sınıfa özgü model gereksinimini
ayrı nedenler olarak JSON, Türkçe Markdown ve HTML raporlarına taşır.
Bu nedenler önceki ret kapılarını gevşetmez ve eski fiyatı
güncellemez. ADI'nin son skor kesimindeki arşiv CompanyFacts
gözlemi 16 saatten eski. CRWD'nin fiyatı toplandı, ancak özgün
hisse sınıfı kanıtı model kapısında durdu. Dokuz tanı regresyonu
geçti. ZIP ve kaynak özetleri doğrulanan üretim arşivinden
iki şirketin özgün gözlemleriyle ret nedenleri yeniden üretildi.
SQLite ve kaynak paketi 1.107 gözlemde eşleşti, önceki 1.056
gözlemin tamamı korundu. Sıradaki iş, ADI'nin taze CompanyFacts ve fiyatını mevcut
sırada doğrulamak ve CRWD için sınıf modelinin koşullarını incelemek.
MVP kabulü açık.

## 9 Kasım 2026 — PLTR'nin üç hisse sınıfını özgün SEC kapağından denetleme

Başlangıç `main` `9c2f51d1306aae95e5ac3ef487aeec3d1cec218f` (PR #76).
PR CI `42641485814`, ana dal CI `42642016889` başarılı. Finansal
üretim `42455760184`, kök `42223465006`, sequence 10. Son kapsam
100 metadata kaydı, 100 adi hisse adayı, 98 finansal şirket,
961 kabul edilmiş değer ve 704 hesaplama. SEC `42642332638`
yeni finansal paket üretmedi.

Son değerleme `42642486729` (artifact `13685334426`) 51 GET,
100 kimlik eşleşmesi, 62 tarihli hisse sınıfı, 15 fiyat ve 10
piyasa geçmişi üretti. Öncelikli grupta 5 aday seçildi.
SQLite ve kaynak paketi 1.056 gözlemde eşleşti, önceki 1.005 gözlemin
tamamı korundu. Normal imleç BAC'tan GS'ye geçti. Son skor
`42643108173` (artifact `13685433643`), 9 Kasım 15:17:41 UTC kesiminde
5 skor üretti. Skor ve değerleme ZIP'leri ile skor dosya manifesti,
değerleme kaynak manifesti ve karşılaştırma dosyası özetleri eşleşti.
Önceki 14 skor, 250 GET'lik ayrı kesime aittir. Son 95 puansız adayda
72 sektör modeli, 21 değerleme ve 2 kritik finans incelemesi engeli var.

PLTR'nin 3 Kasım'da yayımlanan özgün 10-Q kapağı, Nasdaq'ta kayıtlı
Class A'yı ve 26 Ekim tarihli üç ayrı sayımı doğruluyor. Class A
2.306.705.341, B 101.787.133 ve F 1.005.000 hisse. SEC CompanyFacts
eksikliği bu boyutlu sayımların yerine sıfır veya şirket toplamı
yazma gerekçesi değildir. Yeni çevrimdışı komut, SHA-256, SEC CIK,
belge türü/dönemi, kayıtlı sınıf, hisse birimi ve tekil sınıf
bağlamlarını kontrol eder. Kaynak bağlantısı ve özet
`docs/evidence/pltr-dimensioned-share-cover-2026-11-09.json`
dosyasına kaydedildi. PLTR değerlemesi ve skoru kapalı kalır.
Üç regresyon testi ve özgün SEC HTML entegrasyonu başarılı.

Sonraki iş, kaynak bütçesini körlemesine büyütmeden 51 GET kesitinde
bekleyen CRWD/ADI ve diğer piyasa kanıtlarını mevcut rotasyonda
izlemek, PLTR için sınıf ekonomilerini ayrı incelemek. MVP kabulü açık.

## 9 Kasım 2026 — Aynı piyasa kesiminde 14 skor ve koşu zinciri doğrulaması

Başlangıç `main` `82cdbc3d106a829881b4939009a9238c249738bd` (PR #75).
PR CI `42637272166` ve ana dal CI `42637808220` başarılı.
Son finansal üretim `42455760184` (sequence 10, kök `42223465006`).
100 metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilmiş değer ve 704 hesaplama. Finansal kesit yeniden tarihlenmedi.

Değerleme koşusu `42637808449` (artifact `13683848263`) 250 GET,
14 öncelikli adaya 49 GET yaptı. Öncelikli 14 adayın tamamında piyasa
kanıtı hazır. 100 kimlik eşleşmesi, 57 tarihli hisse sınıfı, 58 fiyat,
50 piyasa geçmişi ve 50 tam piyasa kanıtı var. Normal sıra TJX'ten
BAC'a ilerledi. Skor `42638657110` (artifact `13683324745`),
9 Kasım 14:51:36 UTC kesiminde 100 adayın 14'ünü puanladı.
Kalan 86 adayda 72 sektör modeli, 9 tamamlanmamış finans incelemesi,
2 kritik inceleme ve 3 değerleme engeli var. PLTR'de yayımlanmış
hisse sayısı doğrulanamadı. CRWD ve ADI bu kesimde toplama bekliyor.
MVP kabulü açık.

Çevrimdışı skor denetimi artık yeni üretim paketindeki
`run-provenance.json` kaydını, dışarıdan doğrulanmış skor/değerleme
koşu kimlikleri, commit ve girdi dosyalarının SHA-256 özetleriyle
birebir yeniden kurar. Eski kayıtsız paketler eski çağrıyla
denetlenebilir, sonuçta kaynak zinciri doğrulandı diye işaretlenmez.
Yeni koşu kimliği verilmişse eksik kayıt hata üretir. Altı odaklı test
geçti. Aşağıdaki komut yalnız yerel, SHA-256 doğrulanmış paketleri okur.

```sh
PYTHONPATH=src python scripts/verify_production_score_replay.py \
  --financial /path/to/financial-state --financial-run 42455760184 \
  --financial-sources /path/to/financial-evidence/live-sources \
  --valuation /path/to/valuation-state --valuation-run 42637808449 \
  --score /path/to/score-evidence --score-run 42638657110 \
  --commit 82cdbc3d106a829881b4939009a9238c249738bd
```

Sıradaki iş, PLTR hisse sınıfı kanıtını özgün SEC belgesinden
çözümlemek ve CRWD/ADI'yi mevcut rotasyonda izlemek.

## 9 Kasım 2026 — İş akışı güncellemesinde kontrollü canlı değerleme tetikleyicisi (PR testinde)

Başlangıç main `5c4fdd40f06e67117517512bbb10debfd51025c3`,
PR #74; `42635133922` Foundation CI Python 3.11/3.12/3.13
başarılı; açık PR yok. Son güncel kaynaklı zincir
`42455760184` SEC, `42598993077` değerleme,
`42599479886` skor. Son rapor 7 puanlı, 19
değerleme kaynağı engelli, 72 model dışı ve 2
kritik finansal incelemeli şirket içeriyor.
Sonraki koşularda yeni üretim artifact'i görülmedi;
MVP kabul edilmedi.

`.github/workflows/valuation-live.yml` yalnız
**kendi dosyası main'e gönderildiğinde** bir kez
`push` üzerinden kontrollü kaynak toplaması
başlatacak biçimde değiştirildi. Normal kod,
belge veya başka workflow güncellemeleri GET
başlatmaz. Yeni `push` tetikinde finansal kaynak
run ID otomatik seçilir: önce geçmişte doğrulanmış
ve mevcut canlı artifact'i olan en yeni SEC koşusu,
o yoksa önceden denetlenmiş SEC run kimliği.
Eksik kaynak, süresi dolmuş artifact veya birden
çok eşleşme onaylanmaz. `schedule` ve `push`
250 GET sınırını; SEC `workflow_run` devri
51 GET sınırını kullanır. Hepsi mevcut 0–501
korumalı istek aralığındadır. Eski finansal
alanlar yeni tarihli sayılmaz. Mevcut 14 şirket
önceliği, adil rotasyon, orijinal hisse sınıfı,
15 dakika fiyat TTL, SHA-256 kaynak bütünü
ve yatırım/onay engelleri değişmez.

Workflow ve kaynak seçim sözleşmesi için
regresyonlar eklendi. PR CI ve main birleşim
testleri temiz olmadan canlı çalışma başarılı
sayılamaz. Yeni tetik sonrası gerçekten
`valuation-source-state` ve bağlı
`first-live-score-evidence` üretilirse,
ilk kez 14 adayın aynı piyasa kesiminde
kaç tanesinin puanlandığı ölçülecek.
Altman Z prototip sonrasına bırakıldı.


## 9 Kasım 2026 — SEC boş kanıt koşularında değerleme devrini sürdürme (PR testinde)

Başlangıç main `d16fd266c3f7c1da02c4ae35c34bf62307b287b9`,
PR #73, üç Python Foundation CI `42627209025` başarılı.
Açık PR yok. Son SEC `42627107617`, değerleme
`42627214144`, skor `42627251097` başarılı göründü
ancak **hiçbiri yeni üretim kanıtı oluşturmadı**.
Son gerçek üretim `42455760184` (100 SEC şirket),
`42598993077` (100 değerleme GET) ve `42599479886`
(7 güncel skor). Özgün raporda 19 değerleme kaynak
engeli, 72 sektör modeli dışı şirket, 2 kritik inceleme var.

`valuation-live.yml` içindeki `workflow_run` devri,
başarılı SEC çalışması yeni `live-acceptance-evidence`
paketi üretmediyse tüm değerleme toplamayı atlıyordu.
İncelenmiş SEC koşusu `42455760184` GitHub Actions
artefact olarak kayıtlı olduğu hâlde, günlük bağımsız
09:17 UTC taraması dışındaki SEC tetiklerinde
piyasa kanıtı yenilenemiyordu.

Artık yalnız **main dalında başarıyla bitmiş SEC
çalışmasından** gelen otomatik `workflow_run` devrinde
exact sıfır finansal kanıt paketi bulunursa, mevcut
`docs/evidence/first-live-score-2026-11-08.json`
içindeki bağımsız denetlenmiş finansal run ID kullanılır.
İkinci kaynak artifact araması tam **bir** geçerli,
süresi dolmamış paket bulmazsa fail-closed hata verir.
Manuel olarak seçilen eksik veya çifte kaynak paketleri
eskiye düşürülmez. Daha önceki SEC arşivi yeni
finansal veri gibi tarih damgalanmaz. Önceki
değerleme durumunun salt okunur doğrulaması,
kök/plan SHA-256, 15 dk fiyat TTL ve aynı alan
kontrolleri devam eder. Bağlı SEC otomatik
devrinde yalnız 51 yeni GET sınırı; günlük
schedule tetikinde mevcut 250 GET sınırı korunur,
manuel izinli seçimler değişmez.

Yeni workflow sözleşme regresyonları eklendi.
Üretim GET veya canlı puan bu PR testinin
sonucu olarak varsayılmaz. İlk yeni kanıtlı
değerleme ZIP'indeki gerçek HTTP GET, 14 adayın
hisse/fiyat/geçmiş bacakları ve takip eden
skor kesimi tekrar doğrulanmalıdır. Altman Z
kapsam dışındadır; MVP kabul edilmedi.


## 9 Kasım 2026 — Skordaki değerleme engelini kaynak basamağına bağlama (PR testinde)

Başlangıç ana dal `48204845030cbfc14d80ff71c283eb27b9354cc8`
(PR #72), Foundation CI `42619795772` başarılı, açık PR
yoktu. En güncel gerçek zincir SEC `42455760184`,
değerleme `42598993077`, skor `42599479886`.
Yeni 14 şirketlik bir üretim paketinin oluştuğu
henüz gözlenmedi. Son gerçek skorda 7 güncel
puanlı şirket, 19 `valuation_source_evidence_required`,
72 model dışı şirket ve 2 kritik finansal inceleme
kaydı bulunuyor. Sonraki otomatik koşuların başarılı
bitmesi yeni veri üretildiği anlamına gelmiyor.

`scripts/audit_score_valuation_gaps.py`, skor
`report.json.gz` ve aynı çalışmanın değerleme
`report.json` dosyalarını karşılaştırır. Her iki
raporun 100 şirket kimliği birebir eşleşmeli,
değerleme kesim tarihi skor kesiminden ileri
olmamalıdır. Skorda `valuation_source_evidence_required`
engeli olan her şirketin gerçek `share_check`,
`price_check`, `history_check` durumlarını
ve yapılan HTTP GET girişimlerini özgün
dosyalardan alır. Eksik finans veya yanlış
sektör bilgisi için piyasa puanı uydurmaz;
engelli şirketlere puan vermez. Çıktı
`score-valuation-gaps.json` olarak aynı
`first-live-score-evidence` paketine eklenir
ve Türkçe Actions özetinde gösterilir.

Sentetik regresyonlar 100 kimlik bütünlüğünü,
tarih sırasını, özgün eksik alanları, başarısız
ağ girişimlerini ve skor üretilmemiş bir şirketin
kabul edilmemesini denetler. Yeni raporun
üretilmesi yatırım, MVP kabulü veya 14
güncel skor anlamına gelmez. Sonraki iş:
gerçek 250 GET kaynak paketinde bu dosyanın
durumlarını ve yeni skor sayısını denetle;
finansal eksiklerin sektör bazında ayrımını
koruyarak nihai MVP testine ilerle.
Altman Z prototip sonrasına bırakıldı.


## 9 Kasım 2026 — Planlanan ve uygulanan değerleme önceliği ayrıldı

Başlangıç `main` `3414a3023133e00e3eb1292837ae9857bee26c92` (PR #71).
PR CI `42615511078` ve ana dal CI `42615993750` başarılı.
`42615437541`, `42615530804`, `42615563033` üretim paketi vermedi.
Son finansal paket `42455760184`, kök `42223465006`, sequence 10.
Kapsam 100 metadata, 100 adi hisse adayı, 98 finansal şirket,
961 kabul edilmiş değer ve 704 hesaplama. Son gerçek değerleme ve
skor `42598993077` → `42599479886`: 7 skor, 19 değerleme engeli,
72 sektör modeli engeli, 2 kritik finans incelemesi.

Denetim öncelik planındaki şirketlere normal sırada yapılan GET'leri
öncelikli sayabiliyordu. Planın 14+86 şirketlik ayrımı korunarak,
`prioritized` ve öncelikli GET sayısı çalışmanın kendi
`priority_symbols` alanına bağlandı. Kimlik uyuşmazlığı ayrı engel
olarak gösterilir. Bilinmeyen veya tekrarlı öncelik sembolleri
denetimde reddedilir. Skor ve toplama bütçesi etkilenmez.

7 denetim birim ve 10 workflow testi başarılı. SHA-256 doğrulanan
artifact `13664443650` ile çevrimdışı entegrasyon, planlanan 14
şirketten 7'sinin bu çalışmada öne alındığını ve öncelik zincirindeki
35 GET ile tam eşleşmeyi gösterdi. Bu eski kesitte planlanan grupta
7/14 ve bütün adaylarda 14/100 piyasa kanıtı hazır. Bu ölçüler
finansal kabul ya da güncel skor anlamına gelmez. Sonraki iş, yeni
14 adaylık üretim koşusunun denetim ve skor dosyalarını doğrulamak.
MVP kabulü açık.

## 9 Kasım 2026 — 14 öncelikli şirketin canlı kaynak engellerini şirket bazında raporlama (PR testinde)

Başlangıç main `60f5415ce9928564fbfddb58638157a0d928f1b6`
(PR #70), Foundation CI `42612666281` Python 3.11/3.12/3.13
başarılı; açık PR yoktu. PR #70, 14 şirketlik
öncelik planını son gerçek kaynak devamı
`42598993077` raporunun SHA-256 özetiyle
eşleştirdi; skor karşılaştırma kapasitesini 14'e
çıkardı. Son doğrulanmış güncel skor paketi
`42599479886` 7 şirketi puanladı; iki kesitte
14 farklı şirket puanlanmış olsa da bugünkü tek
raporda 14 güncel skor yok. 19 değerleme engeli,
72 sektör uygunluk engeli, iki kritik finansal
inceleme kaydı önceki üretim kesimindendir.

Yeni `scripts/audit_valuation_blockers.py`,
tamamlanmış 100 şirketlik değerleme raporundaki
her şirketin `share_check`, `price_check`,
`history_check`, `identity_status` değerlerini,
kendi `attempts[].http_requested` gerçek
kaynak isteklerini ve engel nedenlerini ayrı
satırlarda tutar. İncelenmiş 14 benzersiz
sembol/CIK çifti öncelikli gösterilir;
diğer 86 şirketin durumları kaybolmaz. Bozuk
kimlik, hatalı 100 aday sayısı veya eksik
durum kontrolü sessizce kabul edilmez.
Yeni `blocker-audit.json` değerleme
`valuation-source-state` artifact'ında
saklanır; GitHub Actions özetinde 14 şirket
için Türkçe engel açıklamaları gösterilir.
Tam piyasa kanıtı, yatırım puanı veya
finansal kabul anlamına gelmez.

Sentetik birim sınırları ve workflow sözleşme
testleri eklendi. Henüz bu kodla bir canlı
üretim artifact'ı oluşturulmadı. CI geçmeden
merge yapılmayacak. Sonraki iş: gerçek
250 GET değerleme taramasını yeni dosya
üreterek tamamlayan ilk koşuda 14 şirketin
piyasa kanıtı/engellerini ve takip eden tam
skor raporunu doğrula; ardından MVP kabul
kontrollerini çalıştır. Altman Z'ye
dokunulmadı.


## 9 Kasım 2026 — On dört adayın üretim devri ve karşılaştırma kapasitesi

Başlangıç `main` `58e76dcb4b897a4fd00365d9fd3bbf5fa028d17b` (PR #69).
PR CI `42608326853`, ana dal CI `42608733099` başarılı. PR #68
birleşmeden kapandı. Son SEC üretimi `42455760184`, sequence 10,
kök `42223465006`. 100 metadata kaydı, 100 adi hisse adayı, 98 finansal
şirket, 961 kabul edilmiş değer, 704 hesaplama. Son değerleme ve skor
`42598993077` → `42599479886`. Son güncel kesitte 7 skor ve 19 değerleme
engeli var. Sonraki atlanan koşular yeni üretim paketi oluşturmadı.

PR #69'daki 14 adaylık planın SHA-256 özeti son üretim paketinde yazılı
eski 7 adaylık plan özetinden farklıydı. Bu nedenle seçici yeni planı
uygulamıyordu. Planı son doğrulanmış `13664443650` ZIP'indeki
`42598993077` raporunun SHA-256 özetine bağladık. Önceki engel
gözlemleri özgün `42536567400` kimliğiyle saklandı. Salt okunur
entegrasyon, eski seçimin boş döndüğünü ve yeni seçimin aynı üretim
raporunda 14 adaylık planı etkinleştirdiğini doğruladı.

Skor karşılaştırma sınırı 10'dan 14'e alındı. Değerleme raporundaki
öncelikli adaylar, diğer adayların kendi sırası korunarak önce
değerlendirilir. Kimlik, hisse sınıfı, fiyat, geçmiş, finans ve dönem
kontrolleri aynı şekilde uygulanır. Sentetik regresyon 14 uygun adayın
sığdığını, eksik piyasa kanıtı olan öncelikli adayın dışarıda kaldığını
doğruladı. SHA-256 özeti eşleşen SEC ve değerleme ZIP'leriyle yerel
planlama mevcut yedi adayı yeniden üretti.

Yeni canlı sonuç yok. Sonraki adım ilk yeni 14 adaylık değerleme
paketini ve ona bağlı skor paketini aynı kesimde denetlemek.
MVP kabulü açık.

## 9 Kasım 2026 — On dört geçmişte puanlanmış şirket için tek kesimli piyasa yenileme planı (PR testinde)

Başlangıç main `93969549ed7c3691e1ff37f0152c75f6a16ee32f`
(PR #66); tarihli skorlar güvenli biçimde ayrı tutuldu.
Tam Python 3.11/3.12/3.13 PR CI `42606727196` başarılı,
birleşim sonrası testleri ayrıca kontrol edilecek.
İlk gerçek 7 şirket `42536926634`, sonraki farklı 7 şirket
`42599479886` tarafından bağımsız kanıtla puanlandı;
son tarihli raporda hâlâ 7 güncel skor var.
Eski puanların ikincisine kopyalanması kabul edilmedi.

Her iki skorun gerçek SEC kimlikleri doğrulanmış
14 aday (INTU, NOW, SNPS, MPWR, ON, SWKS, TYL,
MU, AAPL, MSFT, CRM, MRVL, TXN, AMAT) incelenmiş
öncelik planına alındı. Günlük değerleme GET sınırı
100'den 250'ye çıkarıldı; bu proje içindeki mevcut,
izin verilen 0–501 sınırının içindedir.
Her aday azami 5 GET için ayrılan 14×5=70 istek,
en az yarım bütçe olan 125 GET öncelik tavanını
aşmaz; normal sıraya kapasite korunur.
Bu, 14 şirketin aynı gün puanlanma garantisi değildir:
SEC özgün hisse sınıfı, fiyat, piyasa geçmişi ve
finansal dönem kaynakları güncel kesimde doğrulanır.
Skor formülü değişmedi. İlk geçerli kaynak sırası,
şirket kimliği, maliyet ve kabul kuralları korunur.

`tests/test_valuation_live_workflow.py` 14 benzersiz
sembol/CIK çiftini, korunmuş kök kaynak run kimliklerini
ve 250 GET/yarım bütçe koşulunu denetler.
Tam CI ve ilk gerçek günlük artifact sonucu olmadan
14 güncel skorlu MVP veya değerleme kabulü iddia edilmez.
Sonraki iş: yeni artifact'te 14 sembolün
`share_check`, `price_check`, `history_check`
durumlarını ve resmî skor raporunu aynı `as_of`
kesiminde doğrula. Altman Z prototip sonrasına bırakıldı.




## 9 Kasım 2026 — Üretim değerleme devamı ve skor kaynak zinciri

Başlangıç `main` `93969549ed7c3691e1ff37f0152c75f6a16ee32f` (PR #66),
kesin PR CI `42606727196` başarılı. SEC üretim koşusu `42455760184`
sequence 10 ve kök `42223465006`. Kapsam 100 metadata, 100 adi hisse
adayı, 98 finansal şirket, 961 kabul edilmiş değer ve 704 hesaplama.
SEC `42599393338` yeni paket üretmedi.

Değerleme `42598993077` (artifact `13664443650`) 100 GET yaptı,
35'i INTU, NOW, SNPS, MPWR, ON, SWKS ve TYL için. Yedisinde tarihli
hisse sınıfı, fiyat ve geçmiş kanıtı ham SQLite kaydına kadar eşleşti.
ZIP ve kaynak paketinin SHA-256 kontrolleri geçti. Önceki 655 gözlem
korundu, toplam 755. Normal sıra BLK'dan başladı ve SQLite imleci
TJX'e (indeks 72) geçti. Skor `42599479886` 100 adayın yedisini
puanladı. Kalan 19 değerleme engeli, 72 sektör modeli engeli ve
2 kritik finans incelemesi var. Tarihli skor kıyası PR #66'da,
ham kaynak referansları `docs/evidence/priority-production-42598993077.json`
dosyasında. MVP kabulü açık.

Başarılı skor işine koşu kimliklerini, kod commit'ini ve tam dosya
SHA-256 özetlerini içeren `run-provenance.json` eklendi. Kaynak
manifestleri veya finansal run kimliği eşleşmezse skor işi hata verir.
Kod birleşiminde ek skor işi başlamaması için eski push tetikleyicisi
kaldırıldı. Değerleme sonrası ve manuel tetikleme korundu.
Yeni kayıt doğrulanmış üretim ZIP'lerinden alınan girdilerle üretildi.
Sıradaki iş 19 değerleme engelini şirket ve kaynak bazında ayırmak
ve kalan kanıtı normal sıra ile mevcut bütçede toplamak.

## 9 Kasım 2026 — İki tarihte 14 farklı şirketin gerçek skor kanıtı (PR değerlendirmesinde)

Başlangıç ana dal `08d2a4d9e068a4b1f12fb9154d7a5674ac91dffe`
(PR #65), son Foundation CI `42598593798` başarılı,
açık PR yok. Yeni değerleme `42598993077` 100 yeni GET
(21 www.sec.gov, 43 data.sec.gov, 36 Yahoo) üretti:
15 tarihlenmiş hisse sınıfı, 22 geçerli fiyat ve 14 piyasa
geçmişi görüldü. Bu sayılar **bu run kesitinin** kapsamıdır,
önceki koşunun toplam doğrulamalarını silmez veya
bugüne taşımaz.

İlk gerçek skor artifact'i `42536926634` (7 puan:
MU, AAPL, MSFT, CRM, MRVL, TXN, AMAT) ile yeni
`42599479886` artifact'i (7 puan: INTU 78, MPWR 78,
SWKS 68, NOW 62, TYL 55.5, SNPS 53, ON 51.5)
ZIP CRC ve üç rapor dosyasının SHA-256 manifest
özetleriyle doğrulandı. Kesimler sırasıyla
`2026-11-08T23:48:52Z` ve `2026-11-09T10:17:39Z`.
Sıralamalar kesişmiyor: **iki tarihte farklı 14 şirket
skorlandı; tek güncel raporda 7 skor var**.
Önceki 7 şirket yeni kesitte `valuation_source_evidence_required`
nedeniyle skorsuz; eski puanlar güncel değer
gibi birleştirilemez. Yeni kesitte 72 model dışı sektör,
19 değerleme engeli, iki kritik finansal inceleme var.
Kanıt: `docs/evidence/double-snapshot-score-coverage-2026-11-09.json`.

Bu ayrımı makinece denetlemek için
`scripts/audit_dated_score_coverage.py` eklendi:
iki GitHub Actions ZIP artifact'ını, SHA-256 rapor
manifestlerini, tarihleri, model sürümünü,
rank/puan/kimlik uyumunu ve dokuz finansal teyidi
kontrol eder. Çıktı ayrı tarih kesimli kaynakları,
yalnız önceki/yeni/iki kesitte görülen şirketleri
gösterir; birleşik güncel portföy veya sahte
14 puanlı sıralama üretmez. Sentetik testler
kesim çakışması, eski skor, bozulmuş dosya özeti,
sahte kabul ve model değişimi sınırlarını kapsar.

Henüz MVP kabul edilmedi; doğrulanmamış fiyat
güncellenmiş sayılmaz. Sonraki iş: iki kesimde
skor alan şirketlerin fiyat ve hisse kanıtını
**aynı yeni kesitte** toplayacak makul GET planını
test etmek; 100 aday/kaynak koruma kurallarını
ve mevcut tekil veri doğrulamalarını korumak.
Altman Z prototip sonrasına ertelidir.


## 9 Kasım 2026 — Değerleme devamı için eskiye dönüş engeli

Başlangıç `main` commit'i `afb946a4c3af9bcb111047ae5257e4de786762f7`
(PR #64), birleşim sonrası Foundation CI `42589979086` başarılı.
Son doğrulanan üretim zinciri `42455760184` (SEC sequence 10)
→ `42536567400` → `42536926634`. Kapsam 100 metadata kaydı, 100
adi hisse adayı, 98 finansal şirket, 961 kabul edilmiş değer, 704 hesaplama
ve 7 araştırma skoru. Çevrimdışı tekrarda 13 değerleme engeli kaldı.
SEC devam bütçesi incelenmiş sequence 10 sınırında.

Değerleme devam araması artık yalnız ilk 30 başarılı koşuya bağlı değil.
Daha yeni koşu ancak bütün denemelerde toplama adımının atlandığı
doğrulanırsa geçilir. Çalışan toplayıcı, kayıp veya süresi dolmuş paket,
başarısız koşunun paketi ve birden çok eşleşme açık hata üretir.
İlk denetlenmiş taban `42536567400` bulunamazsa boş durum açılmaz.
Elle girilen run ID yalnız en yeni güvenli seçimi doğrular.
Aynı run ID ile Re-run işlemi veri yazan yol için reddedilir.
Seçilen paket mevcut salt okunur bütünlük kontrolünden geçer.

Yedi yeni seçim testi ve sekiz workflow sözleşme testi geçti.
GitHub Actions API ile salt okunur entegrasyonda altı atlanmış koşunun
toplama adımları ayrı ayrı kontrol edildi. Seçim `42536567400` ve
artifact `13640160185` üzerinde kaldı. Yeni canlı veri gözlenmedi.
Sonraki iş, gerçek yeni değerleme paketinde öncelikli şirketlerin kaynak
isteklerini, fiyat, hisse sınıfı, geçmiş ve imleç kanıtını denetlemek.
Eksik veya kurtarma gerektiren paket varsa durup o run ID üzerinden
kanıtları incele. MVP kabulü bekliyor.

## 9 Kasım 2026 — Değerleme devam paketinin salt okunur bütünlük kontrolü

Başlangıç `main` commit'i `d8a218ea338af14c6b014e6d4a8e9d3793821db3`
(PR #63), birleşim sonrası Foundation CI `42580356333` başarılı.
SEC `42587467926`, değerleme `42587539552` ve skor `42587569361`
koşuları artifact üretmedi. SEC sequence 10 incelenmiş sınırında.
Son üretim zinciri `42455760184` → `42536567400` → `42536926634`.
Son kapsam 100 metadata kaydı, 100 adi hisse adayı, 98 finansal şirket,
961 kabul edilmiş değer, 704 hesaplama ve 7 araştırma skoru.
Üretim arşivinin çevrimdışı tekrarında 13 değerleme engeli kaldı.

Değerleme işinde indirilen devam paketi artık kaynak run işareti
yazılmadan ve toplayıcı açılmadan doğrulanır. Gerekli SQLite dosyaları,
tablo şemaları, etkin kira, SQLite bütünlüğü, kayıt ve ham kaynak
SHA-256 özetleri ile rapor ve paket manifestinin eşliği kontrol edilir.
Kaynak paketindeki gözlemler SQLite ile URL, SHA-256 ve zaman bazında
birebir eşleşmelidir. Başarısız doğrulama yeni toplama ve bozuk devam
paketinin tekrar yayımlanmasını engeller.

ZIP SHA-256 değeri doğrulanan üretim artifact'i `13640160185` üzerinde
salt okunur entegrasyon kontrolü 527 gövde, 655 eşleşen gözlem ve bir
imleç kaydı doğruladı. Tüm dosya SHA-256 özetleri korundu. Tam yerel
regresyon 779/779 geçti. İlk PR CI `42588830439` Python 3.11 ve 3.13'te
geçti, Python 3.12 mevcut beş dakikalık sınırda testler bitmeden iptal
edildi. Foundation test işi için sınır 10 dakikaya çıkarıldı. Bu süre
değişikliği canlı veri işlerini etkilemez. Sonraki iş, veri üreten ilk yeni değerleme
artifact'ında öncelikli şirketlerin GET, fiyat, sınıf, geçmiş ve imleç
kanıtını incelemek. MVP kabulü bekliyor.

## 9 Kasım 2026 — Öncelikli GET kanıtı olmadan devam kaydı oluşturma hatası (PR testinde)

Başlangıç ana dal `13b50f0d4d44cf4d130670a168f3de7e4899f372` (PR #62),
Python 3.11/3.12/3.13 birleşim sonrası Foundation CI `42576692100` başarılı,
açık PR yok. Son saatlik SEC/değerleme/skor koşusu `42572730219`,
`42572787846`, `42572812354` yeni artifact üretmedi.
Son kanıtlı üretim zinciri `42455760184` →
`42536567400` → `42536926634`, yedi skor.
Yedi incelenmiş öncelik şirketi INTU, NOW, SNPS,
MPWR, ON, SWKS, TYL; bu oturumda henüz yeni piyasa
kanıtı veya toplam skor yok.

PR #62, bir kaynak toplama komutu başarılı olduğunda
öncelik planı seçiliyse yeni `priority-lineage.json`
oluşturabiliyordu. Ancak komut yalnız kaynak önbelleğine
bakmış veya tüm GET bütçesi normal rotasyona gitmiş
olabilir; seçili öncelik tek başına gerçek yeni kaynak
isteği kanıtı değildir. Yeni kayıt, öncelikli sembollerden
en az birinin `attempts[].http_requested=true`
olması halinde yapılır. Değerleme raporu değişmiş,
öncelik adına yeni GET yapılmamışsa eski zincir
silinir; gelecek run eski SHA ile bozuk eşleşmeye
zorlanmaz. Bir GET yalnız normal taramaya aitse
öncelik ilerlemesi sayılmaz. Kayıt şemasında
`priority_http_gets` gerçek sayısı taşınır.

İki ek test (sıfır öncelikli GET ve yalnız normal
rotasyon GET) eklendi; tam regresyon ve PR CI
sonucu doğrulanmadan ana dala alınmayacak.
Bu değişiklik score, sektör modeli, SEC kaynak
tazeliği veya GET üst sınırını değiştirmez.
MVP henüz kabul edilmedi. Sonraki iş: ilk gerçek
zamanlanmış öncelikli değerleme artifact'ında
kaynak isteklerini, hisse sınıfı, fiyat ve piyasa
geçmişini sembol bazında doğrula. Altman Z
geliştirmesi prototip sonrasına ertelendi.


## 9 Kasım 2026 — Yedi öncelikli şirketin SHA-256 zinciriyle devamı (PR testinde)

Başlangıç main `eaf140dc501f249b7f66ea124b818ff868c03386`
(PR #61), Foundation CI `42574770141` başarılı, açık PR
yoktu. Son üç saatlik finansal/değerleme/skor işi yeni artifact
üretmedi. Son gerçek skor `42536926634`: yedi şirket; MVP
kabul edilmedi. PR #61, önceliği yalnız incelenmiş finansal
`42455760184` ve değerleme `42536567400` koşularının
rapor özeti eşleşince devreye sokuyordu. Bu tek seferlik
koruma yeni değerleme run ID'sinde önceliğin kaybolmasına
neden olacaktı.

`scripts/select_reviewed_valuation_priority.py` artık doğrulanmış
**ilk** raporun SHA-256 değerini sabit kök kabul eder. İlk
öncelikli kaynak toplaması başarılıysa yeni
`priority-lineage.json`, mevcut rapor SHA-256, çalışan
run ID, finansal run ID, kök run ID ve özgün aday planı
özetiyle oluşturulur. Sonraki bir workflow yalnız
indirilen **o çalışma** artifact'ındaki devam kimliği,
plan ve rapor özetleri birebir uyuşursa aynı yedi
adayı tekrar öne alır. Eşleşmeyen veya eksik zincir
normal rotasyona döner. Müdahale edilmiş rapor özeti
hata üretir. Kayıt yalnız başarılı collector çağrısının
ardından, öncelik gerçekten seçilmişse yazılır.

Normal dönen şirket imleci, bütçe sınırı, ilk geçerli
kaynak seçimi, 15 dakikalık fiyat TTL, özgün SEC belge
ve hisse sınıfı şartları korunur. 5 özel lineage
testi ve bir workflow sözleşme testi eklendi.
CI ve gerçek yeni artifact doğrulanmadan yeni canlı
skor iddia edilmez. Sıradaki iş: tam regresyon,
güvenli merge, ilk günlük kanıtlı değerleme
çalışmasında yedi öncelikli adayı ve devam zincirini
incelemek. Altman Z entegrasyonu MVP sonrası
listeye bırakıldı; şimdilik yapılmayacak.


## 9 Kasım 2026 — Değerleme önceliği doğrulanmış devam paketine bağlandı

Başlangıç main `349ef9eea5c8e535da6a3270a8a3f8835f90e421` (PR #60),
Foundation CI `42572485963` başarılı, açık PR yoktu.
`42572730219`, `42572787846` ve `42572812354` artifact üretmedi.
Son üretim zinciri `42455760184` → `42536567400` → `42536926634`.

Mevcut değerleme işi, yedi öncelikli adayı ancak finansal koşu
`42455760184`, devam koşusu `42536567400` ve önceki
`report.json` SHA-256 değeri birlikte eşleşirse kullanır.
ZIP özeti doğrulanan üretim arşivindeki rapor özeti kanıt
dosyasına eklendi. Farklı veya daha yeni koşuda normal sıra
kullanılır. Beklenen çiftte rapor eksik veya bozuksa toplama
başlamadan hata verir. Öncelik GET sınırı ve normal imleç
korundu. Birleşimin yeni toplama başlatmaması için ilk yayına
ait push tetikleyicisi kaldırıldı. Mevcut zamanlama, SEC
devri, manuel giriş, concurrency ve 100 GET varsayılanı korundu.

Altı odaklı test, shell sözdizimi ve 100 gerçek adayla sıfır
GET CLI entegrasyonu geçti. Üretim arşiviyle doğru çift
planı seçti, farklı devam koşusu seçmedi. Tam regresyon ve
kesin PR head CI birleşim öncesi denetlenir.
Son canlı kapsam 100 metadata, 100 adi hisse adayı, 98
finansal şirket, 961 kabul edilmiş değer, 704 hesaplama,
yedi skor. Son arşiv tekrarında 13 değerleme engeli var.
Sequence 10 korundu. Yeni canlı sonuç veya MVP kabulü yok.
Sonraki iş: mevcut toplayıcının yeni artifact'inde yedi
aday için seçilen önceliği, fiyat/sınıf/geçmiş kanıtını
ve normal devam imlecini denetle.

## 9 Kasım 2026 — Yedi aday için sınırlı değerleme önceliği

Başlangıç main `da03a564b34547e2d6e9f2a63a2871cd9c8f013d` (PR #59),
Foundation CI `42571557031` başarılı, açık PR yoktu.
Son üretim zinciri `42455760184` → `42536567400` → `42536926634`.
Son saatlik koşular yeni artifact üretmedi.

Değerleme ve skor ZIP SHA-256 değerleri ve skorun değerleme kaynak
manifestine bağlantısı doğrulandı. 13 adaydan 11'inde hisse ve fiyat
sorgusu bütçe bekliyor. PLTR'de açıklanan adet yok, CRWD'de
hisse sınıfı kanıtı geçersiz. Hiçbirinin piyasa geçmişi başlamamış.
INTU, NOW, SNPS, MPWR, ON, SWKS ve TYL, dokuz arşiv SEC alanı
ve yıllık gelir çifti kanıtlı bütçe adayları olarak CIK ile eşlendi.
Kanıt ve isteğe bağlı aday listesi:
`docs/evidence/valuation-priority-candidates-2026-11-09.json`.

`collect-valuation-sources --priority-candidates <plan.json>`
aynı ana aday planındaki sembol/CIK çiftlerine öncelik verebilir.
Öncelikli şirketlerin azami GET sayısı toplam bütçenin yarısını
aşmaz. Ortak kimlik GET'i toplam limite dahildir. Normal sıra
ve rapor sırası korunur. Öncelikli sorgular normal devam
imlecini ilerletmez. İsteğe bağlı giriş kullanılmadığında
mevcut sıra devam eder. GitHub Actions akışı değiştirilmedi.

Altı odaklı test, üretim adaylarıyla sıfır GET CLI entegrasyonu
ve kaynak bağlantısı denetimi başarılı. Tam regresyon ve kesin
PR head CI birleşim öncesi denetlenir. Son canlı kapsam 100
metadata, 100 adi hisse adayı, 98 finansal şirket, 961 kabul
edilmiş değer, 704 hesaplama ve yedi skor. Sequence 10 korundu.
MVP kabul edilmedi. Sonraki iş: yeni üretim paketi geldiğinde
13 adayın durumunu yeniden karşılaştır, gerekiyorsa öncelik
girişini o pakete bağlayarak mevcut tek toplayıcıda etkinleştir.

## 9 Kasım 2026 — Üretim skoru tekrarında 13 değerleme engeli kaldı

Başlangıç main `f5b0f766d89555a50e5c81a58eb550deb3876693` (PR #58).
Foundation CI `42570048641` başarılı, açık PR yoktu. En yeni
saatlik finansal/değerleme/skor işleri yeni artifact üretmedi.
Üretim zinciri `42455760184` → `42536567400` → `42536926634`.

`scripts/verify_production_score_replay.py`, arşivlenmiş
finansal state'i ve değerleme koşusuyla bağlantısını, skor
raporu dosya özetlerini, ham kaynak paketlerini ve finansal
girdi özetlerini doğrular. Özgün kesim tarihinde ağı kullanmadan
skoru tekrar hesaplar. Kimlik, sıralama veya puanlı şirketin
kanıtı değişirse denetim hata verir.

Dört üretim ZIP SHA-256 değeri Actions özetleriyle eşleşti.
Sequence 10 state, manifest ve SQLite bütünlük denetimi geçti.
Özgün skor kesiminde yedi puanlı şirketin tüm kayıtları ve
sıralaması birebir korundu. 48 şirket değerleme engelinden
model dışı sektöre ayrıldı. Aynı kesimde 13 değerleme engeli,
72 model dışı, altı finansal inceleme ve iki kritik inceleme
kaldı. Bu ayrım, yeni fiyat veya yeni skor değildir.
Kanıt: `docs/evidence/production-score-replay-2026-11-09.json`.

19 odaklı skor testi ve üretim entegrasyon tekrarı başarılı.
Tam regresyon ve kesin PR head CI birleşimden önce denetlenir.
Son canlı kapsam 100 metadata, 100 adi hisse adayı, 98 finansal
şirket, 961 kabul edilmiş değer, 704 hesaplama ve yedi skor.
100 aktif adi hisse MVP kabulü tamamlanmadı. Sequence 10 korundu.

Sıradaki iş: yeni değerleme artifact'inde PLTR, CRWD, ADBE,
INTU, NOW, SNPS, CDNS, ADSK, MCHP, MPWR, ON, SWKS ve TYL
için hisse/fiyat/geçmiş kapılarını denetle. Eksik alan veya
model dışı durum varsa skora geçmeden ayrı kaydet.

## 9 Kasım 2026 — Sektör modelini değerleme engelinden önce ayırma (PR testinde)

Başlangıç main `5dd81a24f3d8a25da22d90a930b9f66a51042a9e`,
PR #57 sonrası Python 3.11/3.12/3.13 Foundation CI
`42564462782` başarılı; açık PR yok. Son üç saatlik
SEC/değerleme/skor koşusu yeni artifact üretmedi.
Son kanıtlı skor `42536926634`: 100 aday, 7 puanlı,
93 puansız; 61 değerleme kaynak engeli son puanlama
raporundaki sayıdır, bütününün teknoloji modeliyle
puanlanabilir olduğu anlamına gelmez.

Skor motoru önce piyasa değerleme kanıtına bakıp,
sektör SIC kapsamına ancak sonrasında geçiyordu.
Bu, modelin desteklemediği bankacılık, GYO ve diğer
sektörlerin de `valuation_source_evidence_required`
engeli altında görünmesine yol açabiliyordu. Artık
orijinal SEC submissions gözlemi mevcut ve ayrıştırılabilir
ise, `operating` ve desteklenen `3571/3674/7372`
kapsamına girmeyen şirketler değerleme kuyruğundan
önce `specialized_or_unmodeled_sector` olarak raporlanır.
Metadata yok veya bozuksa sektör tahmin edilmez;
önceki kanıt kontrolü devam eder. Puan, model kapsamı,
sermaye işlemleri ve yatırım kabulü gevşetilmedi.

Üç ek sentetik regresyon sınaması; eksik piyasa verisi
olan desteklenen sektör, doğrulanmış model dışı SIC,
metadata yokluğu ayrımını korur. Tam CI ve gerçek
üretim arşivinde yeniden skor hesaplaması yapılmadan
yeni engel toplamı veya yeni puan duyurulmaz.
Sonraki iş: Python CI doğrula ve güvenli merge;
sonraki tam skor artifact dosyasındaki sektör ve
gerçek değerleme engellerinin dağılımını yeniden say.
MVP henüz kabul edilmedi.


## 9 Kasım 2026 — Bekleyen adayların dokuz SEC finansal alanı teyit edildi

Başlangıç main `8c8c01ecfc3a59816f01e1aa7994a66923a57650` (PR #56),
Foundation CI `42558331181` başarılı, açık PR yoktu.
Son finansal, değerleme ve skor işleri `42560951048`, `42561017926`
ve `42561048845` yeni artifact üretmedi. Üretim zinciri
`42455760184` → `42536567400` → `42536926634` olarak kaldı.

Skor motorunun SEC alan teyidi ayrı bir işlevde birleştirildi.
`scripts/verify_pending_score_inputs.py` aynı teyidi piyasa
kapılarına girmeden, salt okunur ve ağsız çalıştırır.
Üretim state ZIP SHA-256, manifest dosya özetleri, SQLite
bütünlüğü ve ham kaynak özetleri doğrulandı. Denetim arşivin
özgün kesim tarihini kullanır. Değerler, dönem, USD ve muhasebe
tanımı üzerinden eşleştirildi. Teyit, sıralama veya skor üretmez.

INTU, NOW, SNPS, MPWR, ON, SWKS, TYL ve PLTR'de dokuzar
alan eşleşti. ADBE'de sekiz alan eşleşti, sözleşme geliri eksik.
ADBE SEC Company Facts arşivinde aynı döneme ait genel
`us-gaap:Revenues` var, modelin sözleşme geliri tanımının
yerine kullanılmadı. Kanıt:
`docs/evidence/pending-score-sec-confirmations-2026-11-09.json`.
İlk geçici denetim betiği ham JSON sayı türü nedeniyle durdu.
Kaydedilmiş batch, üretimdeki `build_report` ile ayrıştırıldı.
Kalıcı komut ile aynı 80/81 sonuç tekrarlandı:

```sh
PYTHONPATH=src python scripts/verify_pending_score_inputs.py --state-dir /path/to/verified-state --run-id 42455760184 INTU NOW SNPS MPWR ON SWKS TYL PLTR ADBE
```

16 odaklı skor testi başarılı. Tam regresyon ve kesin head CI
birleşim öncesi denetlenir. Son canlı kapsam 100 metadata,
100 adi hisse adayı, 98 finansal şirket, 961 kabul edilmiş değer,
704 hesaplama ve yedi araştırma skoru. Piyasa ve hisse kanıtı
bekleyen adaylar puanlanmadı. Sequence 10 sınırı korundu.
Sonraki iş: en yeni üretim değerleme paketinde yedi adayın
piyasa kapılarını ve SEC teyitlerini özgün zamanlarıyla yeniden
denetle. MVP kabul edilmedi.

## 9 Kasım 2026 — Piyasa kanıtı bekleyen adaylarda SEC gelir dönemleri

Başlangıç main `33e73bc7110b08ddf642c528020b8835517a822e` (PR #55),
Foundation CI `42555851658` başarılı, açık PR yoktu.
Son üretim finansal paketi `42455760184` (sequence 10),
değerleme paketi `42536567400` ve skor paketi `42536926634`.
Son saatlik işler yeni artifact üretmedi.

Karşılaştırma planlayıcısı dokuz alanın varlığını ve aynı SEC
bildirimindeki ardışık yıllık gelir dönemlerini piyasa kontrollerinden
önce inceliyor. URL, kaynak SHA-256, CIK, bildirim kimliği, USD ve
seçili gelir değeri eşleşiyor. Belirsiz, geçersiz veya sayısal
olmayan gelir kanıtı plan oluşturmaz. Piyasa kanıtı eksikse iki
dönem, accession ve kaynak SHA ayrı olarak raporlanır. Piyasa ve
hisse kapıları tamamlanana kadar karşılaştırma planına girmez.

Üretim arşivlerinin ZIP SHA-256 değerleri ve kullanılan finansal
dosyaların manifest SHA-256 değerleri doğrulandı. Ağsız tekrar
yedi önceki plan adayını korudu. BLK sonrası bekleyen sekiz
adaydan INTU, NOW, SNPS, MPWR, ON, SWKS ve TYL'de arşivdeki
yıllık gelir çifti doğrulandı. ADBE'de gelir alanı eksik.
Ayrıca PLTR'nin gelir dönemleri doğrulandı, hisse kanıtı bekleniyor.
Dokuz alanın varlığı bağımsız dokuz SEC değer teyidi değildir.
Kanıt: `docs/evidence/comparison-readiness-2026-11-09.json`.

Altı odaklı test ve üretim arşivi entegrasyon tekrarı başarılı.
Tam regresyon ve PR'ın son commit CI sonucu birleşim öncesi
denetlenir. Son canlı kapsam 100 metadata, 100 adi hisse
adayı, 98 finansal şirket, 961 kabul edilmiş değer, 704
hesaplama ve yedi araştırma skoru. 61 değerleme engeli son
canlı skor raporuna ait. Yeni canlı skor ve MVP kabulü yok.
Sequence 10 ve mevcut kaynak sırası korundu. Sıradaki iş,
yeni üretim değerleme paketinde yedi bütçe adayının piyasa
kapılarını ve puana girecek dokuz bağımsız SEC teyidini denetlemek.

## 9 Kasım 2026 — İstek bütçesi yarıda kesilen şirket bir kez yeniden öne alınıyor

Başlangıç main `cf279e963817fd53ac3aeeafc8ea4b1e5a84b0ee` (PR #54),
Foundation CI `42547792295` başarılı, açık PR yoktu.
Son saatlik finansal, değerleme ve skor koşuları `42554343471`,
`42554407399`, `42554433007` yeni artifact üretmedi.

Finansal state `42455760184` ve değerleme state `42536567400`
ZIP SHA-256 ve CRC denetlendi. Finansal manifestte kök
`42223465006`, üst koşu `42453626663`, sequence 10 doğrulandı.
`live_checkpoint.verify` 110 dosya, beş SQLite veritabanı,
1191 kaynak gözlemi, 1400 finansal sorgu kaydı ve 100 yıllık
belgeyi doğruladı. Değerleme imleci SQLite checksum ve aday
sırası parmak iziyle eşleşti. 57 şirkette GET görülmüş,
sonu PEP ve kayıtlı devamı BLK. Bekleyen sekiz aday,
BLK'dan 26–42 konum sonra. ADBE'de gelir kaydı eksik,
diğer yedisinde dokuz girdi var. Dönem ve bağımsız SEC
değer teyidi ayrıca yapılacak.
Kanıt: `docs/evidence/valuation-cursor-continuation-2026-11-09.json`.

Bütçe bir şirketin sorgularını yarıda keserse o şirket,
bir sonraki koşuda bir kez yeniden ilk sıraya alınır.
Sonraki koşu da aynı şirkette kesilirse sıra ilerler.
Önceki imleç biçimi okunabilir. Sıfır GET tekrarında
imleç yazılmaz ve raporun aday sırası korunur.
Rapor başlangıç ve kaydedilen devam sembolünü gösterir.
Bu davranış dört odaklı testle doğrulandı. Tam regresyon
ve PR'ın son commit CI sonucu birleşimden önce denetlenir.

Son canlı kapsam 100 metadata, 100 kayıtlı adi hisse adayı,
98 finansal şirket, 961 kabul edilmiş değer ve 704 hesaplama.
`42536926634` yedi araştırma skoru ve 61 değerleme engeli
gösteriyor. 100 aktif adi hisse MVP kabulü tamamlanmadı.
Sequence 10 ve mevcut istek üst sınırı korundu.
Sonraki iş: yeni üretim raporunda BLK sonrası sekiz
adayın hangi aşamaya ulaştığını gözle ve finansal dönemi
yeterli olanlarda karşılaştırma kanıtını doğrula.

## 9 Kasım 2026 — Değerleme engelleri ve özgün SEC borç başlıkları

Başlangıç main `8d47797252af357e046eade6b65367d18990988c` (PR #53),
Foundation CI `42537481638` başarılı, açık PR yok. Son saatlik
finansal, değerleme ve skor işleri `42545785776`, `42545841489`,
`42545859200` yeni artifact üretmedi. Son üretim zinciri
`42455760184` (sequence 10) → `42536567400` → `42536926634`.
Değerleme ve skor ZIP SHA-256/CRC, rapor dosyaları SHA-256 ve
değerleme SQLite bütünlüğü denetlendi. Skor manifestindeki
kaynak özeti üretim değerleme manifestiyle eşleşti.

Skor raporundaki 61 değerleme engeli CIK ve sembolle eşlendi.
43 adayda hisse kaynağı ve fiyat istek bütçesini bekliyordu.
Diğer 18 adayın fiyatı geçerliydi, 14 hisse kaydı geçersizdi,
dördünde açıklanan hisse adedi eksikti. 61 adayın geçmişi
başlamamıştı. Aynı kesimde skor planlayıcısı 32 adayı finansal
inceleme, 19 adayı sektör veya şirket tipi nedeniyle ayırdı.
Piyasa/hisse kanıtı aşamasına gelen 10 adayın sekizinde bütçe
bekleniyor. PLTR'de açıklanan adet eksik, CRWD'de sınıf
incelemesi gerekli. Bu 10 adayın tam finansal veya skor
uygunluğu henüz doğrulanmadı.

Özgün SEC bildirim kapağındaki üç açık borç başlığı biçimi
desteklendi: kesirli kuponlu garantili tahvil, değişken faizli
tahvil ve tarihlenmiş sabitten değişkene faizli tahvil. Tam
başlık eşleşmesi gerekir. Belirsiz veya dönüştürülebilir başlık,
adi hisse sınıfı ve eşleşmeyen metadata sembolü için eski
inceleme koşulları korunur. Özgün tahvil sembolü ve borsa
bilgisi saklanır, hisse adedinde kullanılmaz.

Özgün kesim tarihinde sıfır GET arşiv tekrarında 38 mevcut
tarihli hisse kanıtı birebir korundu. AXP, GE, PEP ve TMO
için sayı SEC özgün kapakla eşleşti. Toplam 42 tarihli hisse
kanıtı ve 57 geçerli fiyat görüldü. Dört yeni kanıtta piyasa
geçmişi beklemede, mevcut 38 geçerli geçmiş sayısı korundu.
Kanıt: `docs/evidence/valuation-debt-cover-replay-2026-11-09.json`.

26 odaklı test başarılı. Tam regresyon ve kesin PR head CI
birleşim öncesinde denetlenir. Son canlı finansal kapsam 100
metadata ve 100 kayıtlı adi hisse adayı, 98 şirkette 961
kabul edilmiş değer ve 704 hesaplama. Son canlı skor yedi
şirkette. Sequence 10 ve üretim state korundu, yeni toplayıcı
başlatılmadı. Sıradaki iş: devam imlecinin sekiz bütçe bekleyen
adaya erişimini yeni üretim artifact'iyle denetle ve dokuz
finansal girdi ile kıyas dönemini ayrı ayrı doğrula.

## 9 Kasım 2026 — Yedi gerçek 100 puanlık skor ve 61 değerleme engeli

PR #50 eski SEC DEI tarih sırası anomalilerini güvenli karantinaya
aldı (`c8807e1`). PR #51 sınırlı GET bütçesini şirket imlecinden
devam ettirdi (`35b5819`). PR #52 yeni SEC artifact gelmese
de günlük değerleme taraması ve ilk yayın otomasyonunu devreye aldı
(`217dd6d`). Son üç PR CI'ı ve ana dal Python 3.11/3.12/3.13
Foundation testleri başarılı; gerçek kaynak sınırları gevşetilmedi.

İlk 250-GET gerçek değerleme işi `42536567400` başarıyla tamamlandı.
100/100 kaynak kimliği, 38/100 tarihli hisse sınıfı, 57 fiyat ve
38 piyasa geçmişi doğrulandı. Özellikle önceki 51-GET çalışma
sınırını aşan yeni şirketlere ulaşıldı; artifact `13640160185`.

Bu kaynak paketini tüketen skor işi `42536926634` başarıyla
tamamlandı. 100 şirketten **7 gerçek 100 puanlık araştırma skoru**
oluştu: MU 92; AAPL 67,5; MSFT 66,5; CRM 66;
MRVL 64,5; TXN 63; AMAT 59,5. 7 şirketin her birinde dokuz
SEC finansal teyidi mevcut. 93 puansız: **61 değerleme kanıtı
eksik**, 24 model dışı sektör, 6 eksik model finansal girdisi,
2 kritik finansal inceleme. Kaynak artifact `13639024015`.
ZIP CRC ve manifest SHA-256 bütünlüğü doğrulandı; arşiv
`docs/evidence/live-seven-score-audit-2026-11-09.json`.

Önceki 84 engel kayıtlı eski kesime aittir; yeni **61**
aynı eski listenin birebir güncel kalan kişileri anlamına gelmez,
güncel resmî skor raporundaki durum sayısıdır.
`mvp_accepted=false`, yatırım onayı yok; gelecek getiri
modeli kanıtlanmadı. Eksik veri sıfır kabul edilmedi.

Sonraki iş: 61 değerleme kanıtı engelinin kaynak sağlayıcı,
tarih, hisse sınıfı ve piyasa geçmişi dağılımını güncel artifact
üzerinde ayır; yeni SEC mali tablo dönemi gelirse tazelik ve
kıyas dönemlerini yeniden doğrula. Desteklenen sektör ve yeterli
finansal girdisi bulunanlar önceliklendirilecek. Yalnız
canlı kaynaklı tam skora geçmiş şirketler sıralamada yer alacak.


## 9 Kasım 2026 — Veri üretmeyen SEC koşusundan bağımsız günlük değerleme devamı (PR değerlendirmesinde)

Başlangıç main `35b58194c972d7fb4bcdd812a1d6bcd81e88a8dd`,
PR #51 kodu tam Python 3.11/3.12/3.13 CI üzerinden geçti,
başka açık PR yok. Değerleme arşivinde 84 skorsuz şirketin
22'sinde dokuz temel finansal kalem dolu; 75 fiyat isteği
beklemede (tarihsel paket `42465060347`). Son canlı üç
tam puanlı şirket MU, AAPL ve MSFT.

Saatlik SEC koşusu son doğrulanmış paket sınırında veri
üretmeden atlandığı için `workflow_run` tetiklenmesine rağmen
değerleme devamı yeni artifact oluşturmuyor. Buna çare olarak
`valuation-live.yml` günlük 09:17 UTC zamanlayıcısıyla son
**kanıt üreten** SEC arşivini yeniden referans alacak. Arşiv
kimliği ve SHA korunur; 6 saat üzeri tohum gövdeleri taze
gibi kabul edilmez, gerçek kamu GET isteği gerekebilir.
Yeni dağıtım `push` için 250, günlük çalışma için 100,
manuel istek için seçilen 0–501 GET üst sınırı uygulanır.
Önceki başarılı değerleme durumundan checksum/lease
korumalı şirket rotasyonu sürdürülür. Zamanlayıcı yeni
fiyat, skor veya MVP kabulü garantisi değildir; ücretli
kaynak/gerçek alım satım yok.

Testler `test_valuation_live_workflow.py` ve Foundation
CI ile doğrulanmalı. PR başarıyla birleştiğinde ilk
otomatik değerleme sonuçlarını ayrıca denetle; yalnız
artifact raporundaki yeni kanıtı ilerleme say.


## 9 Kasım 2026 — 84 değerleme engeli için adil GET bütçesi ve devam imleci (PR testinde)

Başlangıç main `c8807e1ff33bb4bee2f120cc6bb95a46c9564ae6`
(PR #50), son sürüm Python 3.11, 3.12 ve 3.13
Foundation CI `42535358371` başarılı. Eski SEC hisse tarih
anomali düzeltmesi ana dalda. Mevcut canlı SEC akışında hâlâ veri
üretmeyen yeşil koşular bulunuyor; güncel ve doğrulanmış skor üç şirkette.

Kayıtlı `42465060347` fiyat paketi ve `42466864670` skor paketi
eşleştirilerek 84 değerleme engeli şirket bazında ayrıldı:
22 şirketin dokuz temel finansal girdisi mevcut, 75'inde fiyat
aşaması beklemede, 64'ünde hisse kanıtı hâlâ kaynak bekliyor.
Bu sayılar geçmiş paket kesimine aittir; yeni canlı puan üretildi
anlamına gelmez. CSV çalışma listesi oturum çıktısıdır, yeni
finansal verinin yerini tutmaz.

`ValuationSourceCollector` daha önce her çalışmada aday sırasının
başından yeniden tarıyordu. 15 dakikalık fiyat TTL ve sınırlı GET
bütçesiyle daha sonraki şirketlere hiç ulaşılamama riski var.
Yeni dar değişiklik, son gerçekten GET yapılan şirketin hemen
sonrasını kilit/checksum kontrollü SQLite devam imlecine kaydeder.
Sonraki çalışmada buradan başlar; ancak rapor şirket sırasını
özgün aday listesindeki gibi gösterir. Aday listesi/order
değişirse imleç eski kimliğe uygulanmaz. Sıfır istek bütçesinde
imleç ve kaynaklar değişmez; bozuk imleç baştan güvenle başlar.
Fiyat, hisse sınıfı, SEC özgün belge, kaynak tazeliği ve skor
kabul koşulları gevşetilmedi.

`tests/test_valuation_cursor.py` bütçe devri, sıra, sıfır istek
ve bozuk checksum durumlarını sınar. Tam CI geçmeden merge
yapılmayacak. Değişiklik PR ve test aşamasındayken yeni şirket
fiyatı veya nihai skoru doğrulanmış sayılmaz.

Sonraki iş: CI ve güvenli merge; eski state/kanıt dosyalarını
koruyarak gerçek devam çalışması ve taramanın önceki 51 GET
bütçesinin ötesine geçtiğinin kanıtı; sonra fiyat/özgün hisse
belgesi/geçmişi beraber geçebilen şirketleri skorlama zincirine al.


## 9 Kasım 2026 — Eski SEC hisse tarihi anomalilerini sınırlı karantinaya alma (PR değerlendirmesinde)

Başlangıç main `9a2a614d619a285b248c450204c6213b038e5eed`,
açık PR yok, Foundation CI `42530908316` başarılı.
Sonraki saatlik SEC/valuation/score `42532334024`, `42532384108`,
`42532403913` işlerinin üçü de başarıyla kapanmasına karşın
hiçbiri yeni artifact üretmedi; bu yeşil durum yeni veri veya skor
anlamına gelmiyor. Son üretim skor koşusu `42466864670` üç
şirket için gerçek 100 puanlık araştırma skoru verdi.

`valuation-share-cover-audit-2026-11-09.json` dört şirkette
(GS, SCCO, ADBE, ON) `disclosed_shares: invalid share observation`
hatası kaydetti. SEC Companyfacts'teki tarih sırası ters olan
**eski ve seçilmeyen** DEI hisse adedi gözlemleri karantinaya alınıp
kaynağın özgün tarihi ve accession bilgisi korunacak şekilde
`disclosed_shares` ayrıştırması daraltıldı. Güncel/en son tarihli
gözlemde `end > filed`, negatif/kesirli sayı, belge kimliği
uyuşmazlığı, gelecek filing veya çelişen son kayıt kabul edilmiyor.
Aynı kaynağın yeniden tarihlenmesi ya da sayısal operandı değiştirme
işlemi yok. `tests/test_historical_share_chronology.py` altı
sınır senaryosu içerir; tüm sonuçlar CI ile doğrulanmadan
birleştirme yapılmaz.

Bu düzeltmenin dört gerçek şirkette kaçını kurtardığı **henüz
canlı ham kaynak tekrarı ile doğrulanmadı**. Diğer değerleme ve
finansal engeller mevcut; MVP hâlâ kabul edilmedi. Sonraki iş:
tam regresyon, ayrı PR ve merge; ardından özgün tarihli
kaynak tekrarında ilgili dört şirketin share/price/history
statülerini denetleme. Puan veya yatırım onayı tahmin edilmeyecek.


## 9 Kasım 2026 — SEC kapağındaki sabit kuponlu borçlar hisse adedinden ayrılıyor

Başlangıç main `3441a98b7ce9c37b0576594a845ec09991add011` (PR #48).
Main Foundation CI `42521481622` başarılı, açık PR yoktu. Son iki
canlı kabul ve değerleme koşusu yeni artifact üretmedi. Son üretim
finansal state/evidence `42455760184` (sequence 10, artifact
`13608291162` ve `13607408956`), değerleme `42466713390`,
skor `42466864670`.

Değerleme artifact `13612550004` ZIP SHA-256, CRC ve SQLite bütünlüğü
kontrol edildi. Reddedilen 18 adayın kullanılan kaynakları URL, SHA-256
ve gözlem zamanı ile eşlendi. Altı adayın özgün kapağında, şirketin
SEC submissions listesinde bulunmayan sabit kuponlu borç senetleri
vardı. Bu başlıklar artık aynı kapaktaki sembol ve borsa bilgisiyle
ayrı kanıt olarak saklanır. Belirsiz veya çelişkili kayıt ve eşleşmeyen
metadata sembolü reddedilir. Borç sembolleri adi hisse adedine katılmaz.

100 adaylık sıfır GET tekrarında özgün kesim tarihi kullanıldı.
14 eski hisse kanıtı birebir korundu. ABBV, JNJ, KO, LLY, PG ve WMT
için özgün SEC belgesindeki hisse adedi Company Facts ile eşleşti.
100 kimlik, 20 tarihli hisse sınıfı/adedi, 25 geçerli fiyat ve 20
geçerli piyasa geçmişi görüldü. 12 geçersiz kayıt hâlâ incelemede.
Kanıt: `docs/evidence/valuation-share-cover-audit-2026-11-09.json`.

25 odaklı test başarılı. İlk olumsuz test, mevcut tekli sembol takma
adının sabit kuponlu borcu eşleşmeyen metadata sembolüyle
ilişkilendirebildiğini gösterdi. Bu eşleme engellendi ve test geçti.
Tam regresyon ve kesin PR head CI birleşim öncesi denetlenir.

Son canlı finansal kapsam 100 metadata, 100 kayıtlı adi hisse örneklemi,
98 finansal şirket, 961 kabul edilen değer, 704 hesaplama ve üç araştırma
skoru. Yeni canlı kabul veya skor yok. Sequence 10 sınırı ve üretim state
korundu. Sıradaki iş: dört adayın tarih sırası hatalı eski Company Facts
satırlarını incele, yalnız kesin olarak eski satırlar için güvenli
karantina testi geliştir. Güncel satır hatasında geriye dönüş yapılmaz.

## 8 Kasım 2026 — Piyasa geçmişi bütçesi doğrulanmış hisse sınıfına ayrılıyor

Başlangıç main `d1d5b08c327ea5af89f627d245dde4e97319b7c8` (PR #47).
Main Foundation CI `42518515562` başarılı. Başlangıçta açık PR yoktu.
En son canlı kabul `42517570832` ve onu izleyen değerleme/skor çalışmaları
artifactsız tamamlandı. Son üretim finansal state/evidence `42455760184`
(sequence 10, artifact `13608291162` ve `13607408956`), değerleme
`42466713390` ve skor `42466864670` olarak belirlendi.

Değerleme ve skor ZIP SHA-256/CRC, üç skor raporu SHA-256, değerleme
SQLite bütünlüğü, 404 ham gövde SHA-256 ve 405 kaynak gözleminin
taşınabilir paketle eşitliği doğrulandı. Skor manifesti aynı değerleme
kaynak manifestine bağlı. 84 değerleme engelinin 73'ünde en az bir istek
bütçe nedeniyle ertelenmiş. Hisse adedi eksik 4, geçersiz sınıf/adet kanıtı
18, kaynak bekleyen 62 aday var. Arşivde sınıfı doğrulanmayan yedi aday
için ayrı piyasa geçmişi GET isteği yapılmış.

Toplayıcı artık geçerli fiyat bulsa bile piyasa geçmişini ancak tarihli
hisse sınıfı doğrulandığında işler. Ertelemeyi `share_class_unverified`
olarak yazar. Fiyat ve hisse sınıfı kontrolleri bağımsız kalır. Mevcut
arşivde, özgün kesim tarihiyle sıfır GET tekrarında 100 kimlik, 14 tarihli
hisse sınıfı ve 25 fiyat sonucu aynı kaldı. Geçerli geçmiş 21'den 14'e
indi ve 405 gözlem korundu. Yedi eski GET, sonraki çalışma için ölçülmüş
tasarruf değildir. Kanıt: `docs/evidence/valuation-history-budget-audit-2026-11-08.json`.

18 odaklı test başarılı. İlk odaklı koşuda tarihî ORCL beklentisi eski
politikaya göre geçerli geçmiş arıyordu. Arşivi değiştirmeden testin yeni
erteleme durumunu ve ham gözlemin korunduğunu denetlemesi sağlandı.
Tam regresyon ve kesin PR head CI birleşim öncesi denetlenir.

Son kayıtlı kapsam 100 metadata, 100 kayıtlı adi hisse örneklemi,
98 finansal şirket, 961 kabul edilen değer, 704 hesaplama ve üç araştırma
skoru. MVP kabul edilmedi. Yeni canlı veri toplanmadı. Finansal state,
sequence 10 sınırı, fiyat tazeliği ve kaynak önceliği korundu.
Sıradaki iş: sınıf/adet denetiminde reddedilen 18 adayın kaynaklarını
özgün bildirim ve sınıf bazında incele, düzeltilebilir kayıtları belirle.

## 8 Kasım 2026 — Değerleme engelleri kaynak ve kontrol aşamasıyla açıklanıyor

Başlangıç main `99e57ff636d56102b00721b680c49119c7f775f8` (PR #46).
Foundation CI `42467491984`, Python 3.11/3.12/3.13 başarılı; açık PR yoktu.
Yereldeki yarım `fix/valuation-blocker-diagnostics` çalışması incelenip
aynı dalda tamamlandı; paralel özellik veya yeni toplayıcı başlatılmadı.

Eksik kaynak URL'si, eksik hisse adedi, belirsiz özgün bildirim, eski fiyat,
hisse sınıfı uyuşmazlığı ve SEC finansal teyit reddi artık JSON üzerinden
Türkçe Markdown/HTML şirket raporuna taşınıyor. Kaynak SHA ve özgün gözlem
tarihi korunuyor. Reddedilen girdilere puan verilmiyor; hesaplama, kaynak
önceliği, dönem/para birimi ve tazelik koşulları gevşetilmedi.

Sekiz odaklı test başarılı; iki kayıtlı skor entegrasyonu ve beş kayıtlı
değerleme testi başarılı. İlk tam regresyon 740 testte üç eski rapor
birebir karşılaştırmasını yeni tanı alanları nedeniyle reddetti. Testler,
yalnız ek tanı alanlarını ayrıca denetleyip eski raporun tüm finansal/skor
alanlarını birebir karşılaştıracak şekilde düzeltildi; tarihî arşivler
korundu. Son tam regresyon 740/740 test, 118,920 saniye başarılı; CLI status
kontrolü de geçti. Aradaki ikinci regresyon, test modülü düzeltmeden önce
belleğe yüklendiği için bir eski karşılaştırma hatasını yineledi; son temiz
çalıştırmada hata yok.
PR #47 kod head `0147a7aef985cb9054ca55c043e5b5d85b9b446e` için
Foundation CI `42517950341`, Python 3.11/3.12/3.13 başarılı. Bu belge
kaydı sonrası nihai head CI ayrıca başarılı olmadan merge yapılmayacak.
Bu testler kayıtlı/sentetik kaynaklarla yürütüldü, yeni canlı kabul değildir.

Son veri üreten finansal run `42455760184` için state `13608291162` ve
evidence `13607408956` mevcut ve süresi dolmamış. Sonraki 13 main canlı
kabul koşusu (`42458573062`–`42517570832`) ayrı ayrı kontrol edildi:
toplama adımı skipped, artifact yok; recovery paketi de yok. Bunlar veri
ilerlemesi sayılmadı. State indirilip değiştirilmedi; MAX_REVIEWED_SEQUENCE
10 olarak korundu. GitHub CLI kimlik doğrulaması yok; bağlı GitHub API
üzerinden inceleme/yayın yolu kullanıldı, yeni izin istenmedi.

Son kaydedilmiş canlı sayılar değişmedi: 100 metadata/100 kayıtlı adi hisse
örneklemi, 98 şirkette 961 finansal değer, 704 hesaplama; skor run
`42466864670` üç araştırma skoru/97 skorsuz aday. Bu oturumda bu sayılar
yeniden üretilmedi; güncel 100 şirket MVP kabulü yok. Tarihî 18 skor
regresyon örneği güncel kabul sayılmadı.

Sonraki uygulanabilir iş: kesin head CI'ı doğrulayıp güvenli merge yap;
sonra 84 değerleme kaynak engelini son doğrulanmış canlı paket üzerinde
bu tanılarla yeniden değerlendir ve kaynak tamamlama sırasını belirle.
Yeni sequence veya istek bütçesi ancak sonuç/kaynak denetiminden sonra
ayrı kararla açılabilir. Backtest, gölge portföy ve alım-satım kapalı.

## 8 Kasım 2026 — İlk üç gerçek 100 puanlık araştırma skoru üretildi

Ana dala birleşen PR #45 commit `3341231`, Python 3.11/3.12/3.13
Foundation CI başarılı. Canlı SEC finansal kaynak run `42455760184`;
yeni değerleme kaynak run `42466713390` başarılı, önceki finansal
paketi aynı gerçek run kimliğiyle kullandı. İlk resmî skor run
`42466864670` başarılı: 100 aday, üç altı bileşenli
`scored_research_hypothesis`, 97 skorsuz, iki kritik finansal inceleme.

Sıralama: MU **92/100** (SIC 3674), AAPL **67,5/100** (SIC 3571),
MSFT **66,5/100** (SIC 7372). Hesaplar seçili kaynakların özgün
tarihleri, dokuz SEC finansal teyidi, önceki yıl gelir dönemi, özgün
hisse sayısı, fiyat ve piyasa geçmişiyle tam `build_score_report`
motorundan üretildi. ZIP CRC ve üç raporun SHA-256 manifesti eşleşti;
bileşenler ve toplamlar tekrar kontrol edildi. Ayrıntı:
`docs/evidence/first-live-score-2026-11-08.json`. Kaynak Actions
artifact `13612260683` (`first-live-score-evidence`).

Skorsuz 97 adayın açıklanmış engelleri: 84 değerleme kaynak kanıtı
eksik; altı desteklenmeyen sektör; beş finansal/model inceleme girdisi
eksik; iki kritik finansal inceleme (PM, DELL). Bu sayılar
`build_score_report` blocker sonuçlarıdır; gerçek şirket yatırım
uygunluğu anlamına gelmez.

**MVP kabul edilmedi; `mvp_accepted=false`, yatırım onayı yok.**
Model araştırma hipotezidir, performans tahmini ve gerçek alım/satım
yapılmadı. Sonraki iş: 84 değerleme engelini kaynak, yaş, hisse sınıfı
ve fiyat geçmişi nedenlerine ayır; sıradaki desteklenen sektör ve
dokuz girdisi tamam şirketleri öncele. SEC ve piyasa kanıtlarını
yeniden tarih vererek taze kabul etme; üretilen skoru arşivle.
Gölge portföy, backtest veya model genişletmeye geçme.


## 8 Kasım 2026 — Gerçek tam skor için karşılaştırmalı dönem ve kaynak zinciri (PR bekliyor)

Sequence 10 finansal durum paketi 100 şirket, 961 kabul edilmiş değer,
704 hesaplama ve 0 resmî skor içeriyor. İlk canlı değerleme kaynak işi
42465060347 başarıyla tamamlandı: 100 tam kimlik, 11 doğrulanmış tarihli
hisse sınıfı, 20 geçerli fiyat ve 15 geçerli piyasa geçmişi; yeni GET 51.
Bunların tamamı 100 puanlık yatırım araştırma skoru değildir.

Canlı arşivlerde AAPL, MSFT ve MU için desteklenen SIC modelleri, dokuz
temel finansal kalem, aynı yıllık bildirimden açık önceki yıl gelir dönemi,
fiyat, hisse sınıfı ve piyasa geçmişi kanıtları bulunuyor.
Resmî `build_score_report` henüz çalıştırılmadığından tamamlanmış
skor/rank ilan edilmiyor. Sayısal ön hesap ile resmî kabul birbirinden
ayrılıyor.

Yeni `prepare_first_score_plans.py` yalnız SEC'nin aynı accession
numaralı yıllık gelir gözlemlerinden ardışık dönemleri seçer; hash,
şirket, tarih, tam finansal girdi, sektör ve piyasa kanıtını denetler.
`first-live-score.yml` değerleme koşusunun tam finansal kaynak ID'sini
kullanarak ilgili iki paketi indirir; `research-batch` ile güncel ve
önceki yılı Yahoo→SEC→Nasdaq→Finnhub sırasıyla çözümler, ardından
`scripts/build_current_scores.py` üzerinden gerçek altı bileşenli
puanlama ve Türkçe rapor üretimini dener. Eksik kanıtta puan üretmez.
Sonuçların kaynak ve hata kayıtları 90 gün korunur. Fon/banka/GYO
modellerini zorla kabul etmez, alım-satım yapmaz.

Sonraki iş: yeni testlerin Python 3.11/3.12/3.13 CI sonucunu denetle.
Başarılıysa güvenli merge; ardından gerçek Actions skor denemesinin
`first-live-score-evidence` paketindeki sonuç ve engelleri incele.
MVP kabulü ve gerçek yatırım onayı henüz yok.


## 8 Kasım 2026 — Nihai skor için otomatik kaynak devri (PR testinde)

Başlangıç `main` 5ab3292; açık PR yok, 724 test Python 3.11/3.12/3.13
başarılı. En son gerçek finansal dilim sequence 10 / run 42455760184:
100/100 adi hisse örneklemi, 961 kabul edilmiş finansal değer, 704 aritmetik
sonuç, 0 tam skor. Sonraki saatlik 42458573062 kanıt üretmeden atlandı.
Aynı kesim tarihinde doğrulanmış fiyat, piyasa geçmişi, hisse sınıfı ve
karşılaştırmalı önceki yıl batch'i puanlama modülüne henüz bağlanmadı.

`valuation-live.yml` iş akışı, ana dala alındığı ilk push sırasında
son geçerli SEC kanıt paketini seçerek ilk denemeyi de tetikler; ayrıca
başarılı ana dal SEC koşusunun
`live-acceptance-evidence` artifact dosyasını doğruladıktan sonra
otomatik tetiklenecek şekilde düzenlendi. Kanıt üretmeyen dilimler atlanır;
son başarılı değerleme çalışmasının ayrı durum paketi yüklenebilir; 51 GET
varsayılanı, 501 üst sınırı, SEC iletişim kimliği, kaynak SHA doğrulaması ve
tekil concurrency korunur. Sektör/skor kabulünde gevşetme, ticaret emri,
yeni ücretli kaynak veya eski radar deposuna müdahale yok.
Testler `test_valuation_live_workflow.py` ve Python CI ile doğrulanacak.
Bu iş tek başına canlı değerleme veya 100 puanlık skor üretildi demek değildir.

Sonraki adım: PR CI'ı doğrula, güvenli şekilde ana dala al; bir sonraki
gerçek kaynak üreten SEC koşusunun otomatik değerleme artifact dosyasını
denetle; karşılaştırmalı dönem ve kaynak paketlerini `score-report`
girdilerine bağlayıp ilk gerçek skoru üret. Finansal alanlar eksikse
tamamlama/tanım kanıtı olmadan sıfırla doldurma.


## 8 Kasım 2026 — İlk prototip için ayrı canlı değerleme kaynağı çalışma yolu (PR bekliyor)

Sequence 10 (run 42455760184) günlük iş akışında 100/100 kayıtlı adi hisse
örneklemini doğruladı; 961 kabul edilmiş finansal değer, 704 aritmetik sonuç,
0 skor üretti. Bu, aktif hisse evreni veya yatırım kabulü değildir.
Saatlik 42458573062 işi inceleme sınırında toplama yapmadı ve yeni kanıt
üretmedi. İş sırası veri toplama kotasını artırmak değil, fiyat/hisse sınıfı
ve sektör/kıyaslama/değerleme kanıtlarını aynı kesim tarihinde bağlamak.

Manuel `.github/workflows/valuation-live.yml`, önceden doğrulanmış
`live-acceptance-evidence` paketini sayısal run ID ile indirir;
SHA kontrollü içeriği `collect-valuation-sources --seed-bundle` ile
kullanır. Bağımsız 501 GET üst sınırı, 51 varsayılanı, ana dal ve tekil
çalışma kilidi vardır. Önceki finansal durum yazılmaz; sonuç ayrı artifact
dosyasında saklanır. Puanlama ve gerçek alım satım yoktur.
`tests/test_valuation_live_workflow.py` koruma sözleşmesini denetler;
kullanım `docs/VALUATION_LIVE_WORKFLOW_TR.md` içindedir.
Bu satırlar yeni canlı değerleme sonucu anlamına gelmez.
PR testleri doğrulanmadan ana dala alınmaz.

Sonraki iş: PR CI'ı doğrula, güvenli birleştirme; ardından
sequence 10 paketini kullanarak ilk manuel canlı fiyat/hisse kaynağı
çalışmasını başlatıp gerçek sonuçlarını denetle.


## 8 Kasım 2026 — Nasdaq metin erişimi düzeltmesi ve değerleme kaynaklarının kullanımı

Başlangıç main 1beb58e, PR #41 birleştirildi. Kesin head 667f255 üzerinde
714 test Python 3.11/3.12/3.13 ile başarılı; küçük canlı erişim işi geçti.
Sequence 9 run 42453626663 tamamlandı. 110 dosya, beş SQLite, 1189 kaynak
gözlemi, rapor manifestleri ve 1037 finansal kaynak referansı bağımsız doğrulandı.
Önceki 888 gözlem, 100 özgün yıllık belge ve 1400 alan anahtarı korunmuş.
1400 sorgunun tamamı işlendi: 961 değer, 439 pending_data, not_started 0.
98 şirkette değer var, RY/SNDK'da yok; 704 hesaplama ve 0 skor. Kaynaklar:
docs/evidence/live-sequence9-audit.json; state libfile_9780498ca4ec819198fa2eaab12f5f9e,
evidence libfile_1babc9b8973c819183f8f41ddd68feb4.

Adi hisse kabulü 0/100: Nasdaq FTP zaman aşımı ardından www metin dağıtımı
HTTP 406 döndürmüş. Başarılı preflight text/plain kullanırken yeni MVP yolu
application/json varsayılanını gönderiyordu. Nasdaq listelerine text/plain
iletimi düzeltildi; test fabrikası başlığı denetliyor. 32 MVP testi başarılı.
Bu düzeltmenin canlı kabulü henüz görülmedi. Bağımsız denetim sonrası yalnız
sequence 10 açılır; finansal tazelik, kaynak önceliği ve kabul kapıları korunur.

Değerleme toplayıcısına mevcut --seed-bundle CLI seçeneği bağlandı. Kamu kaynak
paketi bütünlüğü denetlenip altı saat içindeki özgün gözlemler aktarılıyor.
Eski/gelecek tarihli ve 16 MB üstü gövdeler ayrı sayılıyor. Fiyat/piyasa geçmişi
15 dakika tazelik kapısını ayrıca geçmek zorunda; aktarım tarihi gözlem tarihi
olamaz. İstek bütçesi 0 iken doğrulanmış girdiler kullanılabilir, eksikler ağ
çağrısı yapılmadan beklemede kalır. Çakışan girdi/çıktı dizinleri reddedilir;
bozuk pakette kira serbest bırakılır. Mevcut cache gövdesi de boyut sınırından geçer.

52 değerleme testi ve 721 tam regresyon testi (107,574 saniye) başarılı.
Gerçek ağ çağrısı olmadan tam kaynak, eski fiyat,
eski/gelecek gözlem, bozuk paket, boyut sınırı ve CLI aktarımı sınandı. Tam
regresyon geçti; Nasdaq düzeltmesi sonrası 32 MVP testi de geçti. Kesin PR
head CI birleşimden önce denetlenecek. Bu değişiklik
tek başına canlı değerleme, skor, aktif adi hisse veya MVP kabulü değildir.
Kullanım: docs/VALUATION_SOURCE_REUSE_TR.md.

Sonraki iş: sequence 10 adi hisse kabulünü incele; yeni kanıt paketini
fiyat/piyasa geçmişi toplamasında kullan, karşılaştırmalı dönem ve değerleme/risk
raporunu aynı tarihli finansal girdilere bağla. Skor önkoşulları gevşetilmez.

## 8 Kasım 2026 — Adi hisse kanıtı ana hatta bağlandı; sequence 8 denetlendi

Başlangıç main f338310 (PR #40); açık PR yok. Run 42391678693'ün
state/evidence ZIP SHA-256, CRC, 109 dosya ve beş SQLite bütünlüğü doğrulandı.
888 kaynak gözlemi, taşınabilir kaynak paketi ve rapor manifestleri eşleşti.
Önceki 712 gözlem, 100 özgün belge ve 1374 sorgu anahtarı korunmuş.
Bekleyen 26 sorgu denenmiş; toplam 1400 alan kaydı var. Alan kaydı başarılı
ve güncel finansal değer demek değildir. 392 değerin 407 kaynak referansı
arşivde bağımsız eşleştirildi. Kanıt: docs/evidence/live-sequence8-audit.json.

Canlı rapor: 100 dönem/100 yeniden kullanılan yıllık belge, ertelenen dönemsel
alan 0; 54 şirkette 392 güncel değer, 305 hesaplama, skor 0. Finansal veri
TTL ve çalışma bütçesi nedeniyle kapsam henüz 100 şirket için tamamlanmadı.
Son dilim 500 yeni alan işledi, 900 alan not_started kaldı. Bu nedenle canlı
varsayılan bütçe mevcut 100 × 14 alanı kapsayan 1400 oldu. PR denemesi 30 alan,
120 dakika sınırı, altı saatlik tazelik ve kilitler değişmedi. Bu yeni bütçenin
canlı sonucu henüz görülmedi; eksik kaynağın tamamlanacağı garanti edilmiyor.
Geçmiş değerler yeni tarih verilerek güncel sayılmadı.

MVP artık SEC kimliği, iki Nasdaq liste kaynağı ve yıllık bildirim kapağını
mevcut katı doğrulayıcıyla birleştirir. Sonuç common-share-evidence.json,
şirket JSON kaydı ve Türkçe raporda gösterilir; taşınabilir dışa aktarıma
alınır. Yıllık metadata yoksa ek ağ çağrısı yapılmaz. Kaynaklar yok, eski,
çelişkili veya farklı hisse sınıfındaysa kabul verilmez. Kayıtlı adi hisse
örneklemi kabulü finansal/sektör/yatırım kabulüne ve skora dönüşmez.
Bu entegrasyonun testleri kayıtlı/sentetik kaynaklarla yürütüldü; henüz yeni
canlı adi hisse kabulü iddiası yok. Yalnız sequence 9 denemesine izin verilir.

İki kurtarma paketi kaydedildi:
state libfile_78b6609183e881919851b93563b75907,
evidence libfile_55ea167067b08191813590b40b921974.
İlk odaklı testlerde metadata bütçesi ve küçük gövde sınırı senaryoları yeni
liste çağrıları nedeniyle başarısızdı; metadata yoksa çağrıyı atlama düzeltildi.
Taze kaynak paketinin gözlem sayısı 2'den 5'e çıktı; tazelik/tarih koruma
beklentileri bu üç yeni kimlik/liste kaynağını kapsayacak şekilde güncellendi.
31 MVP testi, 6 kapsam testi ve 23 checkpoint testi başarılı. Tam regresyon
713 test / 108,686 saniye başarılı; ardından eklenen eksik liste senaryosu
dahil 6 kapsam testi ve 23 checkpoint testi tekrar geçti. Kesin PR head CI
birleşimden önce denetlenecek.

Sonraki iş: sequence 9 gerçek liste/kapak kabulünü incele; finansal sorgu
bütçesi ile tazelik penceresini 100 şirket kapsamını tamamlayacak şekilde çöz;
sonra karşılaştırmalı dönem, fiyat/değerleme/risk ve açıklanabilir sıralama.
MVP tamamlanmadı; yüzde veya teslim garantisi verilmedi.

## 7 Kasım 2026 — Sequence 7 bağımsız denetimi tamamlandı

Başlangıç main 834c4c9 (PR #39), açık PR yok. Son saatlik koşular başarılı
ancak sınır nedeniyle veri toplama atlanıyor. Yeni artifact indirme erişimiyle
run 42309920856'nın iki ZIP'i alındı; GitHub SHA-256 ve CRC eşleşti.
109 durum dosyası, beş SQLite bütünlüğü, alan payload özetleri, ham yanıtlar,
712 gözlemli kaynak paketi ve rapor manifestleri doğrulandı.

#13'teki 559 kaynak gözleminin, 100 belge gövdesinin ve 1361 alan anahtarının
tamamı korunmuş. Alan anahtarlarının korunması, her güncel değerin eskiyle
aynı olduğu anlamına gelmez. 13 yeni alan kaydı var. Önceden hiç denenmeyen
39 sorgunun 13'ü denenmiş (12 collected, 1 pending_data); 26'sı hâlâ eksik:
AKAM 8, FFIV 9, TYL 9. Rapor dönem kaybı bu alanların plan dışı kalmasına yol açmış.

Bağımsız doğrulanmış rapor: 100 üstveri, 98 şirkette 695 değer, 481 hesaplama,
50 kullanılan yıllık belge, 450 ertelenen dönemsel alan, 0 skor.
Veritabanında 100 belgenin tamamı mevcut. PR #39 koduyla bu veritabanının
ayrı kopyasında sıfır ağ/sıfır indirme bütçeli gerçek belge tekrar kontrolü:
100 belge yeniden kullanıldı, 100 dönem doğrulandı, ertelenen dönemsel alan 0.
Asıl 109 dosyanın özetleri değişmedi. Bu ağsız entegrasyon denemesidir;
yeni güncel fiyat/finansal kabul veya aktif adi hisse kabulü değildir.

Denetim kanıtı: docs/evidence/live-sequence7-audit.json. Kurtarma kopyaları:
state libfile_f385ef9b2ea08191b1de30b45fcffe21,
evidence libfile_6fada512135481919a47ead0de4387d0.
Bu denetime dayanarak yalnız bir ek dilim (sequence 8) açılır; 8 ve üstünde
tekrar inceleme gerekir. Concurrency, kilitler, kaynak sırası ve kabul koşulları
korunur. Test/CI başarılı olmadan ana dala alınmayacak.

Sonraki iş: yeni dilimde 100 dönem kapsamının korunduğunu ve 26 sorgunun
çalıştığını doğrula; ardından aktif adi hisse doğrulaması ve değerleme hattı.
MVP henüz tamamlanmadı; 10–12 Kasım hedefi erişim/yürütme koşullarına bağlı.

## 7 Kasım 2026 — Yıllık belge devamlılığı ve MVP yol haritası

Başlangıç main 944e37e (PR #38); açık PR yok, ana dal CI başarılı.
MVP hattı SEC üstverisinden seçilmiş aynı accession/belge/dönem için arşivdeki
SHA doğrulanmış dosyayı altı saat geçtiği için düşürmeyecek. Özgün retrieved_at
korunur; yeni gözlem veya aktif adi hisse kabulü sayılmaz. Değişen belge anahtarı,
bozuk özet ve gelecekteki kayıt zamanı reddedilir. Fiyat, finansal değer ve
SEC üstveri tazelik sınırları değişmedi; genel DocumentRunner TTL varsayılanı da
korundu. Yalnız güncel metadata ile çalışan MVP hattı arşiv yeniden kullanımını açar.

16 belge + 16 MVP testi başarılı. Otuz günlük belge ve sıfır indirme bütçesiyle
kayıtlı örnek uçtan uca denemesinde dönem korunur, yeni GET yok, skor 0.
Bu fixture kontrolüdür; yeni canlı kabul değildir. Tam regresyon ve PR CI
birleşim öncesi denetlenecek. Dilim sınırı artırılmadı, yeni toplayıcı açılmadı.

Son run 42309920856 paketleri bağımsız indirilip denetlenmedi. Önceki oturumun
log özeti 98 şirkette 695 değer/50 belge bildiriyor; bağımsız arşiv sayacı değildir.
Son bağımsız paket denetimi #13: 96 şirket/933 değer/100 belge/0 skor.
Veri silinmesi veya tam düzelmiş canlı sonuç iddiası yok.

İş sırası ve koşullu 10–12 Kasım hedefi: [MVP_ROADMAP_TR.md](MVP_ROADMAP_TR.md).
Sonraki iş: son arşiv bütünlüğü ve 39 alanı doğrula; ardından aktif adi hisse,
karşılaştırma dönemleri, fiyat/sektör/risk ve Türkçe rapor kabul zincirini tamamla.
Work bağımsız yürütme hatası açık; ilk sürüm kabul edilmiş değil.

## 7 Kasım 2026 — İnceleme sınırında veri toplamamanın görünür kılınması

Başlangıç main `2281e37019a7ac45b0c1d42b2e31100ae149dbea`, PR #37;
açık PR yok. Main CI Python 3.11/3.12/3.13 başarılı.
Run `42309920856` toplama, taşınabilir kanıt, mühürleme ve iki artifact yükleme
adımlarını başarıyla tamamlamış. State artifact `13548118352`, evidence
`13548561725` mevcut, süresi dolmamış. Bu oturumda paketler indirilmedi;
yeni finansal sayaçlar ve bağımsız bütünlük/kayıpsızlık kabulü yapılmadı.
Run `42341264664` bütünlük adımını geçti ama veri toplamayı atladı.
Başarılı workflow sonucu yeni veri ilerlemesi olarak raporlanmamalı.

İnceleme sınırında checkpoint aracı artık Actions özetine Türkçe açıklama,
doğrulanmış run ID, devam sırası ve sınırı yazar. Kabul/limit/kira kuralları
değişmedi; yeni toplayıcı başlatılmadı. Sınır altı, sınır ve sınır üstü testleri
özetin eski içeriğini koruduğunu ve yalnız toplama kapalıyken yazıldığını denetler.

Günlük Work görevi etkin; kayıtlı başlangıç 8 Kasım 08:00 UTC+3.
Son bağımsız deneme 6 Kasım 23:44:38Z–23:45:13Z failed, hata çıktısı yok.
Hemen çalıştırma tekrar inline_run döndürdü; bağımsız zamanlayıcı testi değildir.
Ortam inherited/environments null olduğundan çalışma ortamı doğrulanamadı;
mevcut otomasyon araçları ortam/model değiştirme yeteneği sunmuyor.
Yerel depo klonlama başarılı; gh CLI kimlik doğrulaması bulunmadığından
log indirme yapılamadı. GitHub bağlı araçlarıyla metadata erişimi başarılı.

Son bağımsız denetimli sayaçlar #13'e aittir: 100 yıllık belge, 96 şirkette
933 değer, 684 aritmetik sonuç, 0 skor. MVP kabulü yok.
Odaklı kontrol noktası testleri: 23/23 başarılı. Yerel tam regresyon:
705 test, 154.325 saniye, başarılı. CLI status kontrolü başarılı;
MVP eksik durumunu koruyor. PR #38 CI sonucu birleşim öncesi doğrulanacak.

Sonraki iş: `42309920856` paketlerini doğrula; 39 daha önce denenmemiş alanı
ve önceki kaynakların korunmasını denetle; ardından aktif adi hisse kabulü.


## 7 Kasım 2026 — Run #13 denetimi ve sınırlı bütçede ilerleme düzeltmesi

PR #36 kaynak `eed5f6e988970de4bbf1b4f6d55b6bac2ad13bad`, main birleşimi
`64f848dea3af6bd8f8cc13f9f8f5fce299b31a93`. Foundation tests `42264624183`
Python 3.11/3.12/3.13 başarılı; yerelde 701 test/143.718s. Gerçek #8 durumuyla
CLI tekrar denemesi reddedildi, 61 dosyanın tamamı değişmeden kaldı.

Son veri üreten #13 run `42277691544`, parent `42266608774`, root `42223465006`,
sequence 6. Ardından `42308380290` gibi başarılı görünen koşular altı dilim
sınırında veri toplamayı atladı; bunlar yeni ilerleme değildir.
#13 iki ZIP CRC/SHA doğrulaması, manifestte 107 dosya, beş SQLite integrity_check,
payload/ham kaynak özetleri, 559 kaynak gözlemi ve rapor manifestleri geçti.
#8'in 249 kaynak gözlemi korunmuş. Etkin kira 0. Arşivler ayrıca kalıcı yedeklendi;
kimlikler ve ayrıntılar `docs/evidence/live-run13-audit.json` içinde.

100 yıllık belge, 96 şirkette 933 kabul edilmiş değer, 684 aritmetik sonuç,
0 skor. 316 alan pending_data, 151 alan not_started; son kategorinin 39'u
veritabanında hiç denenmemiş: AKAM 11, FFIV 14, TYL 14. Diğerleri daha önceki
kaydın yeniden kullanılma koşulunu sağlayamadığı için ertelenmiş. RY ve SNDK
14'er pending_data alanıyla henüz kabul edilmiş değere sahip değil. Kapak
kayıtları aktif adi hisse kabulü yerine geçmez; bütün adaylar review_required.

Sabit şirket/alan sırası nedeniyle süresi dolmuş başarısız kayıtlar tekrar
bütçe tüketirken listenin sonundaki yeni alanlar bekliyordu. Sınırlı BatchRunner
bütçesi artık hiç denenmemiş/geçersiz kayıtları önce, sonra en eski tamamlanan
denemeleri seçer. Rapor sırası, kaynak önceliği, bekleme süresi, kanıt tazeliği,
kira ve yatırım kabul kuralları korunur. Gerçek #13 veritabanının ayrı kopyasında
39 alanlık bütçe tam olarak bu 39 denenmemiş alanı seçti; 0 ağ çağrısı.
Yerel tam regresyon 705 test/109.925s başarılı. 23 BatchRunner ve 23 kontrol
noktası testi başarılı. Sentetik testler yeniden denemeler, eski başarılı kayıtlar ve kapsam dışı
şirketlerin yeni alanları engellemediğini doğruluyor; canlı kabul sayılmaz.

Denetim sonrası yalnız bir ek devam dilimine izin verildi: limit 7. Sequence 6
bir kez ilerleyebilir; 7 ve üzeri yine teknik inceleme ister. PR CI geçmeden
bu değişiklik ana dala alınmayacak. Yeni canlı sayılar sonuçtan sonra doğrulanacak.
Work zamanlayıcısı için başarılı bağımsız geliştirme koşusu hâlâ gözlenmedi.

Sonraki görev: sequence 7 sonucunu doğrula; 39 alanın gerçekten denendiğini,
eski kaynakların korunduğunu incele. Sonra aktif adi hisse kapsamı, güncel fiyat,
önceki dönem, sektör ve nitel risk kanıtlarını rapora bağla. MVP kabulü yok;
backtest, gölge portföy ve gerçek alım-satım açılmadı.

## 6 Kasım 2026 — Aynı run ID ile yeniden denemede eski duruma dönüş koruması

Başlangıç main `a3c00f104725f92f2c11dde5b8dac6ae27c64975` (PR #35);
açık PR yok, main Foundation tests `42243577780` başarılı.
Kod incelemesinde select() fonksiyonunun mevcut run ID'yi atladığı görüldü.
GitHub aynı çalışmayı yeniden denediğinde ID değişmediğinden, ilk denemenin
state paketi yerine daha eski parent seçilebilirdi. Bu bir kod yolu riskidir;
üretimde veri kaybı yaşandığına dair kanıt bulunmadı.

`GITHUB_RUN_ATTEMPT` 1 değilse seçim artık API çağrısından ve durum indirmeden
önce durur. Devam için yeni workflow_dispatch çalışması gerekir; son sağlam
state otomatik seçilir. Mevcut arşivler silinmez veya üzerine yazılmaz.
Eski commit'lerin yeniden çalıştırılması bu yeni korumayı içermez; eski
çalışmalarda Re-run kullanılmamalı. Aynı concurrency ve altı dilim sınırı korunur.

Odaklı 22 test başarılı: tekrar denemelerin API'ye ulaşmaması ve dosyaları
koruması, ilk denemenin geçmesi, yeni run'ın en yeni durumu seçmesi ve SQLite
mühürleme/geri yükleme turu. Yerel tam regresyon: 701 test, 143.718 saniye,
başarılı. PR CI sonucu birleşimden önce ayrıca doğrulanacak.

Güncel canlı kanıt: run `42258906464` (#11), job `128033367454` başarılı.
Logda parent `42248854054`, kök `42223465006`, sequence 4; 100 yeniden kullanılan
yıllık belge, 89 şirkette 861 kabul edilmiş değer, 625 aritmetik sonuç,
0 ertelenmiş dönemsel alan, 0 skor, 45 kamu GET. 100 aday review_required;
kapak/liste kaydı aktif adi hisse kabulü değildir. Bu oturumda yeni veri
indirilmedi ve #11 paketlerinin bağımsız ZIP/SQLite denetimi yapılmış sayılmadı.

Work yönetim görevinin 16:15Z için planlanan denemesi 17:10:41Z'de başlayıp
17:11:17Z'de failed olmuş; sonuç/hata ayrıntısı yok. Hemen çalıştırma isteği
arka plan görevi açmak yerine bu konuşmada yürütme talimatı döndürdü.
Bu, bağımsız zamanlayıcının düzeldiğinin kanıtı değildir; kök neden belirsiz.

Sonraki görev: #11 veya daha yeni durum paketini bağımsız doğrula; güncel
aktif adi hisse ve dönemler arası karşılaştırma kanıtlarını raporlama hattına
bağla. 0 skor ve MVP kabulünün eksikliği açık tutuluyor.

## 6 Kasım 2026 — Run #8 tamamlandı: 50 belge, 48 şirkette 471 değer

Son başarılı kod PR #34, kaynak `820e5db45536dedccf701147178857e992e30432`,
main birleşimi `b858c4d18099c1820e5c8f137d5c9a84fc3adbfd`.
CI `42241675487`: Python 3.11/3.12/3.13 üzerinde 698 test başarılı.
İkinci yerel tam regresyon 696 test/122.782s; son iki sınır testi dahil
23 odaklı test başarılı. Daha önceki PR #33 de main CI ile doğrulandı.

Canlı kabul #8, run ID `42240561663`, 6 Kasım 18:19 (UTC+3) başarılı.
Kök ve parent `42223465006`, sequence 1. Eski 49 şirket paketi kullanılmadı.
100 metadata yeniden kullanıldı. 25 eski + 25 yeni yıllık belge = 50 belge.
48 şirkette 471 kabul edilmiş finansal değer, 346 aritmetik sonuç,
450 ertelenmiş dönemsel alan; 0 skor ve 0 tam MVP kabulü. 50 kapak kaydı
aktif adi hisse kabulü değildir. Bu dilimde 101 kamu GET çağrısı var.

ZIP CRC/GitHub SHA, manifestteki bütün dosya özetleri, beş SQLite integrity_check,
alan payload özetleri, ham kaynak gövdeleri, rapor manifestleri ve 249 kaynak
gözleminin taşınabilir paketi doğrulandı. #6'nın 162 kaynak gözlemi ve 182 kabul
edilmiş fact nesnesi #8'in birebir altkümesidir: önceki değer/kanıt kaybı yok.
Etkin kira yok. Ayrıntılı sayaç ve özetler: `docs/evidence/live-run8-audit.json`.

State artifact `13515721153`, evidence `13516376164`; 4 Şubat 2027'ye kadar
saklanıyor. Ayrıca kalıcı kopyalar:
state `libfile_7d675bb9b70881919a91ba9ba0c6221b`,
evidence `libfile_2f1fcb464bdc8191933f1463db3a2479`.
Bunlar artık #6'dan daha yeni kurtarma durumudur; sonraki başarılı koşu varsa
onun doğrulanmış artifact'i önceliklidir. Bu paketleri eski durumla ezme.

PR #34 birleşimi sonraki #9 koşusunu (`42242552149`) tetikledi; bu kayıtta
henüz tamamlanmış sayılmıyor. GitHub toplayıcı ve Work proje yönetimi zamanlaması
etkin. Eski başarısız sohbet görevi kapalı. Gelecek Work görevinin başarısı
henüz gözlenmedi. Saatlik Actions, tek concurrency grubu ve altı devam dilimi
sınırıyla çalışıyor; sınırda yönetim görevi teknik inceleme yapmalıdır.

Sonraki uygulanabilir görev: en yeni run sonucunu/artifact bütünlüğünü doğrula;
kalan 50 yıllık belge ile finansal alanları tamamla. Ardından mevcut canlı
adi hisse/liste doğrulaması, güncel/yıllık karşılaştırma ve değerleme/kaynak
mutabakatını aynı 100 adayla birleştir. Eksik/uygunsuz sektör kanıtı nedeniyle
skor kapısını gevşetme; MVP kabulü, backtest ve portföy işleri beklemede.

## 6 Kasım 2026 — PR #33 birleşimi, Work yönetimi ve yükleme kaybı koruması

PR #33 kaynak commit `d33bd7c7eb9427e4cfb4114a697a1b349f89ed68`,
main birleşimi `ed682cf0edd8417c4c095e7cd8d45ae0119f710c`.
Foundation tests `42240026401` Python 3.11/3.12/3.13 üzerinde 694 testle başarılı;
main CI `42240562113` de başarılı. Yerelde ilk tam regresyon 693 test/123.488s,
sonradan eklenen mühürleme tur testiyle odaklı 19 test başarılıydı. Yerel
kaynak ağacı GitHub ağacı `508f920a208c92abb5738c0fe58567e772670af7` ile eşleşti.

#6'nın ayrı kopyasında ağ katmanı çağrısı yasaklanarak gerçek yeniden başlatma
denendi: 100 metadata, 25 yeniden kullanılan belge, 182 değer ve 144 aritmetik
sonuç korundu; 0 HTTP, 0 yeni skor. Asıl durum dosyalarının SHA değerleri
sonrasında tekrar kontrol edildi; değişmedi. Kanıt: live-run6-resume-test.json.

PR canlı denemesi `42240026263` başarılı görünse de SEC önkoşulu sağlanmadığı
için koleksiyon atlandı; canlı ilerleme değildir. Ana dal gerçek devam koşusu
#8 `42240561663`, #6'yı indirdi ve dosya/SQLite/kira kontrolünü geçti; bu kayıt
yazılırken toplayıcı sürüyor. Bitiş sonucu henüz kabul edilmedi.

Ek hata düzeltmesi: son main koşusunda state artifact bulunmaması artık tek
başına eski duruma dönüş izni vermez. Bütün job denemelerinde koleksiyon
adımının skipped olduğu kanıtlanmalı; eksik job sayfası veya başlamış koleksiyon
varsa durulur. Böylece başarılı veri toplama sonrasındaki artifact yükleme
kaybı görünmez olmaz. Önkoşul erişim hatası nedeniyle hiç başlamayan koleksiyon
ise daha sonraki çalışmada aynı sağlam durumdan yeniden denenebilir.
Odaklı 22 test başarılı; yeni tam regresyon/PR CI kontrolü sürüyor.

Work proje yönetimi bu konuşmada saatlik etkin görev olarak kuruldu;
6 Kasım 19:15 Europe/Istanbul başlangıcı ayarlandı. İlk gelecekteki çalışması
henüz gözlenmedi. Eski başarısız görev kapalı tutuldu. Yönetim görevi çalışan
toplayıcıyı çoğaltmaz; en son artifact ve PR/CI durumundan sonraki somut MVP
görevini yürütür. GitHub veri toplayıcısının altı dilim sınırında teknik inceleme
yapar. Bu kayıt 24/7 kesintisiz model çalışması iddiası değildir.

## 6 Kasım 2026 — Run #6 bütünlük denetimi ve güvenli devam

Başlangıç main `fb0aa2d2830ec94dc46f0d35b1d4c3dabb8ed54d` (PR #32),
açık PR yok; Foundation tests `42045557265` başarılı. Canlı kabul #6 gerçek
run ID `42223465006`, başarılı. Önceki durum indirme adımı atlanmış;
49 şirketlik eski checkpoint bu çalışmanın başlangıcı değildir.

İki ZIP indirildi, CRC ve GitHub SHA-256 ile birebir doğrulandı:
- state artifact `13504628203`: `fb6acb6c3df1f51a5b2c28f258a6889e06637349073581277ac4150443551243`
- evidence artifact `13505520146`: `1bc4d9b9be755e919ee4e2e2d742f7328a027d46252fffc5c2dad9f827ca5dfe`

Beş SQLite integrity_check sonucu ok; etkin kira 0. 100 submissions,
25 yıllık belge, 250 alan denemesi, 162 ham yanıt/gözlem. Kaynak paketinin
bütün parça/yanıt özetleri ve rapor manifestleri doğrulandı. Rapor: 18 şirkette
182 kabul edilmiş finansal değer, 144 aritmetik sonuç, 675 ertelenmiş dönemsel
alan, 0 skor. 168 GET sayacı dahili yeniden denemeleri içermez. Aktif adi
hisse ve güncel MVP kabulü henüz yok. 25 kapak kaydı tek başına aktif adi
hisse kabulü değildir.

Asıl arşivler ayrıca kalıcı kurtarma kopyası olarak saklandı:
state `libfile_f12ec3dbec688191a48e562ea82cc5dc`,
evidence `libfile_ea7720adb2548191b7c3a4688c2f8dd9`.
Kod deposuna operasyonel veritabanı veya sağlayıcı önbelleği eklenmedi;
`docs/evidence/live-run6-checkpoint.json` yalnız dosya özetleri içerir.

Yeni devam aracı en son main üretim durumunu seçer; eski açık run ID,
bozuk/eksik dosya, yanlış kök, etkin kira ve incelenmemiş kurtarma paketiyle
başlamaz. PR durumları seçilmez. Her çıktı run/parent/root kimliği ve dosya
özetleriyle mühürlenir. Kesinti kiraları silinmeden korunur; sonraki çalışmada
süreleri dolmadan işlem yapılmaz. Mühürlenemeyen kayıt ayrı kurtarma artifact'ine
alınır ve otomatik eski duruma dönüş engellenir. Tek Actions concurrency grubu
korunur. Saat başından 17 dakika sonra en çok 25 belge/500 alanlık devam;
altı dilimden sonra veri çağrılarına ara verilerek teknik inceleme gerekir.
Yeni state/evidence artifact saklama süresi 90 gündür. Bu süre kalıcı depolama
garantisi değildir. Ana dala workflow değişikliği birleşince ilk dilim tetiklenir.

Eski proje müdürü görevi `6ae7781d799c8191a98d1442d0d6ec58` kapalı;
son çalışma `a66d6be3-ae30-8322-a7a7-999dbfc4d48c` failed olarak kayıtlıdır.
Aynı çalışmanın sonuç metni PR #32 birleşimini bildiriyor; iç hata/exception
verisi yok, kesin kapanma nedeni bilinmiyor. Bu görev veri toplayıcısı olarak
yeniden açılmadı; eski 49 şirket talimatı güncel devam kaynağı sayılmamalı.

Doğrulama: odaklı testler ve #6 gerçek durum denetimi başarılı. Tam regresyon
ve yeni PR CI sonucu aşağıdaki teslim kaydında güncellenecek. MVP tamamlanmadı.
Sonraki görev: birleşimden tetiklenen devam diliminde parent_run_id değerinin
42223465006 olduğunu, önceki kaynak kayıtlarının korunduğunu ve yeni belge/
finansal alan sayılarını doğrulamak; ardından adi hisse/karşılaştırma/değerleme
kabul zincirini tamamlamak. Backtest ve işlem otomasyonu açılmadı.

## 5 Kasım 2026 — SEC HTTP 403 erişim engeli doğrulaması

Github Actions 42043751407 koşusunda DNS, TCP ve TLS bağlantıları
data.sec.gov ve www.sec.gov için başarılıydı. SEC kimlik, submissions ve
Companyfacts çağrıları HTTP 403 access_denied döndürdü. Bu nedenle
GitHub yürütücüsünün sorunu DNS değil, SEC tarafındaki HTTP erişim
reddidir. SEC kimliği ve IP kaynağı gibi erişim şartları incelenmeli;
403'ü aşma amaçlı proxy veya hız artırımı yapılmamalıdır.

Bu geliştirme SEC preflight timeout değerini 5'ten 12 saniyeye,
istek bütçesini 8'den 16 saniyeye çıkarır, tek deneme sınırını korur.
Ayrı DNS/TCP/TLS tanısını 14 gün saklar. Manuel canlı koşuda gerçek
iletişim kimliği içeren SEC_USER_AGENT GitHub Actions secret'ı şarttır;
PR'da secret kullanılmaz. Secret'ın var olduğu veya geçerli kimlikle
403'ün düzeldiği henüz doğrulanmadı. Finansal kabul hâlâ beklemede.

## 5 Kasım 2026 — 49/100 devam checkpointi ve metadata istek bütçesi

Başlangıç main'i `c0f095b734cb21a6113055162dd9b3f8ff59967c` idi; açık PR
yoktu. PR #27'nin kaynak commit'i
`722acff19a5a01ef5279527b243cc04e7355b1a8`, birleşim commit'i başlangıç
main'idir. Aynı committe Foundation tests koşusu `42029487224`, canlı kabul
iş akışı koşusu `42029487222` başarılıydı. Canlı koşunun başarılı olması
finansal alan veya MVP kabulü anlamına gelmez.

24/100 Library checkpointi SHA-256
`6fb06cfddbf11a78313f571d388a8efb112692f54090b5a7cfbd65b6e9671882`
ile doğrulanıp geri yüklendi. Etkin süreç yoktu ve eski kira süresi dolmuştu.
Metadata aşamasının kendi iş bütçesi olmadığı, kesinti halinde 15 dakikalık
kira bırakabildiği saptandı. Commit
`44f1f58985572badcb56dbfa8932bb2051dd019b` ile `mvp-run` komutuna
`--max-new-metadata` eklendi. Bütçe, önbellek isabetlerini değil gerçek kamu
metadata isteklerini sayar; sınırda kısmi metadata ile ilerleme dosyasını
yazar, belge/finansal alan/rapor aşamasına geçmez ve kirayı serbest bırakır.
Sonraki çalışma aynı durum dizininden önbelleği kullanarak devam eder.

Odaklı testler 19/19, tam yerel regresyon Python 3.12.14 üzerinde 675/675
başarılıdır (`369.641s`). PR #28
https://github.com/fatalvayn-dot/us-equity-research/pull/28 adresinde açıldı.
Nihai kaynak commit `2ebf20efd7eeceab5f84375e3e1546023eb38b4a` için Foundation
tests koşusu `42043509492`, Python 3.11, 3.12 ve 3.13 işlerinde başarılıdır.
PR, `1eb40117854b9c710c842ff0ad03d7c7bc6262c0` commit'iyle main'e
birleştirildi.

Geri yüklenen durumdan tam 25 yeni SEC metadata isteği yapıldı. Toplam 49/100
aday işlendi: 47 kayıt `metadata_available_legal_type_pending`, UNH
(`0000731766`) ve CRWD (`0001535527`) zaman aşımıdır. Bu dilimde 23 yeni
geçerli metadata kaydı oluştu. SQLite sayımları: 47 submissions, 47 ham yanıt
gözlemi, 0 finansal alan ve 0 etkin kira. Adi hisse onayı 0, skor 0 ve canlı
MVP kabulü false değerindedir.

İlk checkpoint yükleme girişimi kesik dosya üretti ve kabul edilmedi. Aynı
Library dosyasının sürüm 3 içeriği temiz arşiv olarak yeniden yüklendi,
yeniden indirildi ve SHA-256
`d97d2128a22c71bf2b2b1a3458b3064411d3edd51c960eae70a7b552c3f3b9a3`
ile doğrulandı. Arşivde 49 işlenmiş aday, 47 submissions, 47 ham yanıt,
0 finansal alan ve 0 etkin kira vardır. Library kimliği
`libfile_b865a66575348191bc9fdd1255e20c20` olarak korunmuştur.

Sonraki tek görev: aynı doğrulanmış checkpointten en fazla 25 yeni metadata
isteğiyle devam etmek; 100 aday tamamlanmadan belge ve finansal alan aşamasını
tamamlanmış saymamak.

## 5 Kasım 2026 — Otomasyon ve kesintili kaynak teşhisi (PR incelemesinde)

Yönetim denetimi: Tek merkez görev saatlik zamanlı olmasına rağmen son koşu
`failed` kaydedilmiş ve görev kapalıydı. Kesin çalışma hatası bu kayıttan
çıkarılamıyor; saatlik otomasyonun sürekli bir sunucu işlemi olmadığı teyit
edildi. Görev yeniden açıldı ve çalışma talimatı her oturumda tek sınırlı
değişiklik, kalıcı checkpoint, kilit denetimi ve kanıt raporu üzerine
daraltıldı. Bu değişiklik otomasyonun sonraki koşusunun başarılı olduğunu
tek başına kanıtlamaz.

Veri erişim engeli: GitHub Actions 42002017777 koşusunda yalnız 3/6
kaynak erişilebildi; kaynak tanısı SEC uçlarını ayrı gösteriyor. Mevcut
`live-acceptance.yml`, SEC kimlik dizini, submissions ve companyfacts
üçünün eşzamanlı erişimini tüm veri toplamanın ön şartı yapıyordu.
Oysa ilk metadata aşaması submissions yanıtıyla kısmen ilerleyebilir.
Yeni dar kapı yalnız `sec_submissions` erişimini önkoşul yapıyor;
diğer kaynakların yokluğunu tanıda koruyor. Finansal doğrulama,
adi hisse sınıfı ve toplam MVP kabulü için hiçbir kapı kaldırılmadı.
SEC submissions da erişilemezse işlem yine güvenli biçimde başlatılmaz.

Bu dalda değişenler: canlı kabul Actions kapısı ve ilgili sözleşme testi.
Yerel regresyon ve GitHub CI sonucu henüz doğrulanmadı; PR birleşimi
başarılı CI sonrasına bırakılacak. 24/100 son kalıcı metadata sayımıdır;
yeni doğrulanmış finansal alan ve skor hâlâ sıfırdır.

Sonraki görev: PR testlerinin sonucunu incelemek; ardından erişilebilir
SEC submissions ortamında kayıtlı 24/100 checkpointinden devam etmek,
üstveri, finansal alan ve skor sayılarını ayrı kaydetmek.

## 5 Kasım 2026 — Canlı kabul iş akışı birleşimi ve ilk devam kontrol noktası

PR #24 main'e birleştirildi:
https://github.com/fatalvayn-dot/us-equity-research/pull/24
Kaynak commit `af45bde650f1b47ae622dc3ac5a98429bb236f11`, birleşim commit'i
`7ec7bb09ad09c805f7b87ce0979e9b7e9bb323b5` değerindedir. Aynı işi yapan
taslak PR #23 ve yinelenen PR #25 kapatıldı; eski `radar-agent` deposuna
dokunulmadı.

Foundation tests koşusu `42002017637`, Python 3.11, 3.12 ve 3.13 işlerinde
başarılıdır. Kesin kaynak committeki canlı kabul koşusu `42002017777` de
başarılı tamamlandı; GitHub yürütücüsü 3/6 kaynak grubundan yanıt aldı. Üç
zorunlu SEC kaynağı birlikte erişilebilir olmadığı için finansal toplama
başlatılmadı. Erişim kanıtı 14 gün saklanan `live-source-preflight` artifact'i
`13403240759` içindedir. Bu koşu şirket finansallarını doğrulamadı.

Yerel devam çalışması aynı 100 adayı ve yeni bir durum dizinini kullandı. 24
şirket için güncel SEC submissions yanıtı ile yıllık bildirim üstverisi
kaydedildi; tamamı `metadata_available_legal_type_pending` durumundadır.
Finansal belge ve alan aşamasına geçilmeden işlem kesildi: 24/100 şirket
üstverisi, 24 ham yanıt gözlemi, 0 finansal alan ve 0 puan. Tamamlanmış
`report.json` bulunmadığından taşınabilir kanıt dışa aktarımı açık hata ile
reddedildi; bu kısmi durum canlı kabul sayılmadı.

Yerel birleşik ağaçta iş akışı sözleşme testleri 4/4 ve tam regresyon 674/674
başarılıdır (Python 3.12.14). İlk tam regresyon çağrısı `PYTHONPATH` olmadan
51 içe aktarma hatası verdi; doğru ortamla tekrarlandı ve geçti.

Sonraki tek görev: etkin süreç bulunmadığı ve kayıtlı kira süresi dolduğu
doğrulandıktan sonra `data/live-acceptance-20261105` durum dizininden aynı
komutla devam ederek 100 şirket üstverisini tamamlamak; ardından yıllık belge
ve finansal alan aşamasının sonuçlarını ayrı sayımlarla kaydetmektir.

## 5 Kasım 2026 — GitHub Actions üzerinde devam ettirilebilir canlı toplama

Başlangıç main: `d99cf7967db61fcdb1a2860285a4a512cf17e754` (PR #22).
Açık PR yoktu. PR #22 kaynak commitinin Foundation tests koşusu
`41975883291` başarılıydı.

Mogadişu saatiyle 12:21'de altı kamu kaynağından ikisi yanıt verdi.
SEC kimlik dizini ile Nasdaq’ın kendi liste dosyası erişilebilirdi. SEC
bildirimleri, Companyfacts, Yahoo fiyatı ve Nasdaq’ın diğer borsalar listesi
zaman aşımına uğradı. Kanıt: `docs/evidence/live-source-preflight-2026-11-05-1221.json`.
Bu yoklama şirketlerin finansal verisini doğrulamadı.

Yeni iş akışı erişim kanıtını ayrı saklar. Üç SEC adresi erişilebilir olduğunda
aynı depodan açılan ilgili PR'da 100 adayın bildirim üstverisi ile en fazla 5 yeni
yıllık belge ve 30 finansal alan denenir. Elle başlatılan çalışmada belge ve
alan bütçesi seçilir. Önceki durum paketi verilirse mevcut kontrol noktaları
kullanılır. Veri toplama ve kanıt aktarımı iş akışında ayrı adımlardır.

Güncel 100 şirket kabulü bekliyor. Mali veri toplamasının ardından güncel
liste/adi hisse teyidi, karşılaştırma, piyasa verisi ve puanlama da doğrulanmalı.

## 5 Kasım 2026 — Canlı kabul öncesi kaynak erişimi

Başlangıç main: `3226b2b3cf8b391ef09469070193123b31321292` (PR #21).
Açık PR yoktu. Ana dal CI çalışması 41963433843 başarılıydı.
`feat/live-source-preflight` dalında canlı kabul için gerekli kamu adreslerini
mevcut HTTP istemcisiyle yoklayan `scripts/check_live_sources.py` eklendi.
Yanıt alınırsa zaman, uzunluk ve SHA-256 kaydedilir. Bu araç içerik doğrulaması
yapmaz. Hatalarda istemcinin sınıflandırmasını ve varsa HTTP kodunu kaydeder.
Bir adres yanıt vermezse süreç 1 çıkış kodu döndürür ve raporu saklar.

Mogadişu saatiyle 08:42'de SEC kimlik, SEC bildirim, SEC Companyfacts, Yahoo
fiyat ve iki Nasdaq Trader liste kaynağı yoklandı. İki liste için ikinci resmi
adres de denendi. Sekiz deneme zaman aşımına uğradı. Bu oturumda erişilen
kaynak 0/6, canlı verisi doğrulanan şirket 0/100 ve kabul durumu beklemede.
Kanıt: `docs/evidence/live-source-preflight-2026-11-05.json`.
SEC HTTP istemcisi, Nasdaq, fiyat ve MVP kapsamındaki 83 yerel test geçti.

Erişimi olan çalışma ortamında aşağıdaki komutla yeniden ölç:

```sh
PYTHONPATH=src python scripts/check_live_sources.py \
  --user-agent "$SEC_USER_AGENT" --output data/live-preflight.json
```

Ardından `docs/evidence/common100/candidates.json` ile README'deki canlı
`mvp-run` komutunu yeni durum dizininde çalıştır. Kesinti olursa aynı durum
dizininden devam et. Güncel liste, karşılaştırma ve değerleme kanıtlarını ayrı
aşamalarda tamamla. PR #21'in 18 puanlı, 82 puansız raporu tarihli prototip
olarak kalır.

## 5 Kasım 2026 — Özgün SEC bilanço denklemiyle yükümlülük doğrulaması

Dal: `feat/liabilities-equation-proof`; başlangıç main
`37e41efe5d5e5af1a16f9d0dd3b3c8c8d2adc7cc` (PR #20 birleşimi). Başlangıçta
açık PR yoktu; Actions `41930220540` Python 3.11/3.12/3.13 üzerinde 666 testle
başarılıydı. AGENTS, proje özeti ve önceki durum okundu. Türkçe rapor sistemi
yeniden yazılmadı; eski radar-agent deposuna dokunulmadı.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/21
Kaynak commit: https://github.com/fatalvayn-dot/us-equity-research/commit/8956660acb39e3188721aa58ef144f89bc36f12b
Kaynak ağacı `45900b14bed3d867538a5795c631b6931c7d5b8d`, 670 testin geçtiği
yerel ağacın birebir aynısıdır. Kaynak CI:
https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41962692911 —
Python 3.11, 3.12 ve 3.13 üzerinde 670 test ile CLI durum kontrolü başarılı.

v0.35.0, SEC Companyfacts içinde literal `us-gaap:Liabilities` bulunmayan beş
desteklenen şirket için özgün yıllık iXBRL bildiriminden dar bir bilanço denklemi
kanıtı üretir. CIK, dönem, USD, boyutsuz olgu, toplam bilanço eşitliği ve özkaynak
kapsamı tam eşleşmelidir. Geçici veya itfa edilebilir özkaynak, açıklanamayan
kontrol gücü olmayan pay, ayrı kapsam ya da negatif sonuç kanıtı reddeder. Bu yol
yalnız literal olgu temiz biçimde yoksa çalışır; ilk geçerli kaynak seçimini
değiştirmez ve otomatik muhasebe ikamesi sayılmaz.

Kayıtlı özgün bildirim mutabakatı: AMD 13.927.000.000 USD, ADI 14.176.957.000
USD, CDNS 4.678.967.000 USD, ADSK 9.422.000.000 USD ve INTC 85.069.000.000 USD.
INTC toplam özkaynağı ayrıca 114.281.000.000 USD adi özkaynak ile
12.079.000.000 USD kontrol gücü olmayan payın toplamı olarak doğrulandı. Beş
seçilmiş Nasdaq değeri SEC denklemiyle tam eşleşti; reddedilen şirket yoktu.
Kanıt: `docs/evidence/liability-equation5` ve
`tests/fixtures/liability-equation5-sources` (manifest SHA-256
`4f776e90ae382c4e6f3075f0541fb149f7fdf344303c38438d20b5602dd7812e`).

Tarihli 3 Kasım prototipi aynı kesim anında 18 puanlı, 82 puansız ve dört zorunlu
incelemeli sonuç verecek şekilde yeniden üretildi. Beş yeni puan ADI 74, AMD 67,
CDNS 65,5, ADSK 57 ve INTC 20,5'tir. Puanların tamamındaki 180 yıllık finansal
işlenen özgün bildirimle eşleşti. JSON, Markdown ve HTML geçici klasörde bayt bayt
aynı üretildi; JSON SHA-256 değeri
`abd2b819069ccf55544eefa820acb8221634e2dcd64e67f90110ce02225d6983`.
Bu çalışma sıfır yeni HTTP isteği yaptı; 2–3 Kasım kayıtlarını kullanır ve güncel
100 şirket kabulü değildir.

İlk odaklı test çağrısı test modülü yolunu içermediği için içe aktarma aşamasında
durdu; `PYTHONPATH=src:tests` ile düzeltildi. Sonraki rapor denemesinde yinelenen
`raw_sha256` anahtarı, HTML sunumunda doğrudan doğrulamaya özgü alan beklentisi ve
tekrar üretim çıktısında datetime serileştirmesi ayrı ayrı görüldü ve giderildi.
İlk 41 odaklı testte eski 87 puansız kart beklentisinin tek satırı kaldı; 18/82
sözleşmesine güncellendi. Son odaklı koşu 41/41 (38,365 saniye), tam yerel
regresyon 670/670 geçti (295,268 saniye, Python 3.12.14). CLI durum kontrolü ve
`git diff --check` başarılı. Kaynak commitin üç sürümlü uzak CI'ı başarılıdır;
bu durum kaydını içeren son commit de birleşmeden önce ayrıca doğrulanacaktır.

Kalan engel: PLTR için doğrulanmış güncel adi hisse adedi yok; ON girdisi geçersiz.
Bu iki durum puansız kalmalı. Sonraki tek görev, yeni bir durum klasörü ve çalışmanın
yapıldığı zamana ait kaynaklarla devam ettirilebilir 100 şirket uçtan uca kabulünü
çalıştırmak; başarı, eksik ve hata sayılarını eski kayıtlarla karıştırmadan kaydetmek.

## 5 Kasım 2026 — Ek tercihli sembolleri olan adi hisselerin kesin sınıf doğrulaması

Dal: feat/share-class-corroboration; başlangıç main
48ae648975d1ca362ff9d331a82625bfea4ebefd (PR #19). AGENTS, proje özeti,
durum, uzak main, açık PR ve Actions incelendi. Açık/çakışan PR yoktu; PR #19
Türkçe raporları tamamlamış ve 662 testli CI ile birleşmişti. Türkçeleştirme
yeniden yapılmadı. Eski radar-agent deposuna dokunulmadı.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/20
Kaynak commit: https://github.com/fatalvayn-dot/us-equity-research/commit/90d3426ac0b864be6767ecc135096ace153cef59
Kaynak ağacı 18abf252413da6cb89d34e7926c91359347601c7, 666 testin geçtiği
yerel 9d5fa46 ağacıyla birebir eşittir. Kaynak CI:
https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41929668290 —
Python 3.11/103.164s, 3.12/147.351s ve 3.13/142.878s üzerinde 666 test ve
CLI durum kontrolü başarılı. Son belge commitinin CI sonucu ayrıca kontrol edilecek.

v0.34.0, SEC submissions içinde adi hisse sembolünün yanında tercihli veya başka
adi hisse dışı sembol bulunmasını otomatik sembol uyuşmazlığı saymaz. İstenen
sembol özgün dönemsel bildirim kapağında açıkça adi hisse olmalı; diğer her sembol
aynı kapakta tercihli/depositary/borç benzeri adi hisse dışı menkul olarak kesin
eşleşmelidir. İkinci bir adi hisse, bilinmeyen başlık, eksik kapak eşlemesi veya
birden çok olası eşleşme reddedilir. Sembol noktalaması dönüştürülmez. SEC
submissions ile kapak farklı yazım kullanıyorsa yalnız tek eşleşmemiş adi hisse
dışı çift kabul edilir ve iki özgün sembol ayrı ayrı kanıtta tutulur.

Gerçek sınırlı doğrulama ORCL ve MCHP için 11 yeni kamu GET isteği yaptı:
www.sec.gov 3, data.sec.gov 4, Yahoo 4. İki kesin CIK, iki fiyat ve iki yıllık
fiyat geçmişi geçerliydi. İlk koşuda MCHP geçti; ORCL, submissions `ORCL-PD`
ile kapak `ORCL PRD` yazımı farklı olduğu için geçmedi. Dar ve denetlenebilir
kapak kuralından sonra aynı 11 ham yanıtla sıfır GET tekrarında iki adi hisse
sınıfı da doğrulandı. MCHP ek `MCHPP` depositary/preferred sembolü kapakta birebir;
ORCL iki özgün etiketi ve tek-eşleşme gerekçesini saklar. Ham kaynak aralığı
2026-11-04T22:44:05.147133+00:00–22:44:41.798655+00:00; başlık/kimlik bilgisi
yok, 11 gözlemli sıkıştırılmış kaynak SHA-256 değeri
0e581a6cce000afd65b851fb859552629796a96ef3d5fdfa7b60cc9ab68ffd3b.
Kanıt: docs/evidence/share-class2 ve tests/fixtures/share-class2-sources.

Odaklı 72 birim/entegrasyon/kayıtlı-veri testi geçti (27.986s). Eski tarihli
7 şirket kanıtı değiştirilmedi; yeni kural altında ORCL, özgün kapak yanıtı yoksa
`pending_source_collection` kalır. Tek sembollü eski 13 puanın JSON çıktısı
birebir korunur. İlk tam regresyonda 666 testten 665'i geçti; ortak örnek çıktısına
iç doğrulama için eklenen `listed_security` alanı eski kayıtlı JSON sözleşmesini
değiştirmişti. Alan yalnız yeni doğrulayıcı açıkça istediğinde üretilecek şekilde
daraltıldı; finansal sayı veya sınıf sonucu değişmedi. Son tam yerel regresyon
666/666 geçti (133.482s, Python 3.12.14); CLI ve `git diff --check` ayrıca
başarılı. Kaynak commitin uzak CI'ı başarılı; bu durum kaydını içeren son commitin
CI'ı birleşmeden önce ayrıca çalıştırılacak.
Bu iki şirketlik doğrulama tam 100 şirket kabulü veya yatırım onayı değildir.

Kalan engel: PLTR için doğrulanmış güncel adi hisse adedi yok; ON girdisi geçersiz.
Beş desteklenen adayın literal Liabilities bağımsız teyidi eksik. Sonraki tek görev,
özgün güncel bildirimlerde toplam yükümlülüğü oluşturan kalemleri kavramsal ve
aritmetik olarak ayrı bir kanıt politikasıyla doğrulamak; güvenli değilse adayları
puansız bırakmak. Ardından güncel, devam ettirilebilir 100 şirket kabulü çalıştırılacak.

## 5 Kasım 2026 — Türkçe radar ve raporlar

Dal: feat/turkish-reports; başlangıç main 2136438acb64c2e49319006a239a78fb1c3ef53d
(PR #18). AGENTS, proje özeti ve önceki durum okundu. Başlangıçta açık PR yoktu;
main üzerindeki son Foundation tests çalışması 41824775204 başarılıydı.
Kullanıcının Türkçe dil kararı AGENTS ve PROJECT_BRIEF içine kaydedildi.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/19
Kaynak commit: https://github.com/fatalvayn-dot/us-equity-research/commit/0de9fd773a89fa00cae8161d5f6a999b56fa7380
Uzak e5c38077ea07c1ef3dbb8a04c72d98a6812f6c92 ağacı, 662 testin geçtiği yerel
a81d1b5 ağacıyla birebir eşittir. Son belge commitinin CI sonucu birleşmeden önce
kontrol edilecek; bu kayıt tek başına uzak CI başarısı iddiası değildir.
Eski radar-agent deposuna dokunulmadı.

Radar ve finansal HTML ekranları ile araştırma, finansal, fiyat, yıllık karşılaştırma,
değerleme ve karma tarihli finansal raporların Markdown çıktıları Türkçeleştirildi.
Bileşen, model, durum, eksik veri ve kaynak hatası açıklamaları ortak sözlükten gelir.
Bilinmeyen tanılar özgün koduyla görünür; başarıya dönüştürülmez. Filtre değerleri ve
JSON sözleşmesi özgün kalır. Finansal değerlendirme, puan modeli, ilk geçerli kaynak
sırası, dönem/para birimi kuralları ve kabul kapıları değiştirilmedi.

Türkçe kayıtlı çıktılar: docs/evidence/turkish-reports/. Tekrar üretim:
PYTHONPATH=src python scripts/export_turkish_reports.py
Bu komut ağ isteği yapmaz; özgün tarihli JSON raporlarını yeniden görüntüler.
Önceki İngilizce raporlar ve özetleri tarihli kanıt olarak korunmuştur. Yedi yeni
HTML/Markdown çıktısının ve beş girdi dosyasının SHA-256 özeti manifestte yer alır.

Kontrol: tam kaynak paketinden build_current_scores ile aynı kesim zamanında yeniden
üretilen JSON, önceki current-score100 JSON kaydıyla birebir eşittir. 100 aday,
13 puanlı, 87 puansız ve dört kritik inceleme değişmedi; kaynak tarihleri korunmuştur.
Yeni canlı istek: 0. Bu çalışma güncel 100 şirket kabulü veya yatırım onayı değildir.

Hata ve düzeltmeler: ilk 658 testlik koşuda dört sunum testi eski İngilizce metni
ve eski HTML görünümünü beklediği için başarısız oldu; finansal sayılar değişmedi.
Dil beklentileri güncellendi; eski HTML kanıtının manifest doğrulaması korundu.
662 testlik sonraki koşuda 661 test geçti; fiyat raporunda kalan bir İngilizce
metin beklentisi düzeltildi.
İncelemede data-gate niteliğinin çevirisinin filtreyi bozabileceği görüldü; makine
kodu korundu ve buna özel kontrol eklendi. Türkçe dışa aktarma ilk denemede yanlış
.json yolu ve fiyat raporunun farklı tarih anahtarı nedeniyle durdu; özgün .json.gz
ve generated_at sözleşmeleri kullanılarak düzeltildi. Kaynak dosyalar değişmedi.
İlk git push otomatik onay incelemesinde reddedildi. Önceki açık GitHub geliştirme
ve PR yetkisi proje kaynaklarından doğrulandı; değişen 31 dosyada gizli bilgi
örüntüsü bulunmadı. Doğrulama sonrası normal gönderim, komut satırında GitHub
kimlik doğrulaması olmadığı için başarısız oldu. Mevcut GitHub bağlantısıyla aynı
kaynak ağacı ayrı dala aktarıldı; yeni hesap erişimi istenmedi.

Doğrulama: dört yeni Türkçe görünüm/sözlük testi ve 30 fiyat testi başarılı.
Son tam yerel regresyon: 662/662, 131.683 saniye, Python 3.12.14. CLI status
ve git diff --check başarılı. Sekiz Türkçe çıktı/manifest dosyası yeniden
üretimde birebir aynı; beş girdi ve yedi çıktı özeti doğrulandı. Uzak CI bu PR
açıldıktan sonra, birleşmeden önce tam commit üzerinde kontrol edilecek.

Devam düzeni: mevcut US Equity Research – Tek Merkez saatlik görevi
başlangıç kontrolünde duraklatılmış bulundu. Kullanıcının devam talimatına göre
Türkçe dil kuralı eklenecek ve bu PR tamamlandıktan sonra mevcut sıklıkla yeniden
etkinleştirilecek. Eski radar ve sanal portföy görevleri açılmayacak.

Sonraki görev değişmedi: yükümlülük ve hisse sınıfı doğrulama açıklarını özgün güncel
bildirimlerle çöz; ardından tam, güncel ve devam ettirilebilir 100 şirket kabulünü
çalıştır. Kapsam genişletme, geçmiş performans iddiası veya sanal portföy açma yok.

## 2026-11-03 — Current-market 22-candidate collection and 13-score common100 prototype

Branch feat/current-score-cohort from main 8060ed36dbb6d9de7844e1c75402a8d45df9650b
(PR #17). Read AGENTS, PROJECT_BRIEF, development status; checked remote main,
open PRs and Actions. No conflicting open PR, main matched, final PR #17 CI
41579639000 passed 646 tests on three versions. Legacy repository untouched;
pre-existing unrelated temporary source files preserved and excluded.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/18
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/97c329d6812c527cfd8c09540428c484dbc92589
Source tree 328f27c7af666d922f6e8f6380f15cb0243020f7 equals local a57142e;
all 59 uploaded Git blobs independently matched before branch publication.
Code/data review: PR comment 6596469421. Source CI:
https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41585839972 —
658 tests and CLI status passed on Python 3.11/131.653s, 3.12/112.885s and
3.13/142.644s. Machine-readable evidence: docs/evidence/current-score-actions.json.

v0.33.0 adds immutable score-input provenance: canonical digests, original batch
generation dates, selected-source counts and observed-time ranges, plus missing/
additional comparison identities. Future/naive batch dates or future selected
observations cannot score. Caller freshness/approval flags are not adopted.
HTML/Markdown visibly distinguish retained financials from refreshed market data;
no report generation is presented as a full-100 financial refresh. A fixed,
sanitized validation-stage code identifies the exact rejected financial operand.
No numeric point bands, sector whitelist, source priority or model gates relaxed.
A generic script builds portable gzip JSON/Markdown/HTML plus checksum manifest,
with explicit cutoff and source/output isolation; no network during report build.

Real bounded collection on the 22 input-ready common100 candidates: 103 public
GET invocations (www.sec.gov19, data.sec.gov42, Yahoo42; internal retries excluded).
22 exact SEC identities and valid prices, 20 histories, 18 original-share class
reconciliations. PLTR lacks required disclosed shares; ORCL and MCHP fail exact
ticker/class matching; ON has invalid share inputs. PLTR/ON histories remained
unstarted, not falsely attempted. Warm cache-only repeat: zero GETs and identical
accepted share/price/history values, original dates and evidence. Raw bundle:
tests/fixtures/valuation22-sources (103 observations, 33 parts, 16,801,866 compressed
bytes). No operational SQLite, credentials or request headers published.

Score report cutoff 2026-11-03T05:36:21.308165+00:00: exact common100 rows,
13 scored research hypotheses / 87 unscored / 4 critical mandatory reviews.
13 scores: MU87, INTU78, MPWR78, SWKS68, MSFT66.5, CRM66, MRVL64.5, TXN63,
NOW62, AMAT59.5, TYL55.5, AAPL53, SNPS53. These are dated model hypotheses,
not investment approval or return promises. Five additional candidates (AMD,
INTC, ADI, CDNS, ADSK) fail current SEC confirmation of literal Liabilities and
stay unscored. No alias/equation/source replacement introduced to manufacture
those scores. Diagnostic replay found the literal Liabilities concept absent in
all five current companyfacts snapshots; this is missing independent confirmation,
not evidence that Nasdaq's selected values are wrong. Recorded annual documents
also lack an accepted exact value (four concept_not_disclosed, INTC period_or_scope_mismatch).
These source facts are preserved in the PR follow-up; no new request for diagnosis. Other unqueried valuation sources remain missing/unstarted.

All 130 operands for the 13 scored companies (nine current financial fields plus
prior contract revenue each) match original annual iXBRL exact CIK/period/USD/
concept contexts, using original source bodies. No new HTTP for reconciliation.
Fresh SEC companyfacts independently confirms those values during score build.
Original annual check details: current-score100/original-annual-checks.json.
Retained financial batch remains 988 original observations; comparison remains
534 per side / 514 growth results. This run refreshes 22 market/share inputs,
not all 100 financial histories. Report JSON/HTML/Markdown, original checks and
reproduction proof: docs/evidence/current-score100/. Collection/resume evidence:
docs/evidence/valuation22/. Old pilot scores and all earlier evidence preserved.

Validation: 24 focused scoring/provenance tests passed (0.265s), 10 focused
provenance/export tests passed after final display update (0.207s), actual 100-row
13-score raw replay plus cold/warm integration tests passed (15.999s). Fixed-cutoff
CLI reproduced JSON/Markdown/HTML byte for byte; final display builder rerun also
reproduced exactly. Full local regression 658/658 passed (127.197s, Python 3.12.14), with final
rejected-stage display changes additionally checked by the focused 10-test run.
The source commit CI passed; a final exact-head CI remains required after the
output-safety follow-up. Concurrent local timings are not benchmarks. These are
offline/recorded tests and Actions, not a fresh live 100-company acceptance.

Failures/corrections: first 653-test full run had 652 pass / one old report golden
comparison failure because additive provenance was new. Updated the legacy test
to separately assert the new audit and still compare EVERY old score/evidence field
unchanged; targeted replay passed. Subsequent 655-test full run passed (106.696s).
No observed old numeric score change. New 658-test regression includes two real-
collection tests and one safe rejected-stage test. No provider access bypass or
rate/quota override used; no fake missing-data zeros or unsupported-sector points.
The final follow-up atomically replaces report.json.gz and refuses to follow an
existing output symlink into retained raw evidence. Its focused two-test regression
passed locally (0.360s); the complete follow-up regression passed 658/658
(217.081s, Python 3.12.14). The exact follow-up head still requires full Actions.

Remaining/next concrete task: resolve literal liabilities confirmation gaps and
unsupported share disclosures using exact original current filings with a separately
validated adapter; preserve class ambiguity exclusions. Run a fresh, resumable
end-to-end 100-company acceptance across scope/financial/current market inputs,
with full missing/unattempted/error accounting and exact CI. Current prototype is
usable as a dated research report but full MVP acceptance remains unverified.
Do not expand scope or activate portfolios before acceptance and user usefulness
assessment. No user action required.

## 2026-11-03 — Exact common100 comparative inputs (v0.32.0)

Branch feat/common-annual-comparisons from main a7dc5accf719fdad405c70c1b783fc3c3090c301
(PR #16). Inspected AGENTS, PROJECT_BRIEF, status, remote main/development refs,
open PRs and Actions. Main matched, no open/conflicting PR, previous exact-head
CI 41577426677 successful. Legacy repository untouched; unrelated temporary
source-part files preserved and excluded.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/17
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/c70fd5c89d6ba80da4851c08c88ec027cc296927
Verified source tree a83e66ad3e57f8918d49a698782d5c5a23955b5d equals local c6a5dda;
all 19 uploaded blobs independently matched their committed Git SHAs.
Source CI: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41579347214
All 646 tests and CLI status passed: Python 3.11/65.153s, 3.12/106.344s,
3.13/66.190s. Code/data review recorded in PR comment 6595624934.
Final documentation-head CI is checked before merge; no local/CI/live conflation.

Added candidate-driven comparative_replay and a bounded-scope offline script
accepting multiple original document cohorts and hash-validated public bundles.
Uses explicit aware as-of, exact symbol/CIK joins, exact document URL/hash/time,
latest available-at-cutoff companyfacts observations and existing strict annual
planner. No fiscal calendar guesses, tag aliases, source date rewrites or network
transport. Conflicting same-URL/timestamp bytes and overlapping document issuers
reject. Future observations cannot supply current operands. Source providers
retain Yahoo->SEC->Nasdaq->Finnhub first-valid behavior; later providers not
queried after SEC success. No environment credential access. Recorded replay
age is explicitly unrestricted inside this replay only; live six-hour policies
remain unchanged. Source/query dates and all arithmetic operands remain visible.

Exact new common100 plan: 100 identities retained on both sides, 96 ready annual
pairs; 534 current + 534 prior accepted values. 514 literal growth calculations,
20 nonpositive bases with unavailable growth ratio. GEV/SNDK/BLK fail original
annual-period verification; RY lacks a literal supported US-GAAP comparable pair.
All four stay visible, with no fabricated values/scores. New 17 issuers contribute
101 accepted values per side; 202/202 paired values matched exact original annual
iXBRL CIK/period/USD/concept contexts. All checks and original URLs/hashes/dates
are retained. This reconciles recorded public bodies; zero new HTTP requests,
not fresh live or historical-vintage acceptance. No new financial-model, common-
share or investment approval. No scores/ranks from this work. Old pilots preserved.

Artifacts: docs/evidence/common-comparative100/ (current/prior batches/plans,
report, explicit unresolved candidates, audit, original checks and reproduction
proof). Repeated fixed-cutoff CLI produced byte-identical numerical/audit outputs.
All 202 original-value checks were separately rerun with byte-identical reconciliation
JSON; every manifest input/output checksum passed. README provides exact rerun command. They feed existing comparison/score
interfaces without replacing main financial observations or weakening model gates.

Tests: 14 focused tests passed (2.205s); full local 646/646 passed (98.747s,
Python 3.12.14). Covers wrong identity/currency, missing/conflicting raw references,
future observations, exact date/hash selection, stale recorded replay labeling,
empty/unresolved candidates, no network, ordered source stop, deterministic
synthetic rerun and source/output isolation. Actual ADBE/INTU/TYL annual bodies
reproduce 36 paired operands; full 100 artifact reproduces all 514 calculations.
Local tests are not Actions or live acceptance. Exact-head CI checked before merge.

Failures/corrections: initial replay incorrectly let live BatchRunner six-hour
freshness mark 433 old retained pairs stale, leaving 101 per side. Explicit
replay-only age policy corrected this; no live TTL relaxed or observation time
changed. An inspection command tried to read the still-uncreated output folder;
it was corrected after the collection finished. No source or user file removed.
First collection/warm behavior here is offline only, never counted as new live work.

Remaining blocker: latest sufficient financial operands, independently confirmed
critical facts, refreshed share counts/quotes/history and full current scored
100-company acceptance/CI are still required. Next concrete code task: refresh
valuation sources for supported-model candidates in the exact common100 plan,
join these current/prior batches, reconcile critical annual operands, produce
explained research scores and an explicit end-to-end acceptance report. Keep
special-sector/unknown and incomplete scores withheld. MVP remains unaccepted.

## 2026-11-03 — New 17-company financial collection and mixed 100-cohort continuation

PR: https://github.com/fatalvayn-dot/us-equity-research/pull/16
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/3ff708b1dffe97d338d7f239d2ebea617f1602ad
Source tree de3be0af1f6ee68869da8d0b519c2383311a00ce matches local 6a4350c;
each uploaded Git blob SHA independently matched before branch publication.
Source CI: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41576906725
631 tests and CLI status passed: Python 3.11/109.290s, 3.12/124.608s,
3.13/111.637s. Manual review additionally required cached responses to pass
transport origin/credential validation and original maximum response-byte bounds.
These checks now apply before any cached body can be returned; oversized cached
metadata remains invalid_data with zero GETs and zero accepted facts. One added
regression raises final suite size to 632; final local 632/632 passed
(93.212s, Python 3.12.14), and exact final-head CI is checked before merge. No copied secret, header or operational database in published evidence.

Branch feat/common-financial-cohort from main
1610fdeccb928d2dee15d9e77819c4810e73c59b (PR #15). Read main/open PRs/Actions,
AGENTS, PROJECT_BRIEF and status; no open/conflicting PR at start, prior exact
Actions 41566957370 passed 614 tests on all three supported Python versions.
Legacy untouched. Existing unrelated temporary source-part files preserved.

v0.31.0: mvp-run accepts public raw seed bundles. A six-hour policy skips stale/
future observations and reuses only original fresh-in-policy bodies, without
rewriting source times. First-valid Yahoo->SEC->Nasdaq->Finnhub selection remains.
Seed counts and archived transport reuses are separate from actual GET calls.
Writable state cannot be placed inside a source bundle; checksum errors cannot
initiate network calls. Completed runs explicitly finalize full metadata.

New financial-cohort CLI selects exact symbol/CIK entries across supplied dated
batches, refuses duplicate/ambiguous identities and wrong symbols, preserves
all original field values/periods/currencies/attempts/source/query dates and
keeps missing firms unresolved. Caller points/approvals cannot be adopted.
Input hashes and cohort generation dates are retained. JSON/HTML/Markdown
explicitly identify mixed dated inputs, not a new all-100 live scan. CLI input
and batch/report destinations cannot overwrite each other. No score/rank or
sector/model/investment approval is created by financial assembly.

Actual new-list gap: 17 identities in the common100 plan absent from the old
financial batch. Run attempted all 238 field jobs: 186 facts (SEC168, Yahoo14,
Nasdaq4), 141 arithmetic results, 52 pending jobs. All 17 have verified annual
starts/ends and selected facts; all financial/identity/unit references archived.
Cold run made 42 public transport GET invocations (internal retries/private
Finnhub excluded), reused 35 archived fresh-in-policy responses from 37 eligible
seeds; 2 dated Nasdaq membership seeds skipped outside six-hour policy.
No seed was presented as a fresh HTTP retrieval. Immediate zero-work resume used
zero public GETs, kept 186 facts/141 calculations and identical accepted fact
values, original source dates and evidence. First as_of 2026-11-03T03:50:01.038329+00:00.

New delta archive: tests/fixtures/common-financial17-sources/ (42 observations,
18 parts), with reused originals in common-extra-sources. No operational SQLite
published. Reports and traceability: docs/evidence/common-financial17/. All 186
selected values independently re-extract from the three providers' exact raw
responses. Original SEC document checks on ADBE/INTU/TYL matched 26 selected
values; one ADBE literal contract-revenue input absent in selection and original
remained unavailable. No tag substitution or zero fill.

100-candidate continuation selects 83 retained old issuers plus 17 new ones:
988 facts, 704 arithmetic results, zero scores. Reproducible mixed batch/report,
portable HTML and source hashes: docs/evidence/common-financial100/. The old
83 observations are NOT refreshed by merging. This does not establish a new
live-100 acceptance, latest comparative periods, current prices, valuation,
supported special-sector models or a new ranked report. Old dated two-score
pilot remains a separate artifact; no transferred/invented score.

Failures/recovery: first raw re-extraction test passed serialized date strings
to the strict FactRequest constructor; corrected the fixture to decode dates.
A concurrently started 630-test run reported this same test error; corrected
focused raw replay then passed (186/186, 6.619s). No observed financial mismatch.
Completed metadata/report had 17 issuers while one progress JSON showed 11;
rebuilt complete metadata from hash-verified submissions checkpoint bodies,
with no new requests/date changes, and added explicit final metadata snapshot
plus export count refusal. The original count and recovery are archived in
metadata-finalization-audit.json. No partial metadata was accepted as full proof.

Tests: 27 focused unit/seed/cohort/MVP tests passed (5.448s), corrected 630/630
full local regression passed (92.522s, Python 3.12.14). One additional recorded
original-document test makes final suite 631; source-head 631/631 full local regression
passed (94.134s, Python 3.12.14). Exact-head CI checked before merge. These are offline/recorded tests, not live CI.

Next concrete task: derive and collect exact current/prior annual periods for
the 17 new issuers and align the retained comparisons to this exact 100-company
plan. Refresh raw valuation/share/history inputs for eligible supported models,
reconfirm critical annual operands, then produce explained scores and a real
end-to-end acceptance report. Continue to withhold special-sector/unknown and
incomplete scores. Do not call this mixed continuation a completed MVP.

## 2026-11-03 — Source-bound 100-common-share sample (latest)

PR: https://github.com/fatalvayn-dot/us-equity-research/pull/15
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/10111dc5324ab0c3f8f86df85d884cc225c8da7e
Published source tree de47302e07df4f104c70af62eb0eebcdb4bcddfa matches local a5399f4.
Source CI: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41557895303
All 613 tests and CLI status passed: 3.11/93.392s, 3.12/103.394s, 3.13/99.444s.
Final addition retains the new-plan price100 artifacts plus one exact raw-price
integration test (final suite 614). Targeted 2 tests passed in 3.849s; full final
head CI is checked before merge. Source/local full 613 must not be called 614.
Manual review: primary class cannot be joined across contexts/symbols/venues;
known date/exchange variants do not guess periods/classes. Sample approval is
separate from financial/model/legal approval, and all scores remain unavailable.
Source artifacts preserve original times; listed as-of limitations stay explicit.

Branch feat/source-bound-common-sample from main
0e3c513a86eca99b7e510b893793dba17e476406 (PR #14). Read AGENTS, PROJECT_BRIEF,
status, main/open PRs and Actions; no open/conflicting PR at start; exact-head
Actions 41546619377 passed 595 tests on three Python versions. Legacy unchanged.
Unrelated pre-existing temporary files preserved and excluded from staging.

Implemented v0.30.0 registered-common-sample-v1 and common-sample CLI. Rebuild
membership from original two Nasdaq directory bodies and exact SEC identity,
then current-in-policy SEC submissions and original latest annual registered
class/symbol/report-period/primary-exchange evidence. No caller approval flag
can admit an entry. Explicit fund/shell contraindications and unsupported
investment-company SIC routes remain under review; absent flags stay unknown.
The narrow sample gate never sets scope/legal/model/investment approval or a
score, nor guarantees immediate tradability or the full active universe.

101 candidates examined: existing 83 corroborated covers plus 18 explicit
replacement candidates. 100 source-bound common-class/listing matches selected;
TER remains under review because its original cover triggers the existing
unsupported/conflicting-structure guard. TYL was an explicit reserve, not a
relaxation or symbol substitution. Pool, exact 100 identities, per-company raw
URLs/hashes/dates and Markdown audit: docs/evidence/common100/. Original old
100-candidate financial/price reports and unresolved names remain preserved.
Development sample is technology-biased, not market-representative or a tested
investment strategy. No scores/financial completeness added by sample admission.

Live source work: 18 replacement SEC metadata + 18 original annual filings +
1 fresh SEC directory = 37 public observations; two original Nasdaq membership
files retained at 2026-11-02 observation times within the four-day policy.
Initial 17-name collection used 35 GET invocations; TYL reserve added 2; final
warm repeat used zero and retained identical evidence events. Raw extra bundle:
tests/fixtures/common-extra-sources/ (39 total observations), alongside original
tests/fixtures/mvp100-sources/. No copied credentials, headers or SQLite in Git.
A preliminary fresh Nasdaq retrieval failed api_error; individual endpoint
outcomes were not retained from that failed preliminary attempt. Do not count
recorded membership as a fresh successful Nasdaq download or hide that limit.

Date parsing now handles explicit four-digit month-first numeric and supported
English full/short title/upper-case month presentations. Unknown transforms,
invalid dates, two-digit numeric years and spoofed date-transform namespaces
cannot admit sample rows. Definitions checked against XBRL registry 3/4 primary
specifications linked in README. Primary exchange matching accepts documented
case/spelling variants only; exact company/class symbol matching remains.
Shared legal contraindication parsing factored without changing legacy scoring.
Public raw archive allowlist adds only official Nasdaq Trader text origins;
credential-bearing URLs remain rejected. CLI protects candidate and bundle paths.

Failures/recovery: first stricter base pass admitted 70/83 because 13 real Nasdaq
exchange labels used known case/name variants; explicit documented label matching
resolved these, without accepting NYSE Arca or changing CIK/symbol matching.
An operational source-index SQLite file failed integrity_check during rebuilding;
it was preserved. Source reconstruction now reads/hash-validates original Git
bundles directly, with no reliance on that corrupt operational cache. The
100-selection result was produced from original bytes, not repaired cache data.

Tests: 613/613 full local regressions passed (206.012s, Python 3.12.14), including
18 new unit/CLI/actual-cover replay tests. Earlier full 611 passed (143.431s).
These concurrent local timings are not performance benchmarks. Four actual
replacement covers (ADBE, INTU, TYL, unresolved TER) replay to exact report rows;
100 artifact identity/class/hash invariants and zero-GET proof checked. Existing
financial/valuation/scoring regressions retained. Exact-head CI checked before
merge; no live CI or full-MVP acceptance claim. Full common-sample CLI replay
then reproduced both report and candidate plan BYTE FOR BYTE, with zero network
calls. Proof: docs/evidence/common100/cli-reproduction.json.

A separate actual price-run now covers this exact new 100-company plan:
100/100 valid USD regular-session observations, 100 Yahoo quote GET invocations
plus one fresh SEC identity GET. All selected source/identity references were
archived. Immediate zero-budget repeat retained 100/100 with zero new quote or
identity GETs and identical values, source times and identity evidence. Sources:
tests/fixtures/common-price100-sources/ (101 observations); dated reports,
initial/resume proof and rerun command: docs/evidence/common-price100/, README.
Initial generated_at 2026-11-03T01:09:40.306623+00:00; no perpetual current-price
or executable-price claim. A new targeted integration test reconstructs all 100
prices from their exact raw bodies/identity and checks source currency/times;
full final-head CI is required. Earlier 613-test local full run predates this
one added test; do not mislabel it as a local full 614-test run.

Remaining/next concrete task: use docs/evidence/common100/candidates.json for
financial metadata/document/14-field and comparable-period collection, then
valuation/history refresh and scored report. Old 843 facts/576 calculations and
two dated pilot scores belong to the old candidate batch; they cannot establish
coverage for the 17 new selected companies. Preserve special-sector/unverified
model review and critical-financial gates. A new complete financial 100-company
acceptance run and CI remain necessary before MVP delivery. Fresh price
coverage was verified above at its recorded cutoff, not accepted indefinitely.

## 2026-11-03 — Candidate-driven bounded source collection and Salesforce recovery

PR: https://github.com/fatalvayn-dot/us-equity-research/pull/14
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/ae1d4cd3825d4176474843f71799ce005a89c708
Tested source tree 668bf03ddf6588f034dc8cd9bf89637ee52b2766 matches local 59e09d5.
Source CI: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41546191295
All 595 tests and CLI status passed: Python 3.11/103.460s, 3.12/97.527s,
3.13/95.194s. Exact final documentation head is checked before merge.
Manual review: hard budget counts actual GET invocations, leases renew before
source steps, failures do not become missing, identity/exchange mismatches block
company-specific queries, classes require original disclosure, unselected historic
numeric defects cannot replace latest values, and latest-invalid fallback is
rejected. Source artifacts hold public bytes/URLs/times only; no SQLite or headers.

Branch feat/bounded-valuation-collection from main 7e1d2be3fc68088b14c974ac307c90b3fdef8a7b
(PR #13). Read PROJECT_BRIEF, status and AGENTS; remote main matched, no open
PR at start; exact-head Actions 41539190808 passed 577 tests on three versions.
Legacy untouched. Existing unrelated temporary source files preserved.

Implemented v0.29.0 collect-valuation-sources CLI for 1–100 exact unique symbol/
CIK candidates, with a hard 0–501 GET-invocation budget across all source legs,
zero-budget cache-only mode including directory, per-URL cooldown checkpoints,
leased/renewed state and original response archive/bundle. Shared 0.6-second
request spacing; 10-second request timeout, 25-second budget and two maximum
internal attempts. A GET invocation is not an individual retry. Missing, rate
limit, access denial, timeout, invalid identity and unstarted-budget states are
separate. Exact US-exchange identity is required before company-specific GETs.
Independent share, price and history legs cannot approve one another. No annual
financial refresh, financial-source priority change, capital-action/sector/
active-common-share acceptance, score or investment approval is implied.

Real bounded sample: MSFT, AMD, ORCL, AMAT, TXN, QCOM, CRM. Original selection
requested ten symbols but only these seven existed in the retained candidate
batch; the run and every artifact honestly use seven. Initial run made 32 GET
invocations (www.sec.gov 6, data.sec.gov 13, Yahoo 13), retaining 32 bodies:
7 exact identities/prices, 6 histories, 5 original-share reconciliations,
ORCL symbol mismatch and CRM invalid share data. Initial warm repeat made zero
GETs with unchanged share/price/history evidence. No all-100 acceptance claim.

Investigation found CRM's current DEI shares were rejected because of a 2011
unselected shares-unit row containing 133.9. Updated disclosed_shares to select
the latest available date cohort before numeric validation, quarantine invalid
unselected numeric rows with accession/date evidence and never correct/use them.
The latest invalid/conflicting count still rejects; it cannot fall back to an
older valid count. Structural, unit, chronology and exact primary-filing checks
remain. A follow-up made 3 new GETs (CRM metadata, original 10-Q, history):
6 dated-share reconciliations, 7 prices and 7 histories. Its cache-only repeat
made zero GETs with all original evidence unchanged. Combined 35 public source
observations retained, not a full financial-batch or score refresh. ORCL metadata
lists ORCL and ORCL-PD, so existing single-class model correctly remains blocked.
Source cutoffs and both before/after attempts: docs/evidence/collection7/;
portable raw bundle: tests/fixtures/collection7-sources/. README gives rerun CLI.

Tests: 15 new collector tests initially passed, then 16 including actual seven-
company raw replay; two added numeric-cohort tests ensure historic quarantine
and refusal to fall back from an invalid latest count. An initial stale-cache
test failed because its synthetic owner exceeded its 15-minute lease; fixed the
test to acquire a new lease for the next run, retaining strict runtime exclusion.
27 focused valuation/recorded checks passed after the numeric-cohort change.
Earlier full 592-test regression passed (72.804s, Python 3.12.14). Final full
595/595 passed (71.463s, Python 3.12.14), including 18 new tests. Exact-head
CI is checked before merge; these are offline regressions, not live CI acceptance.

Remaining blocker/next code task: collect and reconcile the original current
common-share covers for the remaining 17 sample candidates, or replace only
unsupported candidates with explicit verified common stocks; bind accepted
listing evidence to a 100-company plan. Then use bounded collector for missing
valuation/history inputs and refresh required annual/comparative batches for a
true end-to-end 100-company acceptance. Multi-class/ORCL-PD economics require a
separate model; do not drop preferred shares into a common-share price ratio.
Original unresolved covers (from docs/evidence/mvp100/documents.json): SPCX,
XOM, NVS, HSBC, AZN, MUFG, TM, WFC, IBM, C, TD, TTE, DIS, VZ, NVO, UBS,
BBVA. Several have raw documents but unresolved period/class; others have no
original document or no annual in the recent window. These are triage states,
not proof of inactivity or non-common status. Inspect exact original documents
and listing instrument evidence before replacing a candidate.
Old two-score pilot remains dated; no extra company score is claimed here.

## 2026-11-03 — Publish scored pilot and protect HTML source evidence

PR: https://github.com/fatalvayn-dot/us-equity-research/pull/13
Published source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/21935908f498efbf0169c10da713e538579bac31
Tested source tree 51119acd8e5fc94ef2592f5ea3ad1488a2f26f0e matches local
25ba568 exactly. Main remained bb6b21c, no other open PR at session start;
prior Actions 41518212940 passed. Read PROJECT_BRIEF, status and AGENTS.

Source CI: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41538732876
All 576 tests and CLI status passed on Python 3.11 (82.209s), 3.12 (85.780s),
3.13 (84.965s). Current-session local baseline: 576/576, 69.481s on 3.12.14.
These are offline recorded-source/unit/integration regressions, not CI live
financial collection. Source replay retains the pilot's original cutoff and
2 scored/98 unscored/4 critical-review counts; no new live 100-company claim.

Manual review of scoring admission, literal financial definitions, critical
risk precedence, dated-share assumptions, history statistics, HTML escaping,
CLI paths and reproduction found a concrete defect: HTML destinations were
omitted from the source-bundle overwrite guard. Fixed all three destinations
(JSON/Markdown/HTML), including bundle root and nested paths for both SEC and
market bundles. One added regression checks 12 combinations with byte-preserved
sentinels and refusal before any report write. Targeted test passed (0.989s).
No source evidence was overwritten. Final local regression passed 577/577
(69.754s, Python 3.12.14); exact final-head CI is checked before merge.
Unrelated temporary files preserved and excluded from publication.

Remaining blocker: original 100-candidate sample has only 83 common-cover
matches, 97 valuation bundles remain unqueried and sector model coverage is
limited. Next implement bounded configurable source collection for an explicit
verified 100-common-share plan, then actual end-to-end acceptance. Do not
normalize missing scores or claim all-100 coverage from this two-score pilot.
Legacy repo untouched; no paid access, credentials, orders or portfolio work.

## 2026-11-03 — First explained research scores and portable ranked pilot (latest)

Branch: feat/explainable-research-score, based on main
bb6b21ca09c9806fd24b4544cd94c5f39539e601 (PR #12 merge). Read main, current
PROJECT_BRIEF/status/AGENTS, comparative/valuation/provider code; no open or
conflicting PR at start. Prior exact-head Actions 41518212940 successful.
Main/remote checks and local source state agreed. Legacy untouched; no paid
service, new permission, broker, portfolio, access workaround or automation.

Completed v0.28.0: technology-research-v1 with explicit SIC 3571/3674/7372 routes,
six 20/20/20/15/15/10 components and versioned published threshold hypotheses.
Eligibility is derived from raw operating-issuer metadata, original common-share
class/count evidence, recent US USD quote and latest available annual period.
Explicit BDC/fund/shell or unsupported/conflicting known disclosures override
an apparently supported SIC. Missing tags stay unknown, never false. Other
financial/special/unknown sector models remain unscored. All nine required annual
facts and prior comparable contract revenue are independently confirmed against
recent SEC snapshots. Caller scores/approvals/calculations cannot grant admission.

Critical financial review overrides all component points. Missing or unresolved
required evidence withholds the entire total; no available-weight normalization.
Literal contract revenue/PP&E payments remain required: no Revenues/Productive-
Assets/ProfitLoss alias. Valuation uses an explicitly labeled stress scenario:
dated disclosed shares plus one precision quantum, then 25% extra shares. This
is not an observed count, statistical confidence interval or complete capital-
change clearance. A returned split since disclosure requires review, not an
automatic share adjustment. Fair value and investment approval remain absent.

New daily-history adapter: exact issuer/symbol/USD/US exchange/window, bounded
200–400 ordered complete rows, >=300 calendar days/>=200 completed sessions,
no >10-day gaps, 15-minute source age, share-to-quote window and future rejection.
Exclude the quote day from statistics, even after the close. Observed risk uses
adjusted-close sample return volatility x sqrt(252) and last-63-session median
close x reported volume. Low liquidity (<USD5m) or >20% quote/history price
disagreement blocks totals. Absence of a split record does not clear issuance,
buybacks or all capital events. Historical statistics are not forecasts.

New score-report CLI reproduces JSON/Markdown/HTML from explicit input batches,
public source bundles and cutoff, without network calls. Input/bundle collision
protection retained. Portable Turkish HTML browser shows ranking, per-component
points, exact financial inputs/periods/source hashes and all unscored reasons.
Open docs/evidence/score-pilot/report.html. Model rules/limits:
docs/RESEARCH_SCORE_MODEL.md; reproduction and bounded live commands in README.
Status CLI now clarifies that it does not probe providers and that zero full-MVP
acceptances does not mean zero individual source checks. No false completion.

PILOT cutoff 2026-11-02T21:33:48.135379+00:00 (2026-11-03 local): retained
100-candidate financial and 80-issuer current/prior comparison batches plus
recent retained SEC source snapshots and seven new market observations. Calls:
3 Yahoo quotes, 3 Yahoo one-year daily histories and 1 SEC directory invocation,
excluding internal retries. Base 13-observation valuation bundle reused without
changing dates; overlay is tests/fixtures/score-market-sources/. One earlier
MSFT history availability probe was separate, not included in these seven calls.
No subscription CSV, credentials or authenticated endpoint used. Official SEC
SIC and Yahoo adjusted-close definitions checked; score thresholds are our
research hypotheses, not SEC/Yahoo endorsements or calibrated investment success.

Result: 100 candidates, 2 research scores (MSFT 66.5, AAPL 53.0), 98 unscored,
including 4 critical financial reviews. Both scored companies have 9 confirmed
annual inputs plus a confirmed prior revenue value; six components sum exactly
to the published total. NVIDIA's required contract revenue and PP&E inputs were
absent, so it remained unscored. Remaining 97 valuation bundles were unqueried
in this bounded pilot. These are dated annual inputs, not fresh full-100 financial
updates, TTM or a complete investment-risk review. Risk/value/strength separate.

Live helper integration was then verified in a separate state/cohort. It now
seeds dated observations and refreshes expired SEC/price data through the existing
collector, rather than permanently using six-hour-expired fixtures. That cohort
reused recent SEC/identity caches (0 GETs), fetched 3 quotes +3 histories, then
repeated with ZERO source/quote/identity/history GETs and unchanged sourced values,
times, component points, metrics and ranking. Separate replayable market bundle
and evidence: tests/fixtures/score-helper-market-sources/ and
docs/evidence/score-pilot/live-helper-validation.json. Financial annual/comparative
inputs remain recorded; new annual periods/conflicts correctly require updates.

Tests: final 576/576 full local regressions passed on Python 3.12.14 (69.131s),
including 23 new scoring/history/recorded/CLI tests. Earlier 575-test full run
also passed (65.909s). Remote matrix is checked before merge. Includes exact raw-source replay,
independent statistics-reference calculations, all six point sums, source/model
admission, financial critical-vs-favorable precedence, missing/negative/zero,
sector/legal/split/liquidity/price mismatches, future/stale/gapped/null data,
quote expiry removing scores, counter-injected approvals, escaped native/JSON
HTML and protected CLI destinations. Initial 6-test recorded run had one HTML
formatting error on JSON-serialized Decimal strings; corrected rendering to
accept both native Decimal and serialized numbers without changing finance.
All 6 then passed. No financial/statistical/primary-source reconciliation failure.
Diff and CLI checks passed. An unrelated temporary worktree file was preserved
and excluded from staging; no user changes were removed.

Remaining/next concrete task: complete a verified active 100-common-share sample
(original record has only 83 cover matches), collect missing valuation/history
sources for supported eligible issuers, refresh annual/comparative batches where
needed and perform the actual 100-company acceptance run. Keep unsupported/
special models and incomplete firms unranked; a separately verified semiconductor
literal-Revenues/productive-cash-payment model may be developed, never an alias.
These pilot scores are not a completed MVP or an investment recommendation.
Full sector coverage, qualitative risk, strategy performance and all-100 active
share acceptance remain unverified. P2/P3/P4 deferred; no invented percentage.

## 2026-11-02 — Original-filing-bound shares and valuation indications (latest)

Branch: feat/market-cap-valuation, based on main
dcb50c8d461ef7b71557ba4ef9cbb05d3d35536b (PR #11 merge). Read main status,
PROJECT_BRIEF/AGENTS and source adapters. Remote heads matched local main; no
open PR or conflicting work. Prior final-head Actions 41506243130 successful.
Legacy untouched; no new project, credential, access workaround or automation.

Completed v0.27.0: exact SEC DEI disclosed-share extraction, original primary
filing/class reconciliation and source-bound capitalization/ratio indications.
Shares are positive integral shares, not weighted-average/issued shares or
monetary fields. Latest nonfuture exact DEI observations require the explicit
share unit, filing availability, <=120-day date and <=6-hour source snapshot.
SEC submissions/accession/form/filing date/primary URL and original 10-Q/10-K
CIK, instant, non-dimensional shares unit/count and common-security cover must
agree. Multi-ticker, class-labeled, dimensional, preferred/depositary or conflicting
evidence is withheld. Precision and all source times/URLs/hashes are preserved.

Indicative capitalization = sourced Yahoo regular-session USD price times dated
original-filing-verified common shares. Three literal ratios: contract revenue,
issuer NetIncomeLoss and OCF less PP&E payments divided by the indication.
Missing operands remain absent, negative results remain negative. No Revenues,
ProfitLoss or productive-asset-payment alias. Each available annual numerator is
independently confirmed against fresh exact-period SEC companyfacts; conflicts
block rather than replace the first selected source. Original field trails and
Yahoo->SEC->Nasdaq->Finnhub priority remain intact. Derived capitalization is
not a provider market-cap observation. Fair value, sector/scope approval and
investment scores remain absent; capital changes since disclosure are unverified.

New CLI: valuation-report --input --source-bundle --as-of --output --markdown.
It evaluates provided raw observations with no network request, requires an
explicit cutoff, rejects future/stale prices and protects bundle/input paths.
Bounded three-company live verification helper reuses original-source caches
and a run lease. Portable source export excludes operational SQLite. Reproduction
commands and economic limitations: README and docs/DISCLOSED_SHARE_VALUATION.md.
SEC's official API documentation was checked; no API key is required for these
public endpoints. This is not a new investment model or a 100-share acceptance.

REAL SAMPLE, cutoff 2026-11-02T20:00:15.589376+00:00: AAPL/MSFT/NVDA, three
DEI counts matched exact original 10-Q disclosures (dated 2026-07-17,
2026-10-22 and 2026-08-21 respectively). Ten available annual values matched
fresh SEC companyfacts (AAPL 4, MSFT 4, NVDA 2); seven ratios calculated.
Financial annual periods and first-selected facts remain from the retained
recorded 100-candidate input, not a full refresh or TTM. Thirteen public source
observations: nine SEC source GET invocations, three Yahoo quote GETs and one
SEC directory GET (transport-internal retries excluded). Exact raw bundle:
tests/fixtures/valuation-sources/. Report/audit/manifest: docs/evidence/valuation-sample/.
The 100-candidate report has three indications, 97 pending source bundles (not
queried by this sample), zero rejected and zero scores. All fair values absent.

Immediate cache-only repetition: zero source, quote and identity GET invocations;
all original prices, disclosed counts, source hashes/times, metrics and indicated
capitalization values unchanged. Report evaluation cutoff advanced without
relabeling source observations as fresh. Original capture audit/cutoff retained
on export; later resume counters are separate. The initial helper looked for the
price GET count at the wrong dictionary level; corrected exported top-level
count from the preserved nested summary (3), with explicit correction trail.
No source value/timestamp changed. Replay at +16 minutes rejects all three
expired prices and cannot claim a current valuation.

Separate access diagnostics: five bounded GET invocations. Yahoo v7 quote timed
out; quoteSummary returned access_denied. First AAPL submissions attempt timed
out; MSFT submissions and Nasdaq AAPL info succeeded. Nasdaq's Common Stock
label was observed but quote currency was null, so it granted no market-cap or
scope approval. Two successful public probe bodies archived separately at
tests/fixtures/valuation-access-sources/. Direct provider market-cap values
accepted: zero. These probes are additional to, not part of, the 13-observation
sample. No quota bypass, host rotation, cookies, tokens or new access was used.

Tests: final 553/553 full local regressions passed on Python 3.12.14 (58.166s),
including 24 new valuation unit/recorded/CLI tests. Earlier 551-test full run also
passed (59.857s), followed by the 24-test targeted run (5.235s). Remote matrix is
checked before merge. Covers literal units/identity/periods, ambiguous/latest
rows, stale/future/malformed source data, primary class/precision, SEC conflicts,
calculation injection, Decimal precision, missing/negative cases, isolated bad
companies, exact recorded reconstruction and CLI bundle protection. One recorded
assertion initially expected nine available annual confirmations instead of ten
(NVDA has an additional OCF operand without complete PP&E ratio); corrected the
count, without changing validation or source values. No live share/financial
reconciliation failure. Diff/CLI checks pass; publication links follow in PR.

Remaining/next concrete task: validate the capital-change window and implement
an explicit versioned nonfinancial-sector research score model using these
source-bound inputs, with critical financial review overriding totals. Then
collect the remaining verified common-share sample and run real 100-company
acceptance. Original universe still has only 83 common-share cover matches;
100 current active common shares are not accepted. 97 new valuation source
bundles remain unqueried, special/unknown models remain unapproved, all scores
and ranks absent, and MVP acceptance remains FALSE. No 500+ expansion or P3/P4.

Publication: https://github.com/fatalvayn-dot/us-equity-research/pull/12
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/f85867bc73d12862db6f7b3121d800d14b8d0bf4
Source Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41517767392
All 553 tests plus CLI status passed on Python 3.11/3.12/3.13; all job logs
inspected (53.268/59.317/56.780 seconds). Source tree
033198f0e627c1e28fffd60bb160eeaee8fb6d67 matched the local tested tree.
Manual review checked source order vs independent confirmation, exact class/
unit/period matching, missing/negative/rounding rules, protected outputs, fresh
vs recorded evidence and the prohibition on interpreting indications as approved
scores/fair values. Documentation-head CI and merge SHA are recorded in PR #12.
The first upload-manifest read failed because the transient helper was absent;
it was recreated before any remote mutation. No repository data was lost.

## 2026-11-02 — Portable research browser and non-compensating financial review (latest)

Branch: feat/financial-risk-assessment, based on main
2a27a6dc405ccfe31ce02df2e00f9e85a25c8253. Checked remote heads and main, open
PRs (none), PROJECT_BRIEF/status/AGENTS and prior exact-head Actions
41498364737 (success, Python 3.11/3.12/3.13). No conflicting work observed.
Legacy repository untouched. User reconfirmed autonomous technical decisions
and working-prototype priority. No new permissions, service or automation.

Completed v0.26.0: portable searchable/filterable HTML research browser with
100 candidate cards, exact periods, 843 collected values, 576 calculations,
source links/hashes and explicit missing/attempted-source states. Open
docs/evidence/risk100/report.html locally. Regenerate JSON/Markdown/HTML using
the README research-report command. No server, external script or installation
is needed to inspect the saved HTML. CLI output destinations are checked for
input/output collisions and written atomically per file. Escaped issuer/source
text cannot inject markup into the page.

Added financial-review-v1: exact Assets/Liabilities balance deficit and same-
annual-period loss plus operating cash outflow require mandatory review.
Operating losses and classified current balance shortfall are watch signals.
Each check revalidates issuer, definition, currency, period, chronology and raw
source hash. Explicit annual 350–380-day periods and a 550-day period-end age
guard prevent quarterly/ancient figures passing as current annual checks.
Missing/invalid evidence remains unresolved; a critical trigger takes priority
over favorable or incomplete other checks. No insolvency finding, debt proxy,
sector approval or overall risk clearance is inferred. Original inputs and
observation times are preserved. All investment scores/ranks remain absent.

Recorded 100-candidate replay: 4 mandatory reviews (ABBV/PM/DELL/MCD reported
balance deficits), 44 unresolved quantitative screens and 52 without a trigger
in these four checks. Watch signals: 20 current balance shortfalls and two
operating losses, overlapping company categories. Zero network requests for
this reassessment. These are not a fresh financial run, original-statement
independent revalidation of all 843 values, or live acceptance. Original 83
common-share cover matches still do not establish the required current active
100-share universe. Four check outcomes are screening-policy hypotheses, not
calibrated risk probabilities. Details: docs/FINANCIAL_REVIEW.md.

Tests: final 529/529 full local regression passed on Python 3.12.14 (58.418s),
including 16 new assessment/browser/CLI tests. Earlier 528-test full regression
also passed (58.411s). Remote matrix is checked before merge. Coverage includes critical-over-missing
precedence, favorable-other-figure non-compensation, zero vs missing, exact
identity/currency/concept/period/hash, old/future data, input immutability,
invalid-company isolation, HTML escaping, CLI collision refusal and deterministic
100-candidate artifact reconstruction. Initial 13-test run had two integration
errors from decoding already typed report facts; corrected by reconstructing
Fact directly, with no financial-validation relaxation. All 13 then passed.
One trailing README blank line found by diff check was removed.

Live valuation diagnostics: four bounded single-attempt GET invocations across
two Yahoo and two Nasdaq endpoints. Both Yahoo endpoints and Nasdaq info timed
out. Nasdaq summary returned a market-cap string but lacked explicit currency
and market timestamp for that field; it was not accepted as a valuation input.
No raw response was archived for this diagnostic, so it is not replay/live
financial acceptance evidence. No access workaround was attempted. Outcomes:
docs/evidence/valuation-access-diagnostics.json. Public SEC financial-statement
guide checked as conceptual documentation; thresholds are our research policy.
The optional equity skill router's linked shared resources were unavailable;
implementation followed this repository's authorized source/model contracts.

Remaining/next concrete task: obtain source-bound market capitalization or
class-compatible share-count/price inputs with explicit units, currency and
observation times; implement versioned sector-eligible valuation and explained
score components, then finish the verified 100-share sample and real acceptance
run. No generic/special-sector score is approved by this change. The delivered
HTML is a working evidence-inspection prototype, not the accepted ranked MVP.
Commit/PR/exact CI links are recorded in the publication follow-up below and PR
discussion. Do not report local tests as Actions or recorded inputs as live data.

Publication: https://github.com/fatalvayn-dot/us-equity-research/pull/11
Source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/76bd7d78574cf3607fbfd0b376871c7bdbccb27d
Source Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41505752772
Source CI passed: all 529 tests and CLI status on Python 3.11/3.12/3.13.
All three job logs were inspected; test durations 33.846/62.743/63.620 seconds.
Evidence: docs/evidence/financial-review-tests.json and financial-review-actions.json.
Exact source tree 3d1ae7058b72f80676b94d0e28398adbaa736135 matched the local
tested tree. Manual review checked source/period revalidation, critical-before-
missing precedence, no risk clearance/model admission, escaped HTML content,
output collision checks and retained numeric regression counts. Source CI
and final documentation-head CI results are recorded before merge in PR #11.

## 2026-11-02 — Reference review and exact liquidity/operating inputs (latest)

Branch: feat/liquidity-operating-analysis, based on main
1338a40a830d8781acb22636dba8de96f33a49aa (PR #9 merge). Main fetched; inspected
remote heads, open and recent merged PRs, README/AGENTS/PROJECT_BRIEF/status,
provider/model/SQLite/report code and original evidence. No open/conflicting PR
at start. Prior exact-head Actions 41484828688 successful. Baseline 492 tests
passed again locally (30.073s). Legacy untouched; no new main project created.
Connector branch-search argument binding failed; remote heads were read using
git ls-remote instead. No data or repository state changed by failed reads.

TRADE28 read-only audit: pinned Jakeschincariol/day-trader-skill commit
3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd, MIT copyright 2026 Jake Schincariol,
stdlib Python >=3.8; plugin manifests and external Alpaca MCP example reviewed.
No reference installation, imports/execution, tests, broker or credential setup;
no third-party code copied. Five requested modules reviewed. Detailed source-
linked license/dependency/data/security/model decisions and independent criticism:
docs/reviews/TRADE28_REVIEW.md. Preserve stronger existing provenance/identity;
do not copy revenue/net-income alias merging, arbitrary unit fallback, inferred
Q4, loose YoY dates, symbol punctuation conversion, quota-host rotation or
missing-price/freshness defaults. Batch queries and input-bound risk gates are
future design candidates. News, technical signals, simulation and portfolio work
remain deferred. Monte Carlo resampling is not a future-success probability.
PROJECT_BRIEF records the newly approved P0/P1 and non-compensating risk priority.

Completed v0.25.0: five literal fields AssetsCurrent, LiabilitiesCurrent,
CashAndCashEquivalentsAtCarryingValue, OperatingIncomeLoss, GrossProfit. Seven
new traceable calculations: current ratio, cash-equivalents/current-liabilities,
working capital, two operating and two gross margin variants. No accounting
aliases, inferred debt/EBIT/cash aggregation or derived gross profit. Exact
instant-vs-duration operands use the same issuer/end/currency/definition/as_of
and raw-proof contracts. Instant-only reporting now calculates liquidity without
inventing annual starts. Negative working capital and operating losses remain
literal; negative balance inputs and nonpositive ratio bases are withheld.
Model/scope/investment approvals remain false, including special/unknown sectors.
A low current ratio or negative book working capital is not an insolvency finding.

MVP plan now includes 14 literal fields. An explicit annual end with unresolved
start requests five instant fields and defers nine duration fields; no guessed
dates. Default source order remains Yahoo->SEC->Nasdaq->Finnhub, first valid
stops. Unsupported local adapters do not create an HTTP request. Cached/source
recordings are not relabelled as fresh; source observation times stay unchanged.
Original 100-candidate record remains preserved. Expanded original-source replay:
470 additional field jobs, 307 accepted and 163 pending (121 SEC missing,
27 unsupported/15 invalid outcomes; lower-source availability is explicit).
Combined 100-candidate report: 843 facts and 576 arithmetic results, including
72 current ratios; 98 review-required and 2 period-unresolved companies. Original
recorded sector profiles are preserved as review labels, not fresh approvals.
No new HTTP request in this replay, and no new 100-company live acceptance.

Separate fresh connections: AAPL/MSFT/NVDA SEC companyfacts fetched in three GET
invocations; all 15 selected fields matched the exact original annual iXBRL
issuer/period/USD concepts. Six original public observations (3 fresh financial
responses +3 original annuals) stored in a bounded hash-checked source bundle.
Separate current price sample: 3/3 Yahoo prices accepted with one fresh SEC
identity GET and three Yahoo GET invocations; four raw observations archived.
Old 100-price snapshot was revalidated as recorded evidence, not treated as
current beyond its 15-minute cache freshness. All tests/CI replays are offline.

Tests: 513/513 local tests passed on Python 3.12.14, 53.691s (492 baseline +16
new unit/integration tests +5 recorded/primary-source tests). All 307 additional
facts re-extract from exact original companyfacts bytes; all 15 fresh values
reconcile to original iXBRL. Coverage includes missing/zero/negative amounts,
no total-vs-current or cash/operating aliases, wrong issuer/currency/period,
future proof, precision, instant-only report, first-valid stopping and unchanged
legacy numeric results. Four outdated plan-size/deferred-field assertions failed
across two early targeted runs (3, then 1); updated to 14 fields/five instant/
nine duration expectations without relaxing financial validation. New calculation
tests passed first run. No fresh provider/original-value mismatch. Working-tree
capture policy_version fields retain their original capture label; release bump
affects future checkpoint keys, not recorded numeric evidence. CLI and diff checks
are required before publication; corrected full matrix CI is checked before merge.
Evidence: docs/evidence/liquidity100/, current-price-sample/, liquidity-tests.json.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/10
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/3975a0ff181f36f76efd4ae1a1426fab6b522275
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41497740509
All 513 tests plus CLI status passed on Python 3.11/3.12/3.13; all job logs
inspected (53.010/50.431/39.091 seconds). No failing matrix job. The published
tree cc30dd1a30f8a1a9b59b291b237b55526aa6ad4b matches the local staged/tested
implementation plus release metadata. Manual code review checked exact period/
unit handling, no aliases or guessed starts, negative/zero balance rules,
unsupported-provider stopping and unapproved-sector/no-score invariants.
Documentation follow-up CI is checked before merge; exact-head CI and merge
SHA are recorded in PR #10 discussion.

Remaining: 100 verified active common-share coverage is not accepted (original
83 cover matches); 439 combined attempted field outcomes remain pending, 90
duration jobs deferred for ten missing starts, and 28 fields unattempted for two
missing annuals. Alternative literal definitions are not all required by every
model; these are field-job counts, not an economic completeness threshold.
Zero sector-approved investment scores/ranks; source-bound valuation and generic
sector eligibility remain missing. No investment-ready company count established,
no fabricated overall completion percentage and MVP acceptance remains FALSE.
Next concrete code task: unify financial suitability, valuation and risk outputs;
add source-bound valuation inputs and an explicit versioned generic-sector model
with mandatory critical-risk gates before weighted scores. Unknown/special or
incomplete issuers stay unranked. Then complete the verified 100-share sample and
run the reproducible report. P2/P3/P4 cannot delay that work.

## 2026-11-02 — Live source-bound Yahoo prices for 100 candidates (latest)

Branch: feat/yahoo-market-price, based on main
9676b5c298299c418b4eea6941e34468dc3f119b (PR #8 merge). Fresh clone recovered
current GitHub sources after workspace cleanup; main and PROJECT_BRIEF/status
reviewed. No open PRs or conflicting work at start or before publication. Previous
exact-head Actions 41474627084 successful. Legacy repository untouched.

Completed v0.24.0: separate immutable MarketPrice contract, strict Yahoo chart
regularMarketPrice adapter, bounded resumable price-run CLI and portable raw
source export. Prices are USD per share, distinct from accounting periods, NAV,
adjusted closes, after-hours prices or market cap. Exact uppercase class symbols
(no punctuation alias), fresh raw SEC-directory symbol/CIK binding, explicit
matching US exchange labels, EQUITY metadata and aware market/source times are
required. Missing/invalid/old/future responses never become zero prices. Positive
Decimal values preserve exact JSON precision. First observed availability equals
original retrieval; it is not backdated to market time. Immutable approval flags
cannot be constructor-injected. EQUITY/directory membership do not prove common
share or sector-model eligibility; all companies remain unranked and in review.

Pacing/timeouts/size limits/sanitized quota/access/network errors reuse the HTTP
transport. Price response TTL is 15 minutes; SEC identity TTL one day; quote-age
limit four calendar days, explicitly separate from response age and permitting
common market closures. Original public responses are incrementally archived;
restarts retain raw bytes and observation times. Renewable run lease prevents
concurrent writers. Zero-work mode never fetches missing/expired data or identity.
The default price state directory is separate from MVP financial reports. Yahoo
valid prices stop fallback; absent/failed Yahoo outcomes expose SEC unsupported
market-quote field plus unconfigured Nasdaq/Finnhub quote adapters with no HTTP
request claimed for those entries. SEC identity fetch is counted separately.
Missing/invalid successful response bodies retain their raw source evidence.

REAL RUN on 2026-11-02: 100/100 existing candidates yielded contract-valid Yahoo
regular-session prices. SEC exact CIK/class-symbol binding and USD/exchange/time
contracts passed for every selected price; 36 NMS and 64 NYQ. Original price
observations span 16:26:53.900693–16:32:52.493309 UTC. Collection made 100 Yahoo
GET invocations and one SEC-directory GET invocation (internal transport retries
are excluded from these counters). A separate initial one-GET AAPL availability
probe preceded collection and is recorded separately; it is not an accepted
identity-validated batch input. No authenticated/paid source or new access.

All 100 price values and both price/identity source references are backed by
101 exact public observations in the portable raw bundle. Every stored report
hash and every parsed price was checked against the original source bytes.
Immediate max-new-prices=0 rerun retained all 100 original prices, market times,
retrieval times and raw hashes with ZERO price and ZERO identity GET invocations.
That rerun is cached reproduction, not another fresh live run. Evidence:
docs/evidence/price100/, tests/fixtures/price100-sources/, price-probe.json.
README gives collection/cache-only/export commands. CLI outputs source-bound
JSON and readable Markdown; operational SQLite files are not published.

Tests: 492/492 local unittest tests passed on Python 3.12.14, 32.465 seconds
(457 regressions +30 unit/CLI/integration tests +5 real-recorded regressions).
Covers exact class/CIK/endpoint, ETF/foreign/unknown exchange rejection, Decimal
precision, invalid/duplicate JSON, missing vs API/quota, explicit USD, separate
market/response/identity age and future rejection, local fallback vs HTTP,
first-valid stopping, cache restart/zero-work budgets, lease conflict, safe CLI
errors/export, retained missing-response proof and reconstruction of all 100
actual prices from both original source bodies. CLI status and diff check pass.
Earlier 484-test regression run also passed; initial 492-test run took 35.867s.
Initial PR CI 41483836238 exposed a Python 3.13 test-only exception mismatch:
dataclasses.replace rejects init=False approval injection with TypeError rather
than ValueError. The protection itself worked; the assertion now accepts both
version-specific rejection types. The 3.11 job passed, 3.13 failed one test and
the 3.12 job was cancelled. Review also clarified the future identity diagnostic
as future_observation rather than stale_identity; both reject the observation.
The full local 492-test regression rerun passed after the corrections. No terminal
live-provider failure was reported. A status-edit helper stopped before writing
because of a string/Path mix; corrected without changing source data or test results.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/9
Initial source commit: https://github.com/fatalvayn-dot/us-equity-research/commit/49b0d92ba5f37836ca73e48f73bacc9514bbbf0b
Compatibility/diagnostic fix: https://github.com/fatalvayn-dot/us-equity-research/commit/735bf48ac273b328664331bf704426831a65f811
Corrected matrix run: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41484335857
Corrected Actions 41484335857 passed all 492 tests plus CLI status on Python
3.11/3.12/3.13; all three job logs inspected (34.963/38.318/32.761 seconds).
Published corrected source tree dd393b98ab0aeafa85cb4fe10d0b0d32aa4309f9 exactly
matched the tested local source tree. Documentation follow-up CI must pass before
merge; final exact-head CI and merge SHA are recorded in PR #9 discussion.
Evidence: price-tests.json. Recorded-response CI is not a fresh live acceptance.

Remaining MVP blockers: no source-bound market-cap/share-count valuation bridge,
no accepted generic operating-sector eligibility/scoring path, only 83 registered
common-share cover matches in the original 100 financial candidates, unresolved
annual/financial fields. These 100 prices are NOT 100 accepted common-share
investment analyses. Zero scores/ranks and MVP acceptance remains FALSE.
Next concrete code task: join the existing exact financial, comparative and price
inputs into a versioned general operating-company eligibility/score contract;
obtain exact sourced valuation inputs, withhold incomplete components and keep
bank/insurance/REIT/BDC/unknown profiles in review. Test numerical thresholds,
operand provenance and missing-value behavior; then run the 100-company report.
Do not expand to 500+ or backtests before usable-MVP acceptance/user assessment.

## 2026-11-02 — Source-bound annual comparisons and growth CLI (latest)

Branch: feat/comparable-annual-inputs, based on main
77ca70c8d1927888806de607f1f7fba622af7375 (PR #7 merge). Fetched main;
no open PRs or conflicting source work; previous exact-head Actions 41454028341
successful. Reviewed PROJECT_BRIEF and DEVELOPMENT_STATUS. Legacy untouched.

Completed v0.23.0: reparse original annual document contexts, discover explicit
prior start/end dates from the same annual accession and exact accounting tag,
then emit separate current/prior research-batch plans. Discovery selects periods,
not numeric financial winners, and never counts a provider as tried. No fiscal
start inferred from fy/fp/frames or subtracting a year. Conservative comparability
requires consecutive 350–380 day full years with <=7-day length difference,
including 52/53-week years. Stub years, ambiguous periods and conflicting values
stay unresolved. Literal broader accounting concepts remain separate.

New comparative-report CLI revalidates both original ordered source trails and
exact issuer/currency/accounting contexts before calculating current/prior - 1.
SEC operands must share accession, original snapshot hash/time and filing date.
Both full operand facts and original collection attempts remain in JSON; Markdown
shows each arithmetic/missing result. Nonpositive prior bases produce no value.
No investment score/rank or general sector approval. Business-perimeter/accounting
policy comparability and special/unknown sector models still require review.
Gzip batch inputs and safe atomic report export are supported. Prior plans can
also be used for fresh ordered research-batch collection.

Recorded original-source replay: all 100 candidates considered; 80 companies
have comparison plans, 5 lack a matching literal prior-period pair and 15 are
deferred (12 without a verified annual context, 3 invalid original evidence).
347 current +347 prior facts accepted by actual adapter/resolver contracts;
Yahoo duration adapter returns local unsupported_field, SEC is valid, lower
sources stop unqueried. 334 arithmetic growth results; 13 nonpositive bases
remain unavailable. All original source observations preserved, replay cutoff is
current session time, ZERO new HTTP requests. This is recorded-source replay,
not a new live run, freshness acceptance or historical-vintage dataset. Original
100-candidate live acceptance limits from PR #7 remain unchanged. Evidence:
docs/evidence/comparative100/ (compressed full report/batches, exact query plans,
audit, Markdown, file hash manifest); raw responses reuse immutable PR #7 bundle.
Reproduce with README commands and scripts/verify_comparative_inputs.py.

Tests: 457/457 local unittest tests passed, Python 3.12.14, 47.615s (426
regressions +28 unit/CLI tests +3 real-recorded regressions). Coverage includes
52/53-week calendars, dates not inferred, stub/gap rejection, exact annual
accession, wrong identity/URL/future observation, ambiguous/conflicting values,
foreign currency, source-order/scope injection, zero/negative base, literal
semantic labels, precision/magnitude bounds, compressed CLI export/destination
collision and all 334 real-recorded calculations/694 input source references.
CLI status and git diff --check passed. Evidence: comparative-tests.json.
Initial new-test run found a duplicate test-helper argument (18 tests passed,
1 error); corrected the fixture construction; subsequent 28-test and full457
runs passed. No failed live API request or new access requirement this session.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/8
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/61ed2678b27d1133de7387ee7553341b7c4f22cf
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41474272724
GitHub Actions passed all 457 tests plus CLI status on Python 3.11/3.12/3.13;
all three job logs inspected (24.568/20.476/32.720 seconds). This is recorded
regression CI, not a new live run. The published tree
4210bf47d52e06da97183830abb4b9c64d93b211 exactly matched the locally tested tree.
All seven report artifact hashes also passed a separate integrity check.
Documentation follow-up CI is checked before merge; exact-head CI and final
merge SHA are recorded in PR #8 discussion.

Remaining blockers: no provenance-bound current market price/class-share inputs,
no accepted generic-sector scoring/eligibility path, only 83 common-share cover
matches in the original 100-candidate run, unresolved companies/financial fields.
MVP NOT COMPLETE; target 2026-11-04 remains an objective, not guarantee.
Next concrete code task: bounded Yahoo price adapter with exact class-symbol,
SEC issuer binding, currency and market timestamp/raw evidence; recorded tests
then live small-sample validation. Connect price/prior-period inputs to an
explicit generic-sector scoring hypothesis while leaving special/unknown and
insufficient issuers unranked. Complete 100 verified common shares before MVP
acceptance; no 500+ expansion, backtest or legacy work.

## 2026-11-02 — Unified live 100-candidate pipeline and portable proof (latest)

Branch: feat/mvp-live-pipeline, based on main a8eeba8362e520e5782b6c3075d23807757aa21e
(PR #6 merge). Main was fetched and clean; no open PRs at start, prior Actions
41436814684 successful. No concurrent source work observed. Legacy untouched.
Initial code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/547ba4ed4b8caca14e38a8f85371a6e489d6cae4
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/7
Initial 420-test PR CI run 41446482758 passed; final 426-test evidence CI passed as recorded below.

Completed v0.22.0: mvp-run wires fresh/cached SEC metadata, exact original annual
periods, bounded resumable Yahoo->SEC->Nasdaq->Finnhub fields, exact raw-reference
archive checks, sector review labels and JSON/Markdown report. Global renewable
run lease prevents conflicting writers; SEC clients share request pacing. Cached
metadata/documents/facts retain their original observation times. Missing annuals
are unattempted companies; explicit annual ends without a verified start support
only instant Assets/Liabilities, with duration jobs explicitly deferred. No fiscal
start is guessed. Nine literal fields include separate Revenues, ProfitLoss and
ProductiveAssets payments, never aliases for narrower definitions. All economic,
scope and investment approvals remain false; special/unknown profiles stay review.

REAL RUN, 2026-11-02: fresh SEC submissions completed for all 100 candidates.
98 original annual downloads attempted: 93 available source bodies, 88 explicit
annual periods, 83 registered common-share matches, 5 invalid-data source outcomes
and 2 no-annual-in-recent-window outcomes. First six-field run completed with
450 input facts and 151 arithmetic results; 482 public GET invocations, excluding
internal retries/private Finnhub transport. Original first-run report and batch
are preserved separately, including missing-data/provider attempts. This is a
candidate run, not approval of 100 active common shares or financial acceptance.

Expanded exact-field completion resumed existing checkpoints. Final result:
100 reported candidates, 98 companies with financial queries, 96 with at least
one contract-valid financial fact, 536 facts and 272 exact arithmetic results.
812 explicit field jobs: 536 collected and 276 pending_data. Ten companies lack
a verified annual start, so 70 duration-field jobs remain unattempted. SPCX/XOM
have no annual filing in the recent window and no financial query; TD/SNDK have
financial attempts but no accepted facts. No global data absence is inferred.
Current sector routes: 81 other-industry review, 10 bank signals, 3 insurance,
5 other finance/real-estate and 1 REIT signal. Zero scored/ranked companies.
Source/period/currency/accounting/observation/hash contracts are validated; this
is not independent economic-model or financial-statement acceptance.

A zero-new-document/zero-new-field rerun retained all 536 facts and 272 arithmetic
results with ZERO public GET calls. This is a same-state cached reproduction,
not a second fresh-source live run. All selected financial/identity/unit evidence
references resolve to exact raw observations. Portable proof: 553 observations,
109,703,028 gzip bytes split into 210 bounded parts. Every part, complete bundle
and reconstructed response body hash/count was verified. Evidence contains raw
public responses/URLs/original timestamps, not operational SQLite caches, headers
or credentials. Large JSON reports are losslessly gzip-stored with stored/raw
hash manifests. Evidence: docs/evidence/mvp100/, tests/fixtures/mvp100-sources/;
reproduce with README mvp-run/export commands. Source coverage is not a claim
that every issuer's statements were independently reconciled or model-accepted.

Failure/recovery: expanded completion hit sqlite3.OperationalError (readonly
write) after preserving at least 716 field checkpoints. New connection write probe and
financial integrity_check succeeded; cause not established, no permission change
needed. Confirmed no MVP process running, recorded/released only the exact orphan
financial lease, then resumed successfully. Recovery record is persisted. CLI
now reports safe typed SQLite errors rather than raw exception detail. Initial
publication assembly encountered nested runtime SQLite files; full data/ ignore
was added before staging/upload, and no operational database was published.
Staged diff check caught trailing blank lines in generated Markdown; the renderer
and report hash manifest were corrected before publication.
Report-stage zero network count was separated from actual collection GET counts;
first report's legacy zero counter refers to report generation only.

Tests: 426/426 local tests passed on Python 3.12.14 (400 regressions +14 pipeline/
recovery tests +7 portable-bundle tests +5 recorded-real-run regressions), 27.614s.
Offline fixture integration verifies pipeline, work bounds, exact period/identity,
lease conflict/release, zero-call resume and raw archive coverage. Real-recorded
regressions reproduce all 536 facts/272 arithmetic counts, verify report hashes,
all original source references and period deferrals, and assert missing scores/
no acceptance. Recorded replay in CI is not a new live run. git diff --check
passed. Test evidence: mvp-pipeline-tests.json. GitHub Actions run 41453428330 passed 426 tests plus CLI status on each Python
3.11/3.12/3.13; job logs inspected. CI is recorded replay, not a fresh live run.
Data/code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/40e586e9c1686a2533fa0e27d56171e4405a7fbd
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41453428330
Published tree ad9dcba5b14c340434be1f490588649b39496c2b matched the staged local
tree exactly. Full tree creation returned GitHub 422 timeout twice; incremental
15-entry tree batches succeeded with the same final hash. Documentation follow-up
CI is required before merging; final merge result is recorded in PR #7 discussion.

Remaining MVP blockers: only 83 common-share class matches (not 100 approved
active common shares), 2 unresolved annuals, 2 additional no-fact companies,
unaccepted generic-sector eligibility/scoring, missing required market-price/
comparable prior-period inputs. No fabricated scores and no MVP completion claim.
Next concrete code task: add provenance-bound market-price and prior-period
inputs plus a testable eligible generic-sector score contract; keep special/
unknown/insufficient issuers unranked and complete the 100 common-share selection
before acceptance. Broad sector taxonomy/backtests/500+ expansion remain deferred.

## 2026-11-02 — MVP priority reset and user-facing research report (latest)

Branch: feat/mvp-research-report, based on main ec0907754fff80027e7cdb0e2fb6dac0c09893e8
(PR #5 merge). Main fetched and clean; no open PRs; prior Actions 41433339549
successful. No concurrent main update observed. Legacy repository untouched.
PROJECT_BRIEF updated to the user's approved 48-hour usable-MVP objective,
target 2026-11-04 without guarantee. Full four-source acceptance, 500/1000/all-US,
comprehensive backtests and complete specialized models are deferred. User
usefulness confirmation is required after MVP acceptance before expansion.
No broad legal-taxonomy work was added in this session.

Completed v0.21.0: research-report CLI exports deterministic JSON and Markdown
from the actual resumable research-batch schema, requiring no network or key.
Report revalidates exact issuer, accounting definition, currency, period,
publication/retrieval cutoff, raw hash and first-valid source-attempt sequence.
Duplicate issuers cannot inflate company coverage; mixed periods or duplicate
fields cannot silently overwrite an operand. Malformed evidence invalidates the
affected company while other companies continue. Report files are atomically
replaced individually; input/output path collisions are rejected. Export exit
success is explicitly separate from MVP acceptance.

Reports show full original financial facts/source URLs/raw hashes/observed and
available timestamps, actual provider attempts (including unstarted/missing/
configuration states), exact calculation operands/formulas/values and explicit
score-component blockers. Six weights remain 20/20/20/15/15/10. No generic
sector approvals or numeric scores are manufactured: pending scope/model,
missing market prices, comparable prior periods and risk-model gaps remain
visible. Caller-injected score/scope approval cannot create a ranked company.
Out-of-scope companies never receive calculation/rank output.

Recorded eight-company example: 43 accepted contract-valid input facts, 17 exact
arithmetic results, 8 review-required companies and 0 scores/ranks. The extra
supplemental accounting fields in earlier diagnostic scripts are intentionally
not aliased into this six-field collection. Original cutoff is retained. No new
provider/financial HTTP request and no 100-company real run this session. This
is a usable report/export increment, not MVP completion. Evidence: mvp-report-
eight.json/.md. Reproduce with the README research-report command.

Tests: 400/400 local unittest tests passed on Python 3.12.14 (383 regressions +
17 new tests). CLI JSON/Markdown export and git diff --check passed. Evidence:
mvp-report-tests.json. Coverage includes recorded 43-fact replay, missing vs
unstarted, isolated invalid-company handling, wrong issuer/definition/period/
currency, future timestamps, missing hash, source-order/first-valid contracts,
coverage deduplication, scope injection and safe export destinations. No test
failure. GitHub Actions run 41436593541 passed 400 tests and CLI status on
each Python 3.11/3.12/3.13; logs inspected.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/6
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/8607815ea4c37f7ac0111238db923433d39db65d
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41436593541
Published tree 940f56e31f8529454c5a7244d84f70d870968935 matched the locally
tested tree. Documentation follow-up CI is checked before merging; final merge
result is recorded in the PR discussion.

Remaining MVP blocker: no 100-company live financial run, no accepted generic
sector scoring/model/scope path, no required market-price/prior-period inputs.
Next concrete code task: connect bounded live 100-candidate collection and
original-response archiving to one MVP command, reporting unresolved periods as
explicit unattempted jobs; then implement a testable generic-sector score model
with explicit required inputs/eligibility, leaving special/unknown issuers in
review. Continue highest-priority pipeline/report work before specialized models.

## 2026-11-02 — Positive original registration-cover evidence (latest)

Branch: feat/registration-legal-evidence, based on main bec07410ff367dd581a84a213d6e10172c073e7b
(PR #4 merge). Main fetched, worktree clean at start, no open PRs, prior Actions
run 41421991631 successful. No concurrent main update observed. radar-agent
untouched; no authorized archive API exposed.

Completed v0.20.0: a separate registration_legal_evidence path for literal
N-2/N-2/A/N-2ASR cover labels. Caller must specify disclosure date; same-day
start/end duration, issuer CIK and DocumentType plus EntityCentralIndexKey must
share a verified non-dimensional context. No annual FY focus or fiscal-year
start is inferred. The cover label is kept distinct from the EDGAR submission
form: a POS EX amendment may contain DocumentType=N-2. No EDGAR form code is
invented from that label. Wrong issuer/date/form/endpoint, future observation,
dimensional contexts and cross-context anchor joins fail closed.

Added narrowly verified registration boolean transforms: SEC boolballotbox maps
U+2610 to false, U+2611/U+2612 to true; XBRL 2020/2022 fixed-true/fixed-false use
constant semantics. Exact namespace binding is mandatory, including rebinding
rejection. Unsupported encoding/characters remain without value. Annual parser
behavior is preserved: it still does not guess unsupported transforms. Shared
literal disclosure decoder retains duplicate/conflict/missing/nil semantics and
raw source/context/text/format evidence. No economic, legal or scope approval.

New source validation: two official SEC issuer documents downloaded successfully
with bounded 15-second requests and 6,000,001-byte reads (42,312 and 63,681 bytes).
Both original responses are saved as deterministic gzip fixtures with exact
URL/SHA/retrieval time. This is fresh retrieval of existing disclosures, not proof
of current status. CIK 0001902649: context date 2026-08-21, DocumentType=N-2/A,
BDC reported true / registered closed-end flag false. CIK 0002031545: context
date 2026-10-01, DocumentType=N-2, BDC reported false / registered closed-end true.
Four literal flags reproduced from exact original bytes. Evidence:
registration-source-manifest.json, registration-legal-replay.json and
scripts/verify_registration_legal.py. These documents are legal-disclosure test
examples, not additions to the active-common-share universe or investment list.

Old eight-annual replay remains identical: zero reported targeted disclosures,
24 unknown fields. No old missing field filled by an unrelated registration.
No financial-value HTTP requests; two new issuer-document downloads. REIT
narrative extraction remains unsupported and legal-type coverage incomplete.
No 100-company financial acceptance or accepted sector model is claimed.

Tests: 383/383 local unittest tests passed on Python 3.12.14 (365 regressions +
18 new tests). Both replay scripts and git diff --check passed. Evidence:
registration-legal-tests.json. Coverage includes original SEC positive/negative
flags, namespace-bound ballot/constant transforms, absent vs false, duplicates,
wrong endpoint/CIK/form/date, future cutoff, dimensions, annual-vs-registration
separation and original hash/time retention. Exploratory import command lacked
PYTHONPATH and failed; corrected to PYTHONPATH=src. No regression/test failure.
GitHub Actions run 41433175246 passed 383 tests and CLI status on each Python
3.11/3.12/3.13; logs inspected.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/5
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/a4e9cfda46e2c20bc3a9cbe12d052954ec43cc74
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41433175246
Source tree 8df7e63e4ba13ecc8e5f2c34b7c7d7ece4cb3681 exactly matched the
locally tested tree. Documentation follow-up CI is checked before merge;
final merge evidence is recorded in the PR discussion.

Primary transform references checked 2026-11-02:
https://www.sec.gov/files/edgar/filer-information/specifications/xbrl-guide-2026-08-14.pdf
https://www.xbrl.org/Specification/inlineXBRL-transformationRegistry/REC-2020-02-12/inlineXBRL-transformationRegistry-REC-2020-02-12.html
https://www.xbrl.org/Specification/inlineXBRL-transformationRegistry/REC-2022-02-16/inlineXBRL-transformationRegistry-REC-2022-02-16.html

Next concrete task: obtain explicit REIT annual-report narrative evidence for
Welltower with issuer/period/source anchoring and review status, then connect
positive/unknown legal disclosures to auditable universe exclusion/review outcomes.
Keep scope approval separate and do not extrapolate old registration status.
All stage acceptance gates beyond the tested infrastructure remain incomplete.

## 2026-11-02 — Literal annual legal-status disclosures (latest)

Branch: feat/annual-legal-evidence, based on main 8f000e4fa319aeeb01bf153e0b66be436aa9556d
(PR #3 merge). Fetched main, clean worktree, no open PRs; prior Actions run
41417581200 succeeded. No concurrent main change observed. radar-agent untouched;
no authorized archive operation is exposed.

Completed v0.19.0: annual_legal_evidence extracts the literal SEC DEI
EntityInvCompanyType and CEF BusinessDevelopmentCompanyFlag /
RegisteredClosedEndFundFlag disclosures, independently and without legal/scope
approval. The old lookalike EntityInvestmentCompanyType is not an alias. Official
DEI/CEF 2026 schemas were downloaded as reference artifacts and retained with
URL/hash/download completion times; the actual DEI enum includes N-5 as well as
the literal token S-1 or S-3. Concept types and enum are checked against those
recorded primary-source schemas in tests. No made-up REIT taxonomy flag.

Evidence requires original annual HTML response at an exact issuer SEC Archives
URL, original raw SHA and aware retrieval/cutoff. DocumentType, FY focus and end
must establish one explicit non-dimensional issuer duration. Only disclosures in
those exact verified annual document contexts may supply values. Inline XBRL,
context and concept namespaces are checked; namespace rebinding, lookalike
inline elements and forged context identifiers cannot supply legal disclosures.
Source URL query/fragment and future retrieval are rejected. Source observations
are never relabeled as earlier vintage. This remains report-specific evidence,
not proof that a legal status persists to the present day.

Literal true/false/1/0 and exact investment-company enum values are retained.
Missing/nil remains unknown; conflicting duplicate values yield no value;
unsupported transforms/text/namespaces yield no value. Same-value duplicates
retain both evidence rows. Unknown continuations/exclusions/truncation fail
closed. No free-text guessing, company-name classification or SIC override.
Every legal/scope/investment approval flag remains false. REIT explicitly stays
unsupported_requires_document_review: its extraction is not completed.

Recorded replay: 8 original annual documents rehashed against existing evidence;
0 reported legal disclosures, 24 unknown tagged fields, 8 unresolved REIT fields.
This negative availability result is not evidence that these issuers are not
investment companies/BDCs/REITs. The tag-only annual approach is insufficient to
complete legal-type coverage. No new financial/issuer HTTP requests; only two
fresh official taxonomy-reference downloads. Evidence: annual-legal-replay.json,
legal-taxonomy-sources.json, scripts/verify_legal_evidence.py. Replay retained
original retrieval times. No new live legal or 100-company financial acceptance.

Tests: 365/365 local unittest tests passed on Python 3.12.14: 347 regressions +
18 new tests. git diff --check passed. Evidence: annual-legal-tests.json.
Coverage includes primary-schema contracts, true vs false vs unknown, duplicates,
exact enum tokens, obsolete tag rejection, dimensions/unrelated contexts,
namespace spoofing/rebinding, transform/nil handling, wrong issuer/form/endpoint,
future retrieval, original source provenance and withheld approvals. First
364-test run passed; final enum/dimensional/schema assertions passed at 365.
No test failure. GitHub Actions run 41421812078 succeeded with 365 tests and
CLI status on each Python 3.11/3.12/3.13; job logs inspected.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/4
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/54169db8a53b5e0ee2d2e240c9a7a491bdfde5cc
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41421812078
Published source tree 2db428352cac3483973a325d2ad1a8808ebf66f2 matched the
locally tested tree. Documentation follow-up CI must also pass before merge;
final merge evidence is recorded in the PR discussion.

Primary references checked 2026-11-02:
https://xbrl.sec.gov/dei/2026/dei-2026.xsd
https://xbrl.sec.gov/cef/2026/cef-2026.xsd
https://xbrl.sec.gov/cef/2026/cef-taxonomy-guide-2026-03-16.pdf

Remaining gates unchanged: live four-source acceptance, legal type, accepted
sector economics, valuation/risk and 100-company financial validation incomplete.
Next concrete task: acquire positive original BDC/closed-end registration examples
and add a separate disclosure-date-bound N-2 context path (not an annual-period
inference), plus explicit REIT annual-report narrative evidence requiring review.
Do not keep retrying absent annual tags or infer absence from missing disclosures.

## 2026-11-02 — SEC sector review routing and calculation guards (latest)

Branch: feat/sector-model-guards, based on main f444ec76ad535f499a5ea92ba48948cbbaf7f1cf
(PR #2 merge). Main fetched and clean, no open PRs at session start. Prior PR
Actions run 41411047536 succeeded across Python 3.11/3.12/3.13. No concurrent
source change observed. Legacy radar-agent untouched; no archive API exposed.

Completed v0.18.0: primary-response-bound sector review routing and a guarded
calculation entry point. SEC submissions response must have exact CIK/endpoint,
valid JSON/metadata, original raw hash and aware observation timestamp. Future
metadata and observations older than six hours fail closed in the guarded path.
SIC bank/insurance/6798 REIT signals receive distinct routes; other 67xx codes
receive investment-vehicle review without claiming BDC/fund legal status. Other
6xxx codes receive finance/real-estate review. Missing/malformed SIC is unknown;
other industries still require economic model validation. Neither issuer name
nor entityType=operating bypasses a financial SIC route. Untrusted source URLs
are not persisted as evidence. No aliasing of financial facts or source fallback
order was introduced. Existing calculate() remains arithmetic-only.

calculate_with_sector_guard keeps exact-input arithmetic and its provenance
separate from interpreted_value, which is withheld while no sector model is
accepted. Specialized routes require an appropriate model; unknown profiles
require evidence; other industries require model validation. All scope, generic
cash-flow eligibility, sector model support and investment flags remain false.
This is a routing/guard implementation, not accepted bank/insurance/REIT/BDC
valuation or generic FCF methodology. SIC alone is not legal-type approval.

Recorded replay: 100 original issuer responses rehashed against the existing
source evidence; 81 other-industry review, 10 banking signals, 3 insurance signals,
5 other finance/real-estate review, 1 REIT signal. Original observation times
were retained. These are recorded responses, not newly fetched current profiles.
All 64 exact calculation variants replayed: 24 arithmetic results, 40 without
complete exact operands; zero economic interpretations or investment approvals.
No new financial/provider HTTP requests, no 100-company financial acceptance.
Evidence: docs/evidence/sector-policy-replay.json and scripts/verify_sector_policy.py.
SIC route definitions were checked against the official SEC list on 2026-11-02:
https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list
The page is a reference for code meanings; broad routing ranges are our conservative
review policy, not a SEC-supplied investment or legal classification model.

Tests: 347/347 local unittest tests passed on Python 3.12.14 (329 regressions +
18 new tests); git diff --check passed. Test evidence: sector-policy-tests.json.
New coverage includes real recorded JPM/Chubb/Welltower/Goldman metadata, missing
and malformed SIC, banking/insurance/REIT/investment signals, issuer/endpoint
mismatch, duplicate JSON, stale/future timestamps, evidence preservation, exact
cash arithmetic separated from withheld interpretation and missing operands.
No test failures. GitHub Actions run 41417365684 completed successfully, with
347 tests and CLI status passing on each of Python 3.11, 3.12 and 3.13; logs inspected.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/3
Code commit: https://github.com/fatalvayn-dot/us-equity-research/commit/5a5d3989887d4f660cafef65275c457603f3fdcb
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41417365684
Source tree 165ec8c5572a6d3c3fad17f0380ff65047c9ab81 matched the locally tested
tree exactly. Documentation follow-up CI is checked before merge; the final
merge result is recorded in the PR discussion.

Remaining gates unchanged: four-source live acceptance (Finnhub unverified),
security legal type, economic sector models, valuation/risk and 100-company
financial acceptance are incomplete; no ranking/backtest/full-universe claim.

Next concrete task: extract explicit issuer-level SEC annual-document evidence
for investment-company/BDC/REIT legal status with context/period checks; preserve
unknown when absent or conflicting, then select and validate the first sector
model independently of scope approval. Do not infer BDC absence from SIC.

## 2026-11-02 — GitHub import after access became available (latest)

Target repository is now accessible with push/admin permission. Existing main
commit de31dcbeaf131ab641e58a2601ff5f4cc28bc191 contains the initial README only;
PROJECT_BRIEF and DEVELOPMENT_STATUS were absent. Open PR #1 was inspected at
7905bac948df1e10b4184c0bcabe2c65828ed42c. Its independent quality module and five
tests are preserved verbatim in this import; its branch was not overwritten.
No Actions runs were returned for either inspected commit. No concurrent main
change was observed before branching. radar-agent remains untouched because no
authorized archive API is exposed. Repository is already public; visibility was
not changed. No repository creation, force push or unrelated-root merge used.

Imported the complete tracked v0.17.0 checkpoint (3d0c9b07b14ce788d5875ed82919d72730331cc8),
recorded public response fixtures, original test evidence, project brief and
three-version Python CI workflow onto a feature branch rooted at existing main.
Operational SQLite caches, secrets, Git bundle and temporary files are excluded.
Prior local history remains in the existing checkpoint rather than replacing
the remote root. PR #1 provenance: https://github.com/fatalvayn-dot/us-equity-research/pull/1.

Tests: 329/329 local unittest tests passed on Python 3.12.14 (324 checkpoint
regressions plus 5 preserved PR #1 tests). This is an offline regression replay,
not a new live financial verification. GitHub Actions run 41410885189 completed successfully: Python 3.11, 3.12
and 3.13 each passed 329 tests and the CLI status check. Logs were inspected.
PR: https://github.com/fatalvayn-dot/us-equity-research/pull/2
Import commit: https://github.com/fatalvayn-dot/us-equity-research/commit/5ed373198f9462d2ca70cbeb36b0f81ec1861609
Actions: https://github.com/fatalvayn-dot/us-equity-research/actions/runs/41410885189
This documentation follow-up is checked separately before merging PR #2;
its final merge result will also be recorded in the PR discussion.

No new live requests or company acceptance. Stage 1 architecture/model/test
baseline is imported; stage 2 remains partial and sector economics, valuation,
risk, 100-company financial acceptance and all later gates remain incomplete.
The previous status entries describe evidence at the time of each local run;
their GitHub-access blocker is resolved by this import. Finnhub live validation
still lacks an existing configured key. No paid service or permission requested.

Failed transport attempt: git.chatgpt-team.site requested unavailable credentials.
Public GitHub fetch plus the authorized GitHub object/ref API succeeded instead.
Published tree 3312580b94f6bc0cd045bc126acdccecc2804594 exactly matched the
local tree tested above. No force push or authentication change was needed.

Next: add sector/profile model
eligibility using primary SEC metadata; unknown/bank/insurance/REIT/BDC profiles
must not acquire generic cash-flow interpretation or investment approval.

## 2026-11-02 — Traceable exact-input financial arithmetic (latest)

Branch: feat/traceable-calculations, based on local 4f899d6 checkpoint.
Code commit: e9761d0b1393c5d5a20152aec0742c1ff21dd957 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Fresh target metadata
returned 404; main, open PRs and Actions cannot be inspected. No repository-create/
archive operation exposed; radar-agent untouched. No push/PR/merge/Actions run;
remote evidence links unavailable. Version 15 retained ZIP passed all CRC checks
and its status matched the clean local baseline before branching. No concurrent
Git change observed. The prior truncated-ZIP issue is resolved for this baseline.

Completed v0.17.0: frozen eight-formula arithmetic registry distinguishes exact
NetIncomeLoss/ProfitLoss and contract-revenue/total-Revenues margins, OCF margins,
and cash after PP&E vs ProductiveAssets payments. No implicit alternate field,
calendar normalization, annualization, score threshold or owner-earnings label.
Caller specifies CIK, exact duration, currency and aware cutoff. Each operand
must match its literal field/accounting identity and FactRequest chronology,
including publication and original retrieval. A raw-source SHA is required.
Full input facts/provenance and semantic-review flags accompany results.

Typed no-value outcomes cover missing fields, invalid identity/definition/period/
currency, future observation/publication, missing source evidence, nonpositive
ratio denominators, unsupported negative payment sign and excessive magnitude.
Genuine zero payments and negative profit/cash arithmetic remain valid; nothing
is floored, filled or clamped. Ratio results are dimensionless, with input
currency retained separately; subtraction results retain currency. Decimal
precision is local and sufficient for exact large-value subtraction. No global
rounding state or financial provider fallback changes a calculation.

Recorded eight-company sample: 64 explicitly requested formula variants, 24
calculated_arithmetic_only results and 40 pending_data variants. The pending
variants lack the exact requested operands, including intentional alternative
accounting families; no replacement is attempted. All eight companies have
three available arithmetic results. Inputs combine the prior source-archived
facts and separately verified literal supplemental fields. No new financial
HTTP request or live-source acceptance run. Cutoff covers original observed
facts; this is not proof of historical-vintage/backtest eligibility.
Evidence: calculation-sample.json, scripts/verify_calculations.py. Complete
inputs, exact formula/date/currency/cutoff and original source hashes are retained.

Every calculation explicitly keeps sector_model_supported, scope_approved and
investment_approved false. This layer validates arithmetic and input contracts,
not sector economics, valuation, risk ratings, statistical prediction or a
100-point score. Cash after specified payments is not presented as a universally
complete FCF or owner-earnings definition. Sector dispatch/eligibility must be
validated before ratios can support investment interpretation. Existing source,
legal-type, missing narrower fields and AMZN direct-liability gaps are unchanged.

Tests: 324/324 local tests passed on Python 3.12.14 (309 regressions + 15 contracts).
Coverage includes exact ratio/cash arithmetic, real zero vs missing, negative
profit, denominator/sign guards, exact definition vs broader alias, cross-company/
period/currency isolation, future-data cutoff rejection, provenance requirements,
isolated Decimal precision and recorded-input reproducibility for all 24 results.
Synthetic known-answer arithmetic tests and recorded replay are not sector-model
acceptance or independent validation of economic usefulness. git diff --check
passed. Evidence: calculation-tests.json. No remote Actions execution.

Failures/limits: no test failure. Forty formula variants remain without numeric
outputs because their exact required fields are unavailable. The original five
narrow field gaps remain; no amount of supplemental arithmetic fills them.
Sectors/financial institutions/REIT/BDC-specific treatment, market-price valuation,
risk models and scoring are still absent. Existing GitHub/Finnhub configuration
blockers unchanged. No paid service, new access, real-money action or new user
operation requested. Archive delivery uses the verified unique-path builder;
retained-byte comparison occurs separately after this commit.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial and
four-source live acceptance pending. This is a stage-3 arithmetic prototype,
not accepted stage 3: valuation/risk/sector validation missing and prior gate
incomplete. No 100-company, active approved universe, scoring/backtest/full-universe
or final acceptance. Partial arithmetic success is not full-system completion.

Next concrete task: implement source-backed sector/profile eligibility and
calculation dispatch, explicitly isolating banks, insurers, REITs/BDCs and unknown
issuer types from generic cash-flow interpretation. Test profiles/readiness with
real saved SEC metadata and unsupported-sector cases before any economic score.
Continue affirmative fund/legal-type review, exact missing-field resolution and
bounded annual-source expansion. Keep all acceptance gates explicit.

---

## 2026-11-02 — Distinct accounting fields and immutable checkpoint recovery (latest)

Branch: feat/distinct-accounting-fields, based on local fe31d10 checkpoint.
Code commit: 1332a97561d8d46bebd24c4c92e55df47392d0b6 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Fresh target metadata
returned 404; main, open PRs and Actions cannot be inspected. No repository-create
or archive operation exposed; radar-agent untouched. No push/PR/merge/Actions;
remote evidence links unavailable. Worktree was clean before branching; no
concurrent Git edits observed.

Checkpoint issue: latest materialized version 14 ZIP and the canonical local
ZIP were both 27,687,574 bytes with ZIP header but missing/invalid central directory.
Their cause of truncation is not established. Latest ZIP contents could not be
compared with local status. Surviving Git HEAD fe31d10, source/evidence and prior
valid version 13 materialization remained intact; the prior ZIP CRC check passed
and all 296 baseline tests passed before adding new tests. Development continued
from that known local committed history, not from a guessed reconstruction of
corrupt bytes. Operational public evidence databases remain available separately.

Completed v0.16.0: immutable FieldSpec registry owns nine exact accounting fields.
Original revenue (ExcludingAssessedTax), net_income (NetIncomeLoss) and
capital_expenditure (PP&E payments) are unchanged. New independent names:
revenue_total→us-gaap:Revenues; profit_loss→us-gaap:ProfitLoss;
productive_asset_cash_payments→us-gaap:PaymentsToAcquireProductiveAssets.
SEC exact requests, CLI choices and explicit batch plans support them. No aliases,
summing or automatic equivalence to the narrower concepts were introduced.
Finnhub now explicitly rejects fields without a verified section mapping before
HTTP, preventing a new registry entry from falling through into a KeyError.
Yahoo/Nasdaq new fields remain explicitly unsupported; no unearned coverage claim.

Accounting readiness checks exact required names/definitions, instant/duration
shape and common issuer/end/currency/duration-start context. Mixed periods,
companies/currencies and incorrectly keyed facts do not become complete model
inputs. Missing narrower fields cannot be filled by broader facts in a mapping.
New definitions retain semantic-model-review flags. Even complete inputs are
model-validation-pending, with sector_model_supported and investment_approved false.
No sector valuation model, financial score or suitability approval was generated.

Recorded real-response verification: five new independently requested SEC fields
from four companies matched the exact same literal concepts in original annual
documents: NVDA Revenues and ProductiveAssets payments; GOOGL Revenues; AMZN
ProductiveAssets payments; AVGO ProfitLoss. This is a recorded-response replay at
original observation times, not a new live download. Yahoo returns unsupported,
SEC valid; deferred lower providers are never constructed. No new financial HTTP
request. Full facts include source, CIK, period, USD, filing/accession, original
observation/publication, accounting definition and raw-response hash. Original
filing URLs/hashes/timestamps/context evidence retained. Five prior narrower
fields remain pending; old sample stays 43/48. Supplemental 5/5 distinct values
must not be labelled as filling those five missing inputs or 100-company acceptance.
Evidence: distinct-accounting-fields.json and scripts/verify_distinct_fields.py.

Tests: 309/309 local tests passed on Python 3.12.14 (296 regressions + 13 contracts).
Coverage includes immutable registry, unchanged old definitions, explicit plans,
wrong-definition rejection, no alias fill, mixed company/period/currency context,
instant/duration mismatch, unsupported sources before HTTP, exact five original
matches and source stopping. git diff --check passed. Evidence:
distinct-fields-tests.json. Local tests are not Actions or live four-provider tests.

Added scripts/build_checkpoint.py to prevent upload-source path reuse: clean
committed worktree required, unique output directory, complete verified Git bundle,
known public SQLite backup/integrity checks, exclusive ZIP creation, full CRC and
commit-marker verification, plus external SHA-256 manifest. Final archive tests
and retained-copy verification happen after this status commit and are separate
from the 309 unit/regression results. Preserve the immutable upload path; verify
retained bytes before updating a convenience link. Do not infer ZIP health solely
from tests of the local Python source. Future sessions must retain this procedure.

Failures/limits: corrupt latest ZIP detected and explicitly retained as a failed
attempt; rebuilding from valid source/Git avoids silently propagating it. No test
failure. Only SEC bindings for the new literal concepts verified by recorded data;
other mappings and Finnhub live remain unaccepted. Broader labels do not establish
common-share profit attribution, tax or PP&E-only scope. AMZN direct total
liabilities still unresolved, arithmetic candidate unapproved. No new paid service,
privilege, credential exposure, real-money action or user request. Existing remote
and Finnhub configuration blockers unchanged.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial. No sector
model/scoring, 100-company financial acceptance, legal active universe, backtest,
full-universe or final acceptance. Partial new fields do not complete stages 3–8.

Next concrete task: consume explicitly selected accounting specifications in
sector-aware financial calculations, with exact-definition/period comparability
checks and no implicit alternate-field substitution. First implement and test a
small calculation model on the verified sample while keeping source/model gates
unaccepted. Continue affirmative legal-type review, AMZN liability-scope review
and bounded expansion from the 90 unstarted annual documents. Always build/upload
from a unique verified checkpoint path and validate the retained copy.

---

## 2026-11-02 — Original duration reconciliation and accounting-concept diagnostics (latest)

Branch: feat/original-concept-diagnostics, based on local 70c194c checkpoint.
Code commit: d16fa183f4399632e5702da5702496ef005fc74c (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Fresh target GitHub
metadata check returned 404; main, PRs and Actions cannot be inspected. No
repository-create/archive operation exposed; legacy radar-agent untouched.
No push/PR/merge/Actions execution; remote evidence links unavailable. Version 13
checkpoint matched clean local status before branching; no concurrent change found.

Completed v0.15.0: isolated original iXBRL concept inventory and duration checker.
It requires literal standard concept identity, CIK, exact start/end or instant,
non-dimensional context and explicit USD unit/namespace. Known numeric transform
namespaces, Decimal scale/sign, strict grouping and precision are validated.
Conflicting context/unit IDs, missing IDs, nil/dash, unsupported presentation,
unknown transform namespaces or competing values cannot silently yield a number.
An unsupported requested-context duplicate cannot be hidden by one parseable fact.
Absent concept, dimensional-only, period/scope mismatch and unsupported numeric/unit
cases remain distinct. Diagnostic alternatives never enter the resolver as
request-equivalent facts. No accepted data value or scoring rule was changed.

Actual original-response replay: all 27 previously collected duration values
(revenue/net income/operating cash flow/capex) for the eight-company sample matched
exact original annual facts. Of 32 duration requests, five remain uncollected;
there are zero numeric mismatches and zero unresolved original comparisons for
the 27 collected values. Combined with the previous 15 instant balance matches,
42 of the 43 collected sample values now have direct original-document numeric
matches. The remaining AMZN direct Liabilities check remains unresolved. These
are numeric checks, not complete financial/model/legal-type acceptance.
Evidence: original-concept-diagnostics.json, archived annual fixtures, exact source
URLs/hashes/original retrieval dates included. No new financial HTTP request was
made: all diagnostics reuse previously recorded original source bytes and dates.

The five gaps are now distinguished using original contexts: NVDA does not
present the requested ExcludingAssessedTax revenue or PP&E-only cash capex concepts
in the original annual document; it does present literal Revenues and
PaymentsToAcquireProductiveAssets facts. GOOGL's requested ExcludingAssessedTax
revenue appears only in dimensional contexts; consolidated Revenues is separate.
AMZN has ProductiveAssets payments, not the requested PP&E-only concept. AVGO
has ProfitLoss, not the requested NetIncomeLoss. Exact candidate amounts/context
IDs/taxonomy identities are retained, without asserting semantic equivalence or
replacing the five pending fields. This is not proof of global data absence;
other unqueried sources or custom taxonomies may contain additional evidence.

AMZN balance diagnostic: original LiabilitiesAndStockholdersEquity minus original
StockholdersEquity gives 406977000000 USD, equal to the collected Nasdaq amount.
Both operands are direct exact non-dimensional USD instant facts for 2025-12-31.
The result is explicitly an arithmetic candidate requiring scope/mezzanine review,
not a disclosed us-gaap:Liabilities fact, approved derivation or cleared original
Liabilities match. Missing potential components are never assumed zero. Prior
15/16 direct balance report remains unchanged; no retroactive success label.

Tests: 296/296 local tests passed on Python 3.12.14 (280 regressions + 16 new
contracts), including exact scale/sign/precision, dimensional/foreign-issuer
isolation, no alternate-concept mapping, contradictory and unsupported duplicates,
nil/continuation/unit/transform rejection, namespace/ID integrity, instant/duration
separation, full eight-original-source replay and unaccepted arithmetic candidate.
git diff --check passed. Evidence: concept-diagnostic-tests.json. No Actions or
new live financial/source acceptance claimed.

Failures/limits: no test failure. Five requested fields remain pending by design
because alternative concepts are not established equivalents. AMZN direct total
remains unresolved despite matching arithmetic candidate. Only constrained USD
US-GAAP numeric transforms are supported; IFRS/custom taxonomies, continuations,
long transition periods, legal type and sector models still require work. Current
collected count remains 43/48. No API quota/error response was fabricated as absence.
Existing remote/Finnhub configuration blockers unchanged; no new user action,
paid service, permission, secret exposure or real-money operation.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial. Four-source
live acceptance/Finnhub and broad mappings remain pending. No 100-company financial,
active approved universe, sector-model/scoring/backtest/full-universe or final
acceptance. Original numeric matches do not complete stages 3–8.

Next concrete task: introduce explicitly distinct accounting field specifications
for consolidated Revenues, ProfitLoss and ProductiveAssets cash payments, without
aliasing them to the existing narrower fields. Test/provider-bind them with source
provenance and sector-model readiness rules before using them in analysis. Review
AMZN liability scope/mezzanine evidence before any approved derived liability.
Continue bounded annual-source expansion and affirmative fund/legal-type checks.

---

## 2026-11-02 — Exact raw financial response archive and original balance checks (latest)

Branch: feat/raw-response-archive, based on local 49484a2 checkpoint.
Code commit: 39953494066d7f2fc6c3bf49342dbb5045c623b5 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Fresh target metadata
check returned 404; main, open PRs and Actions remain inaccessible. No repository
create/archive operation exposed; radar-agent untouched. No push/PR/merge/Actions
executed; remote evidence links unavailable. Version 12 checkpoint matched clean
local status before branching. No concurrent local changes were observed.

Completed v0.14.0: ResponseArchive stores content-addressed raw public response
bytes plus separate exact URL/hash/original-time observations in transactional
SQLite. Integrity is checked on read and duplicate writes; timestamp-specific
lookup cannot substitute a later observation. ArchivedTransport captures successful
bounded unauthenticated responses without request headers. Authenticated clients,
non-public origins and credential-bearing query names are rejected before I/O.
Archive write failure now has distinct evidence_error status, not API_ERROR.
Finnhub/authenticated capture is not accepted or silently enabled.

Optional archive wiring preserves lazy Yahoo→SEC→Nasdaq→Finnhub resolution and
first-valid stopping. ArchivedCompanyFacts records original disk/memory SEC
snapshots too, with no artificial retrieval refresh or extra HTTP request.
The legacy/default resolver behavior is retained when no archive is supplied.
Scripts export content-addressed compressed bodies and complete observations;
no API credential or request header is in these artifacts.

Actual live ordered sample: fresh financial collection for the same eight
companies again yielded 43 collected/48 requested fields, five pending as before.
All 43 accepted facts now have exact archived main financial response, identity
and (where required) unit evidence at the original observation instants. Nineteen
public observations exported with raw bytes. Original SEC cached observations
were imported without changing their timestamps; Yahoo/Nasdaq current responses
were captured as requested. This proves coverage for this new run, not retroactive
recovery of every missing raw byte from prior runs. Financial report retains its
actual pre-release policy version; final package is v0.14.0. No numeric/scoring
rule or missing-data standard was relaxed to obtain coverage.
Evidence: archived-eight-financial.json, financial-response-{manifest,coverage}.json.
All-reference coverage is true for 43 facts; this is not 43 independent filing
value checks, a historical availability database or financial model acceptance.

Independent original annual iXBRL balances: 16 Assets/Liabilities comparisons for
eight companies, 15 exact Decimal matches and one unresolved original-concept
check. AMZN Liabilities (Nasdaq collected 406977000000 USD, 2025-12-31) could not
be extracted by the narrow original us-gaap:Liabilities parser. This is invalid_data
in the original-check path, not a proven numeric mismatch or an accepted match.
No accounting-identity reconstruction, tag substitution, zero or invented value
was used. Exact original source URL/hash/time/fixture accompanies each check.
Evidence: eight-original-balances.json. Five added companies now have limited
original balance evidence; income/cash-flow, legal type and sector model checks
remain unaccepted. Independent comparison reuses existing filing bytes and does
not query lower-priority financial providers after a successful field result.

Tests: 280/280 local tests passed on Python 3.12.14 (267 prior regressions + 13
contracts). Coverage: restart/exact-time retrieval, body deduplication/integrity,
credential/origin/header exclusions, archive failure classification, cached SEC
capture without network/time refresh, every exact response reference for 43 facts,
and separate unresolved balance result. git diff --check passed. Evidence:
raw-response-tests.json. No remote Actions or final acceptance run.

Failures/limits: one original-concept check unresolved as above; five financial
fields still lack exact accepted values and Finnhub remains unconfigured/live
unverified. Failed HTTP response bodies are not captured; authenticated-source
capture needs separate handling and is deliberately unavailable. Archive is an
evidence store, not provider freshness cache or a point-in-time/backtest database.
Existing GitHub/Finnhub configuration blockers unchanged. No paid service, new
permission, real-money action or new user requirement.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial. All
100-company, legal active-universe, sector-model, scoring/backtest/full-universe
and final gates remain unaccepted. Eight-company collection and 15 matches do
not complete stages 3–8. No partial success is labelled full completion.

Next concrete task: investigate original AMZN liability disclosure and the five
unresolved exact-tag fields with explicit accounting-definition/unit evidence.
Extend original-filing numeric checks beyond instant balances, keeping unsupported
or custom taxonomies separate. Continue bounded annual-source expansion from the
90 unstarted documents and affirmative fund/legal-type corroboration; preserve
acceptance order and do not fabricate scores for incomplete companies.

---

## 2026-11-02 — Resumable annual documents and eight-company financial run (latest)

Branch: feat/resumable-filing-documents, based on local a4ec919 checkpoint.
Code commit: 8ca29c40c2c4e3af8967cd7c90187a243bf78e80 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Target metadata freshly
returned 404; main, open PRs and Actions cannot be inspected. Repository-create
and archive operations remain absent; radar-agent untouched. No push/PR/merge/
Actions occurred; remote evidence links unavailable. Version 11 checkpoint matched
the clean local baseline before branching; no concurrent local change observed.

Completed v0.13.0: FilingStore/DocumentRunner with exact issuer/filing/path/date
validation before network I/O, raw-byte/source-hash/original-time SQLite checkpoints,
six-hour freshness and a bounded new-request budget. Atomic per-document outcomes
are versioned and saved separately from raw sources. Current parsers recompute
from cached bytes; no old derived success silently bypasses changed code. Same-file
renewable leases block concurrent work and expired-owner writes. KeyboardInterrupt
keeps earlier committed sources/outcomes; hard kills may require lease expiry.
Missing annual metadata, unsupported formats, unstarted jobs, source errors and
independent period/share parser outcomes remain separate. Failed HTTP outcomes
are persisted but not reused as successful raw sources.

Actual original annual collection: 3 existing source fixtures were imported with
original hashes/times, then 5 new annual reports were downloaded. The eight
companies are NVDA, AAPL, MSFT, GOOGL, AMZN, AVGO, META and TSLA. All eight yield
explicit annual period pairs and exact common-share contexts. Immediate repeat
with max-new-documents=0 reused 8 raw sources, made zero transport GETs and
recomputed both parsers. Full 100-candidate queue remains visible: 8 source
checks, 90 annual documents not started, 2 without annual in recent metadata.
No legal/fund-type approval follows from those eight common-title checks.
Evidence: annual-document-{batch,resume}.json and content-addressed source fixtures.
New-document count measures GET invocations including failures, excluding internal
HTTP retries; unqueried documents are never marked attempted.

Real financial collection using explicit annual periods: 48 field requests for
8 companies; 43 collected and 5 pending. Sources of accepted facts: SEC 37,
Yahoo Assets 5, Nasdaq 1. Every fact retains exact issuer/date/definition/unit,
source URL/hash and observation/publication provenance. Pending fields: NVDA
revenue/capex, GOOGL revenue, AMZN capex, AVGO net_income. In all five, SEC exact
tag/period observations were absent, Yahoo/Nasdaq unsupported and Finnhub not
configured. This is unresolved data, not proof that all sources lack it. No zero,
substitute tag, invented score or complete-company approval was supplied.
The financial CLI returned exit 2, as expected for pending fields.

Immediate financial resume reused all 48 outcomes, with 0 new fields and 0 HTTP
GETs under a guard that would raise on any request (no substitute responses).
Original evidence times retained. Evidence: annual-eight-financial{,-resume}.json,
eight-financial-resume-proof.json and annual-eight-plan.json. The five missing
outcomes use the existing short retry delay; they are not permanent exclusions.
Eight SEC original response bodies/hashes/times are retained in expanded fixtures.
Expanded Yahoo/Nasdaq facts have URL/hash provenance, but not every new raw body
was captured during this run; complete raw replay coverage for those observations
is a next task. No independent original-filing numeric reconciliation for the
five added companies is claimed. This is collection evidence, not financial-model
or real 100-company acceptance.

Tests: 267/267 local tests passed on Python 3.12.14 (253 regressions + 14 new
contracts), including bounded restart, interruption, corrupt/stale source cache,
persisted typed 429, active lease/expired writer rejection, path/origin/future
validation, missing metadata vs unsupported document, no scope promotion, eight
recorded source replays and 48-query plan readiness. git diff --check passed.
Evidence: document-checkpoint-tests.json. No remote Actions run.

Failures/limits: no new offline test failure. Five unresolved financial fields
and the unconfigured fallback remain as described. Original bytes are retained
for all annual sources and SEC snapshots; expanded Yahoo/Nasdaq raw coverage
still incomplete. Document failure outcomes are diagnostic, not a retry scheduler;
transport failure retries use the existing bounded transport. Separate database
files do not share a lease. Existing GitHub/Finnhub-key blockers unchanged; no
new user action, paid service, privilege or real-money operation requested.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial. Finnhub
live, broad source mappings and full source replay remain unaccepted. Stages 3–8,
100-company financial validation, legal active universe, sector models/scoring,
backtests/full-universe/final acceptance remain unaccepted. No partial result is
labelled complete.

Next concrete task: add durable raw-response capture for expanded Yahoo/Nasdaq
observations and independent original-filing numeric checks for the five added
companies. Investigate the five exact-tag gaps without substitution assumptions.
Continue annual-document collection with bounded new work from the remaining
90 records, retain legal-type/fund/sector uncertainty, and build the verified
100-company sample only after source/model acceptance gates pass.

---

## 2026-11-02 — Original annual duration contexts (latest)

Branch: feat/annual-period-contexts, based on local 30a8736 checkpoint.
Code commit: 9fca96df1b8ed3e3bb4986a71842e77913b9ef83 (local only).
Final checkpoint commit is recorded in delivery CHECKPOINT.txt. No remote
commit/PR/Actions links exist. Target metadata freshly returned 404; main, PRs
and Actions remain inaccessible. Repository-create/archive operations are still
not exposed; radar-agent untouched. Version 10 checkpoint matched clean local
status before branching. No concurrent local changes were present.

Completed v0.12.0: exact annual duration evidence from original filing contexts.
Requires non-dimensional issuer CIK, exact annual document type, FY focus and
matching DocumentPeriodEndDate in the same duration context. One unique explicit
start/end pair required; competing starts, missing starts, quarterly focus, wrong
identity, nil/truncated/future-mismatched contexts and durations over 550 days
remain unsupported. No fiscal start is calculated from a calendar or report end.
Multiple equivalent contexts can corroborate the same pair. Inline English date
normalization is shared with the registered-security parser.

Fixed an observed nested nonNumeric bug: an untracked inner CurrentFiscalYearEndDate
closed the tracked outer DocumentPeriodEndDate too soon, losing its year. A fact
stack now retains parent/child text correctly. Unsupported continuedAt/exclude
content fails rather than being guessed. The existing three quarterly filing
regressions remain successful. This remains a narrow evidence parser, not a
complete XBRL engine or a fund/legal-type classifier.

Real requests: three original annual HTML filings were freshly downloaded from
submission-derived www.sec.gov archive URLs; hashes, retrieval instants and full
compressed bytes retained. NVDA 10-K: 2025-01-27 to 2026-01-25; AAPL 10-K:
2024-09-29 to 2025-09-27; MSFT 10-K: 2025-07-01 to 2026-06-30. Context starts
are explicit and match the prior three-company extraction's annual starts.
These are the same three sample companies, not three additional accepted firms.

Initial live parse: three period contexts, zero registered-share matches; the
nested-date truncation caused invalid_data in cover validation. Original outcomes
are retained in annual-filings-live.json. After correction, replaying those same
recorded bytes with original provenance yielded three exact period pairs and
three registered common-share matches, with zero additional HTTP requests.
Corrected replay is separate: annual-filings-replay.json. No new live request is
implied by that replay. No source was relabelled or fiscal date fabricated.

Prepared annual-three-plan.json with explicit durations for income/cash-flow and
instant dates for Assets/Liabilities. All scope statuses remain pending. No
financial value requests were executed in this run; no new four-provider or
100-company financial acceptance. No fund exclusion, sector model or investment
suitability follows from a common-share title/document period.

Tests: 253/253 local tests passed on Python 3.12.14 (239 prior regressions and
14 new contracts), including explicit week-calendar starts, same-context FY,
wrong issuer, nil/dimensional/truncated content, competing starts, unsupported
continuation, nested date text, three original annual documents and an exact
six-field plan with instant/duration separation. git diff --check passed.
Evidence: annual-context-tests.json. These are not remote Actions results.

Failed attempts and limits: initial nested date parse invalid_data retained and
fixed as above. Only three of 98 annual-document candidates were requested; the
other 95 were not queried. Two earlier candidates still lack base annual records
in the recent submissions window. Legal fund/BDC/REIT classification and broad
registered-class/foreign-accounting support remain unresolved. Over-550-day
transition periods and unsupported inline transformations require later work.
Existing remote and Finnhub-key blockers unchanged. No paid service, new access,
secret exposure or real-money action. No PR/push/merge/Actions execution occurred.

Acceptance: stage 1 offline verified/remote CI pending. Stage 2 partial; Finnhub
live and broader financial mappings still unaccepted. Annual sample evidence
does not complete stages 3–8 or a 100-company financial test. Active approved
universe, sector models, scoring/backtests and final acceptance remain pending.

Next concrete task: extend bounded annual-document evidence collection to the
remaining candidate queue with persisted per-document outcomes/reuse, and add
primary fund/legal-type corroboration. Use the validated period pairs to collect
financial facts via the existing ordered resolver, retaining missing/unsupported
foreign and sector cases; keep acceptance gates and scope approvals separate.

---

## 2026-11-02 — SEC submissions and registered-share evidence (latest)

Branch: feat/sec-submissions-evidence, based on local e5ba25c checkpoint.
Code commit: 2a2cd8d53f60fb306af9f249348ba6696a9adcf6 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. No remote commit/PR/Actions
links: target metadata freshly returned 404; main, open PRs and Actions could not
be inspected. No repository-create/archive tool exposed; legacy project untouched.
No remote push, PR, merge or Actions execution. Version 9 checkpoint matched the
clean local baseline before branching; no concurrent local changes were present.

Completed v0.11.0: bounded SEC submissions adapter with exact CIK/origin checks,
strict complete column alignment, duplicate accession rejection, explicit annual
report-end selection, safe primary-document URLs, raw entity/SIC labels and
original source bytes/hash/time. Six-hour SQLite metadata cache persists original
observations across restarts. Corrupt entries refresh safely. Additional history
pointers are counted but not queried; recent-window absence is not global absence.
10-K/20-F/40-F kept distinct; amendments do not create a new annual period. Legacy
non-HTML documents are labelled unsupported, never fed to an HTML parser.
Acceptance time labels are preserved raw, never used as intraday/backtest truth.

Added a narrow original-filing cover parser: exact issuer, document date/type,
and same-context registered symbol/common-title/exchange evidence, including
share-class contexts. DEI namespace is checked; supported inline English date
transformation is explicit. Non-common notes/preferred/depositary/units sharing
a ticker cannot supply common-share evidence. Raw checkbox labels are retained
without interpreting their rendered glyphs as booleans. This is corroboration,
not fund exclusion, legal-type approval, sector-model approval or a scope grant.

Real metadata collection: all 100 candidate CIK responses were downloaded and
retained as compressed fixtures on 2026-11-02. First pass: 99 parsed and TTE
invalid_data due to a legacy .paper document in older recent-window history.
After the narrow unsupported-format correction, repeated collection used 99
original-observation cache entries and one new TTE transport GET. All 100 then
matched exact symbols/CIKs; 98 have explicit annual report-end dates. Two have
no base annual in the returned recent window; they remain unresolved and older
pages were not tried. No annual start or reporting currency was inferred.
Evidence: sample100-submissions-{first-pass,live}.json and 100 raw fixtures.
This is metadata validation only; no new 100-company financial values or source
financial acceptance. Entity type operating/other and SIC descriptions are raw
labels; BDC/REIT/fund distinctions need further primary evidence/model review.

Prepared an unapproved 98-company/196-instant-query draft using only the explicit
annual ends. USD is a requested unit, not inferred reporting currency. Duration
starts remain unknown, two candidates remain queued, all scope statuses pending.
No draft financial query was executed in this run. Evidence:
sample-annual-end-plan.json, scripts/prepare_annual_end_plan.py.

Registered security corroboration: existing AAPL/MSFT/NVDA quarterly filing bytes
were replayed; all three yielded one exact common-share title/symbol/exchange
match. MSFT notes sharing its ticker were excluded from the common-title join.
Exact quarterly dates: AAPL 2026-06-27, MSFT 2026-09-30, NVDA 2026-07-26.
These differ from prior annual balance-sheet comparison dates. Original source
URL/hash/retrieval/fixture provenance is included in registered-share-replay.json.
No new live filing download or additional company financial acceptance is claimed.

Tests: 239/239 local tests passed on Python 3.12.14 (209 regressions + 30 new
contracts). Coverage includes source identity, column drift, unsafe documents,
future periods, unsupported legacy files, exact-end annual selection, snapshot
cache restart/expiry/corruption, per-class cover joins, wrong issuer/date/form,
inline dates, nil/conflicting facts, three original filings, all 100 recorded
metadata responses and the 98-company instant-only plan. git diff --check passed.
Evidence: submissions-tests.json. Local tests are not Actions or final acceptance.

Failed attempts: TTE legacy paper metadata initially rejected; fixed and retried
with new response, retaining first-pass evidence. Initial cover trial used annual
comparison dates against quarterly documents and was rejected; corrected to each
document's explicit quarterly date, never relabelled annual. Network collection
continued independently of this parser work. No fabricated zero, secret, paid
service, new privilege or real-money action. Existing remote/key blockers unchanged.

Acceptance: stage 1 offline verified/remote CI pending; stage 2 partial (Finnhub
live still unverified; limited field coverage). All 100 still require legal-type
corroboration; 98 report ends are not a completed financial analysis. Stages 3–8,
100-company financial acceptance, scoring/backtests/full universe remain unaccepted.

Next concrete task: collect bounded original annual-document evidence for the
candidate queue, corroborate registered common classes and fund/legal-type flags,
and extract explicit fiscal start/end pairs from appropriate filing contexts.
Retain foreign-accounting/financial/REIT/BDC cases for sector-specific treatment.
Then execute exact-period financial batches with missing-data reconciliation;
do not mark stage 4 accepted before preceding source/model acceptance gates.

---

## 2026-11-02 — Primary listing evidence for the 100-candidate queue (latest)

Branch: feat/listing-scope-evidence, based on local 15dbb18 checkpoint.
Code commit: 0a48728484ec062d218c6c6bb3b20e8e9336e753 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt. Remote commit/PR/Actions
URLs unavailable; no remote push, PR, merge or Actions execution occurred.

Session checks: target repository metadata freshly returned 404. Main, PRs and
Actions cannot be inspected. Available GitHub tools still lack repository-create
and archive operations; radar-agent remains untouched. Library version 8 status
matched the clean local baseline before the separate feature branch was opened.
No concurrent local change was present. Existing repository/Finnhub-key blockers
are unchanged and do not prevent this concrete offline/live code work.

Completed v0.10.0: explicit validated HTTP Accept media type (JSON default,
text/plain for directories, HTML optional), official Nasdaq Trader HTTPS mirror
fallback, exact-source URL/hash/time preservation and separately recorded attempts.
Fallback stops after the first valid parse. Otherlisted's observed empty legacy
seven-field footer is accepted narrowly; eight-field data rows stay strict.
Fund terms in the issuer portion of a name now remain pending classification,
even when its security suffix says Common Stock.

Added scope.audit_sample and opt-in live/offline replay script. Sample symbol/CIK,
ETF/test flags, primary exchange, vendor-provided aliases, SEC identity, source
freshness and ambiguity are checked separately. Stale exclusions are not promoted
to current scope decisions. Complete listing evidence remains legal-type pending;
no approved scope, financial acceptance or investment score can be emitted.

Actual live requests on 2026-11-02: FTP-host HTTPS files still returned 503.
Official www.nasdaqtrader.com/dynamic/SymDir endpoints initially returned 406
with application/json. The same explicit endpoints succeeded with text/plain.
Nasdaq-listed response: 5,616 rows, sha256 b160a2f2814e5df68d7e414fba70f808f7ad3d20cbbdd167a8a2e38a10044168.
Other-listed response: 7,670 rows, sha256 ee0a872edece98430f3ba5a1ed6e9c683d7a1bb4b2980bdc9743c6995f264398.
Fresh SEC directory retrieval also succeeded; exact original response bytes,
URLs/timestamps and attempt outcomes are preserved in scope-primary-snapshots.json
and compressed fixtures. Both file creation labels are 1030202618:01 (2026-10-30),
with no timezone inferred. They satisfy the explicit four-calendar-day freshness
policy at the 2026-11-02 observation; intraday tradability is not verified.

All 13,286 listing rows were retained and partitioned: 4,886 common-share
candidates, 3,245 excluded instruments, 405 pending classification, 266 pending
identity, 37 test issues and 4,447 out-of-scope-exchange rows. Candidates are not
an approved active common universe. All 100 unique-CIK sample candidates matched
positive listing flags and SEC identity; all 100 remain
listing_evidence_complete_legal_type_pending. Fund legal status and affirmative
share-class corroboration are still required. No financial requests were made
for the additional 97 candidates in this run; no 100-company financial acceptance.

Tests: 209/209 local tests passed on Python 3.12.14 (193 regressions + 16 contracts).
New tests cover Accept/header injection, both source endpoints and stopping,
malformed primary fallback, strict legacy footer variant, full recorded directory
partition without lost rows, 100 exact identities, stale/colliding/mismatched
scope and fund-word quarantine. Offline replay at the recorded observation time
matched the live sample and partition counts. git diff --check passed. Evidence:
scope-tests.json, sample100-scope-audit.json, sample100-scope-replay.json.
No synthetic fixture is counted as live-source evidence. No remote CI run.

Failed attempts retained: primary endpoint 503, initial mirror 406, and first
full otherlisted parse invalid_data because the vendor footer has one fewer
empty column than its data/header. The parser was corrected only for that
observed case, then both live files and recorded-response tests passed. No
missing data was fabricated or replaced by zero. No credential or paid service.

Acceptance: stage 1 remains offline-verified/remote CI pending. Stage 2 remains
partial (Finnhub live unverified and limited financial mappings). Stage 4 is not
accepted: listing prechecks are not full financial validation. Stages 3–8,
scoring/backtest/full universe/final acceptance remain unaccepted.

Next concrete task: add SEC submissions/annual-filing evidence for legal issuer
and registered common-share class, with fund/BDC/REIT distinctions retained and
unknown evidence quarantined. Extract explicit fiscal periods for the remaining
97 candidates from validated source records, then prepare bounded financial
collection. Do not infer legal type from ETF=N or fiscal dates from a calendar.

---

## 2026-11-02 — Resumable multi-company evidence runner (latest)

Branch: feat/resumable-batch, based on local 3de8418 checkpoint.
Code commit: b7a4bfc8acff78df20d3c273ccd0cab0bc07c615 (local only).
Final checkpoint commit is in delivery CHECKPOINT.txt; remote commit/PR/Actions
links unavailable. No GitHub push, PR, merge or Actions run occurred.

Completed: v0.9.0 SQLite per-field evidence checkpoints, exact-query/policy keys,
original-observation TTL, short missing/error retry delay, checksum plus semantic
validation, bounded new work, interruption recovery and owner/expiry write leases.
Added explicit-date research-batch plan/CLI with atomic JSON output and lazy
identity/provider construction. Source failures and identity/configuration
failures stay typed; exception text and credential objects are never persisted.
Out-of-scope work is skipped. Scope-approved status is not implemented; complete
facts never imply an approved security, score, or 100-company acceptance.

Tests: 193/193 passed on Python 3.12.14 (173 regressions + 20 new contracts).
Coverage includes persisted restart, KeyboardInterrupt, expiry based on original
observation, checksum/semantic corruption, concurrent/expired writer rejection,
policy change, source failure isolation, exact plans and zero-work CLI behavior.
A synthetic 100-company/200-field test verifies bookkeeping only. No synthetic
company is counted as real validation. git diff --check passed. Evidence:
docs/evidence/batch-tests.json. Local tests are not remote Actions.

Real execution: the CLI processed 18 exact-period queries for AAPL/MSFT/NVDA.
First bounded run saved 3 fields; resumed run reused those 3 and processed 15.
Results: 16 collected, 2 pending (NVDA exact revenue and capex absent). Yahoo
was called for Assets; valid existing SEC disk snapshots were reused for SEC
financial fields. This run does not claim fresh SEC financial HTTP downloads.
First run made 2 transport GET calls, second 3. The immediate third run reused
all 18 saved outcomes with zero new fields and zero transport GET calls,
including zero identity-directory requests. Two pending outcomes remain pending
and retry after five minutes. All three reports returned exit 2 as expected.
Evidence: batch-three-{bounded,resumed,reused}.json, batch-resume-live.json.
Measurement counts HttpTransport.get invocations, not internal HTTP retry attempts.
No Finnhub financial network call or key was available/used.

Prepared a deterministic 100-unique-CIK audit queue from recorded Nasdaq screener
and exact SEC ticker joins. Explicit common/ordinary name hints select candidates;
they are not legal-class, ETF/fund, test/active or current listing proof. All 100
remain scope-pending, 3 have previously checked exact financial periods, 97 do
not. No 100-company financial test has run. Reproducible script and hashes:
scripts/prepare_sample100.py, docs/evidence/sample100-audit-queue.json.

Session checks: target repository metadata still 404; main, open PRs and Actions
cannot be inspected. No repository-create/archive operations exposed; legacy
radar-agent unchanged. Restored version 7 checkpoint matched local clean baseline
before branching; no local concurrent work was present. Existing remote/key
configuration blockers persist, with no new user action requested.

Acceptance: stage 1 offline-verified, remote CI pending. Stage 2 partial; Finnhub
live validation and broader source coverage remain unaccepted. Three-company
field/resume evidence is not completed financial analysis or a verified active
universe. Stages 3–8, including real 100-company acceptance, remain unaccepted.

Failures/limits: no test failure in this run. Two genuine exact-period/tag gaps
remain; no zero or substitute tag inserted. Batch field cache is current-evidence
only; not a point-in-time backtest. Same-file leases do not coordinate separate
checkpoint files; a hard kill can require lease expiry (15 minutes). Financial
models/scoring and sector-specific acceptance are still absent. Operational
checkpoint DB is preserved separately inside delivery archive; provider raw-cache
files are not included, so expired evidence may require new source requests.

Next concrete task: verify affirmative active listing/common-share/ETF/test
exclusion evidence for the 100-candidate audit queue using primary-source free
directories or filing corroboration; keep unresolved names quarantined. Fetch
and retain explicit fiscal-period evidence for remaining candidates, then run
bounded batches and reconcile missing fields. Do not label stage 4 complete
before earlier financial/source acceptance gates and real validation pass.

---

## 2026-11-02 — Nasdaq balance sheets and ordered research CLI (latest)

Branch: feat/nasdaq-financials, based on local 6b8f357 checkpoint.
Code commit: 757df68e4997e842c51129f76db1d9f7dbf3442d (local only; GitHub URL unavailable).
Final checkpoint commit is recorded in delivery CHECKPOINT.txt.

Completed: Nasdaq Financials API adapter for exact-date Total Assets and Total
Liabilities, with separate official per-stock unit-page validation. Explicit
visible USD Thousands evidence drives Decimal multiplier 1,000; '$' alone is
never a currency/scale proof. Added safe numeric/period/duplicate/missing handling,
unit/API/identity URL/hash provenance and separate timestamps through SQLite.
Extended the narrow original iXBRL instant checker to Liabilities; Assets wrapper
and prior regressions retained. No income/cash-flow start date or EPS scale inferred.

Added lazy four-source wiring and research-fact command. Provider factories,
transports and Finnhub environment configuration are touched only when reached
in Yahoo→SEC→Nasdaq→Finnhub order. An invalid lower-priority factory cannot block
an earlier success. Configuration failures remain distinct from data absence.
The CLI verifies identity before financial collection and emits source attempts,
cutoff and facts; it does not emit investment scores or approval.

Tests: 173/173 passed on Python 3.12.14. New coverage: 14 Nasdaq financial and
five lazy pipeline tests, including source-unit captions, symbol/period/currency,
no guessed zeros, exact original filing replay, cache provenance, lower-source
stopping and bad credential factory isolation. Diff checks passed; no test failed.
Evidence: docs/evidence/nasdaq-financial-tests.json. Remote Actions not run.

Real verification: AAPL, MSFT and NVDA Nasdaq JSON and their official financial
HTML pages fetched successfully. API values lack explicit unit scale; all three
pages explicitly declared USD Thousands. Six instant values (Assets/Liabilities)
matched original SEC filing contexts after scaling, with exact report dates
retained (AAPL 2025-09-27, MSFT 2026-06-30, NVDA 2026-01-25). Unit/header/source
checks and all original response bytes are recorded in
nasdaq-financial-live.json and the six compressed Nasdaq fixtures. These are
three limited company balance-sheet checks, not full financial analyses.

Live end-to-end CLI: AAPL research-fact returned Yahoo period_mismatch → SEC valid
and 359241000000 USD Assets for 2025-09-27. It stopped before Nasdaq/Finnhub
financial client construction; valid SEC disk snapshot reused. Identity metadata
lookup is distinct from a lower-priority financial query. Sanitized output:
docs/evidence/ordered-cli-live.json. No Nasdaq period was calendar-aligned to Yahoo.

GitHub: target metadata fresh check still 404. Main/PR/Actions inaccessible;
no remote push, PR or merge. Creation/archive capabilities remain absent; legacy
project untouched. Worktree clean and Library version 6 matched local status
before branching. Existing repository/key configuration actions are unchanged.
No new paid service, access permission or real-money action requested.

Acceptance: stage 1 offline-verified/remote CI pending. Stage 2 partial: SEC
sample financials, Yahoo Assets and Nasdaq two instant fields have live sample
evidence; Finnhub still lacks existing-key runtime configuration/live response
acceptance. Whole Nasdaq/whole-source financial models not accepted. Active
common universe, 100-company, financial models/scoring, backtest, expansion and
final acceptance remain unaccepted. Later stages are not marked complete.

Limitations: Nasdaq supports only two instant fields. No publication timestamp
in the payload; availability uses completed observation evidence. Distinct
API/unit times remain preserved. Memory TTL only for Nasdaq; persistent cache,
filing-triggered refresh and broader mappings pending. Unit captions cannot be
reused for EPS/ratios or other currencies/pages. SEC/Finnhub/Nasdaq still require
sector-appropriate financial model validation. Directory HTTP 503 and legal
fund/activity corroboration gaps remain; discovery rows are not approved scope.

Next concrete task: build a resumable multi-company evidence/readiness runner
with explicit scope status and per-field missing/unsupported/error results.
Start from the three verified samples, then prepare a 100-company sample with
positive listing/common-share identity evidence and separate unresolved scope
queue. Persist completed observations and avoid re-querying accepted source
facts or lower-priority providers. This is coverage/preflight, not 100-company
acceptance until scope, sources and financial checks are actually met. Retry
transient Trader directory access later, and run Finnhub real validation when
its existing key is configured. Import onto target main through feature PR/CI
when available, without force-pushing unrelated local history.

## 2026-11-02 — Finnhub reported-financial contracts (latest)

Branch: feat/finnhub-reported, based on local cb06e2e checkpoint.
Code commit: 5a4ef5b1440cf85c4f63ad1aa8b6a9b022837238 (local only; no GitHub URL).
Final documentation checkpoint is recorded in delivery CHECKPOINT.txt.

Completed: existing-key configuration via FINNHUB_API_KEY/FINNHUB_TOKEN,
credential-hidden repr/conflict validation, Finnhub-only token header transport,
no credential-bearing source URLs, echoed-token body rejection and typed
access/quota errors. Added reported-financial adapter contracts for six exact
GAAP concepts, CIK/period/unit/frequency/filing validation, explicit unsupported
unitless/segmented/scaled records, conservative availability and memory caching.
Added finnhub-fact CLI with no-network not_configured response when key absent.
Prepared a manual GitHub Finnhub single-field workflow using the target repo
FINNHUB_API_KEY secret; inputs are quoted via environment variables and output
is sanitized. YAML was parsed and checked locally; workflow has NOT run remotely.
The strict per-concept array parser is a contract prototype, not a verified
current API report shape: the vendor report schema is loosely typed.

Tests: 154/154 passed on Python 3.12.14, including 21 new synthetic Finnhub/header/
configuration/CLI/priority/cache/provenance/period tests and all prior source
replays. Diff checks passed. No unit test failed. Diagnostics now exit nonzero when
no valid fact is collected, so access errors cannot yield a green smoke job.
Final runtime code commit: 43b288e4eac1f0811e50e3c59d0370c39445f98a. Test evidence:
docs/evidence/finnhub-tests.json. Production runtime still has no added dependency.
Official SDK/OpenAPI references were reviewed; a temporary dev script inspected
the schema, without copying the SDK into the project.

Real preflight: neither supported environment variable is configured in this
execution environment. Finnhub network calls=0, transport_created=false,
status=not_configured, confirmed_absent=false. Evidence:
docs/evidence/finnhub-preflight.json. Do not describe this as a failed network
request, an absent financial metric, an account without a key, or live acceptance.
The user's prior key may exist elsewhere; no legacy secret was read, copied,
printed or requested in plaintext. An existing key must be made available to
this new project's runner before real Finnhub validation can happen. No paid
subscription or new permission was requested or enabled.

Other live checks: both Nasdaq Trader files retried once with bounded HTTP and
still returned HTTP 503. Safe URL/status/reason evidence is in
nasdaq-directory-retry.json. Treat as transient and keep the previously separate
6,954-row discovery snapshot; do not promote it to active-common-share acceptance.

GitHub: target metadata fresh check remains 404; main/open PR/Actions inaccessible.
No remote push, PR or merge. Creation/archive capabilities remain unavailable;
legacy project untouched. Worktree was clean; Library version 5 matched local
status before branching. Existing repository blocker has not changed.

Acceptance: stage 1 offline-verified/remote CI pending. Stage 2 remains partial:
SEC small-sample financials, Yahoo Assets, Nasdaq discovery and Finnhub synthetic
contracts. Finnhub live/account response and Nasdaq financial connection are
unaccepted. Active common universe, 100-company, financial models/scoring,
backtest, expansion and final acceptance (stages 3–8) remain unaccepted. No
investment score, recommendation, valuation or trade produced.

Limitations: Finnhub's live statement row shape, entitlement and units cannot
be established without the existing key in this runner. Contract parser rejects
unsupported legacy maps instead of guessing currency/scale. Memory TTL only;
Finnhub disk cache and filing refresh pending. Naive acceptedDate is not guessed
as UTC; conservative filing-date availability remains. Token header support is
confirmed in the official SDK, but this run performed no authenticated call.

Next concrete task: implement a bounded Nasdaq financial-statement fetcher and
inspect real period/currency/scale/issuer metadata. Add field mapping only where
that evidence is sufficient; preserve unsupported/unconfigured states elsewhere.
Retry transient Trader files on a later run and corroborate active/common/fund
scope before the 100-company sample. When an existing Finnhub key is accessible,
run a small real reported-financial reconciliation and adjust the strict parser
from observed evidence, without upgrading services. Do not ask for a new key or
new permission when an existing runner configuration suffices. Import onto target
main via a feature PR/CI when available, never force-push unrelated root history.

## 2026-11-01 — Nasdaq discovery and universe contracts (latest)

Branch: feat/nasdaq-universe, based on local 28d98db checkpoint.
Code commit: 6ff7771419446159ab80a46466f23709f04f2c45 (local only, no GitHub URL).
Delivery CHECKPOINT.txt records the final documentation checkpoint.

Completed: strict Nasdaq Trader listed/otherlisted directory parsers, source
footer/date/provenance retention, documented exchange and flag handling,
conservative instrument-name rules, exact SEC identity/exchange corroboration,
cross-directory collision protection and exhaustive row partitioning. Unknown
types/flags/identity stay pending. No final active Security is fabricated from
membership/name evidence; candidates still require independent scope checks.
Added bounded, pagination-checked Nasdaq screener discovery adapter and CLI.
Added safe enumerated HTTP/DNS/TLS/network/timeout diagnostics with HTTP codes.

Tests: 133/133 passing on Python 3.12.14, including the original financial/live
fixture regressions, 16 Trader parser/universe contract tests, discovery count/
pagination/duplicates/schema bounds, real 6,954-row replay, padded symbol
collision checks, error sanitization and CLI configuration guard. Diff checks
passed. Evidence: docs/evidence/nasdaq-tests.json. No remote CI result exists.

Real data: Nasdaq public screener returned 6,954 records; complete count and
unique-symbol checks passed. 6,560 symbols matched SEC exactly; 394 remain
unmatched (not silently discarded). Raw ETX/ECC symbols had ASCII padding;
trimmed only the surrounding padding while retaining raw_symbol and original
bytes. Response source label was 'Last price as of Oct 29, 2026'; this is not
verified listing freshness. Snapshot URL/time/SHA: nasdaq-discovery-live.json;
compressed full response: tests/fixtures/nasdaq-discovery-diagnostic.json.gz.

Real blockers/failures: both Nasdaq Trader files failed on the web directory
and documented file-host HTTPS paths. A diagnostic file-host retry, after
improved error reporting, identified HTTP 503. Nasdaq screener API worked as a
separate weaker fallback; no IP/header/auth circumvention was attempted.
First full screener parse rejected two padded symbols, and one replay test
failed. Diagnosed the saved raw response, implemented reversible ASCII trim
with normalization-collision rejection, then the complete 133-test suite passed.
No field value, period date or share-class punctuation was guessed.

GitHub: target metadata still 404. No main/PR/Actions inspection, remote push,
PR or merge possible. Creation/archive tools remain unavailable and legacy repo
unchanged. Local worktree was clean; Library version 4 matched local status
before branching. Existing repository blocker is unchanged; no repeated request.

Acceptance: stage 1 offline-verified, remote CI pending. Stage 2 remains partial:
SEC small sample + Yahoo Assets + Nasdaq discovery; Nasdaq financial extraction
and Finnhub are not accepted. Trader file access remains unverified. The public
screener lacks explicit exchange, ETF/test flag, activity and security-type
metadata, so none of its 6,954 rows is automatically a verified active-common
share. The complete active US universe is NOT accepted. 100-company and stages
3–8 remain incomplete. No score, valuation, ranking or trade was produced.

Limitations: Trader name rules create candidates, not legal fund-type proof;
funds may use common-share descriptions. No complete halt/delisting or historical
universe dataset. Screener labels/total counts do not solve those gaps. Its
symbol padding normalization preserves raw evidence. Nasdaq financial data is
still absent from the field resolver, explicitly unconfigured rather than tried.

Next concrete task: add Finnhub provider contracts and explicit existing-key
configuration with sanitized access/quota handling; probe only if already
configured, without buying services or granting new access. Also implement a
small Nasdaq financial-statement adapter only if period/unit/identity evidence
is sufficient. Retry transient Trader files on a later run; do not substitute
screener discovery for active-common-share acceptance. Reconcile pending scope
and SEC identities before building the 100-company research sample. When target
repo exists, import onto main via feature PR and CI, without force-pushing the
unrelated local root history.

## 2026-11-01 — Yahoo Assets and ordered live fallback (latest)

Branch: feat/yahoo-sec-fallback, based on local 4c7e9fc checkpoint.
Code commit: 522f003ee07d53a2f014bef1d122f123e471bb46 (local only; no GitHub URL).
Final checkpoint commit is recorded in delivery CHECKPOINT.txt.

Completed: Yahoo annualTotalAssets adapter with exact date/currency/symbol and
fresh SEC symbol/CIK binding. Facts retain vendor field, Yahoo response checksum,
identity proof URL/time/hash and conservative first-observed availability.
Yahoo duration and other financial concepts explicitly report unsupported_field.
Added period_mismatch status for same-month wrong-day observations. Successful
Yahoo snapshots are reused in memory; identity proof survives SQLite roundtrip.

Fixed live collection chronology: the earlier fixed-cutoff API rejected newly
fetched responses when retrieval followed request creation. Added cutoff-free
FactQuery and resolve_current: prepare only the next source, set cutoff after
its response, validate, and stop before preparing later sources on success.
The fixed historical FactRequest path never advances its cutoff. SEC adapter
and SEC diagnostic CLI use the live preparation boundary without eager lower
priority source fetches. Existing historical protections remain tested.

Tests: 106/106 passed on Python 3.12.14. Tests cover first-valid stopping before
SEC prepare/fetch, cutoff timing, unchanged fixed historical cutoff, provider
failures, period mismatch, identity evidence, currency/numerics, unsupported
fields, cache reuse and full three-case recorded Yahoo→SEC integration replay.
Original SEC/filing regression evidence is retained. Diff checks passed.
Evidence: docs/evidence/yahoo-tests.json and docs/evidence/yahoo-sec-live.json.

Real validation: three Yahoo requests succeeded. AAPL Yahoo date 2025-09-30 did
not match requested SEC period 2025-09-27, and NVDA similarly had a different day;
both fell back to SEC. MSFT matched exact date 2026-06-30 and stopped at Yahoo.
All three numeric Assets values matched earlier original-filing checks. SEC
fallback used existing valid disk snapshots, with zero additional SEC HTTP
requests. This validates three Assets cases, not a complete company analysis
or every Yahoo financial field. Original response bytes are in the Yahoo *.gz
fixtures with date/URL/hash in the evidence report.

Failed attempts/corrections: raw GitHub-source browsing returned DisabledError;
the upstream GitHub page worked. The initial live-report comparison used string
representations, falsely flagging MSFT scientific versus integer formatting as
a mismatch; corrected to Decimal equality and covered by real-response replay.
No source values were changed. AAPL/NVDA period differences were deliberately
not corrected, calendar-aligned or silently accepted. No unit test failed.

GitHub: target repo fresh metadata check still 404; main/PR/Actions inaccessible.
No remote push, PR or merge. Creation/archive tools remain absent; legacy repo
untouched. Local worktree was clean and Library version 3 matched status before
branching. Existing repository blocker is unchanged, not a new user request.

Acceptance: stage 1 offline-verified/remote CI pending. Stage 2 partial: SEC
small-sample financial extraction plus Yahoo Assets with ordered fallback;
Nasdaq/Finnhub and broader Yahoo mappings pending. 100-company and stages 3–8
remain unaccepted. No score, ranking or investment recommendation produced.

Limitations: Yahoo endpoint is undocumented; no credential/cookie/proxy bypass
was used. Only assets supported; no inferred duration start, accounting alias
or calendar date adjustment. Yahoo publication time is unknown, so retrieval
is used as first-observed availability. Yahoo cache is memory-only; SEC retains
its six-hour disk cache. Identity requires a fresh SEC snapshot (one day).
No complete live universe or historical vintage dataset has been accepted.

Next concrete task: implement Nasdaq source integration and verify active
common-share universe metadata without admitting ETFs/funds/warrants/preferred
or unknown instrument types. Test source error handling and record real endpoint
results. Then extend exact Yahoo mappings only with reliable period/definition
evidence; keep unsupported fields explicit and verify Nasdaq/Finnhub before
calling stage 2 complete. Import checkpoint onto target main via feature PR
when repository becomes available, without force-pushing unrelated history.

## 2026-11-01 — SEC companyfacts and source-filing reconciliation (latest)

Branch: feat/sec-companyfacts, based on local 6aae3302 checkpoint.
Code commit: 8b72d157b7fcc1678a42d07f2ce3c0c0dde0384c (local only; GitHub URL unavailable).
Final checkpoint commit is recorded in the delivery archive CHECKPOINT.txt.

Completed: six exact US-GAAP financial mappings, instant/duration and currency
validation, filing accession/date/raw SHA provenance, precise Decimal JSON,
conservative availability, current-vintage historical rejection, and atomic
six-hour company snapshot disk/memory cache with integrity verification.
Existing field resolver preserves Yahoo priority and reports it unconfigured
in SEC-only diagnostics. Added sec-fact CLI and SQLite filing-metadata roundtrip.
Added narrow original-iXBRL Assets verifier and compressed recorded fixtures.

Tests: 88/88 passed on Python 3.12.14, including original regression suite,
period/unit/identity/future/missing/unsupported handling, cache restart/expiry/
corruption, priority tests, replay of three full companyfacts snapshots and
three original filing documents. Diff check passed. Cached live-data CLI check
passed without another SEC download. Evidence: docs/evidence/companyfacts-tests.json
and docs/evidence/sec-fact-cli.json. No failed test attempt in this session.

Live data: AAPL, MSFT and NVDA companyfacts retrieved successfully. Exact selected
periods yielded 16/18 requested monetary fields; two NVDA annual concepts
(revenue excluding assessed tax and the selected property/plant/equipment cash
payment tag) had no exact observation. No substitute, zero or fabricated value
was introduced. Assets for all three companies matched their original SEC
iXBRL filing contexts. Some contexts are comparative balances in later 10-Qs;
these are identified by the actual accession, not mislabeled as original 10-Ks.
Other extracted fields have NOT been independently reconciled to original filings.
Timestamps/URLs/hashes/values are in docs/evidence/companyfacts-live.json;
original response/document bytes are in tests/fixtures/*.gz. There are three
limited real-data checks, not three fully accepted company investment analyses.

GitHub: new repository metadata again returned 404. Main/PR/Actions unavailable;
no remote branch, push, PR or merge. Creation/archive capabilities remain absent.
Legacy project untouched. Local worktree was clean before branching and current
Library version 2 matched its status file, so no divergent checkpoint was used.
Previously reported repository action remains unchanged; no repeated request.

Acceptance: stage 1 offline-tested/remote CI pending. Stage 2 partially
implemented: SEC directory plus financial extraction verified on a small sample;
Yahoo/Nasdaq/Finnhub financial adapters are still pending. All four sources are
not accepted. Stages 3–8, 100-company acceptance and final system completion
remain unaccepted. No score, valuation or investment recommendation produced.

Limitations and unsuccessful lookups: two exact NVDA annual fields unresolved;
only three Assets values independently checked. No general XBRL engine, no
IFRS/financial-sector model, no tag-equivalence guessing, no exact intraday SEC
acceptance timestamp, no historical vintage dataset. Filing date is conservatively
mapped to the next day at 05:00 UTC. Cache refresh uses TTL or explicit refresh;
filing-triggered invalidation and conditional GET remain pending. These limits
must not be interpreted as financial distress or exclusion from the universe.

Next concrete task: implement and test the first-priority Yahoo financial
adapter with exact issuer/period/definition provenance and explicit access/quota
failure classification; verify on a small real sample, then integrate ordered
Yahoo→SEC fallback. Keep unconfigured sources explicit. Evaluate unresolved
NVDA concepts using documented semantic mappings, without silently substituting
incompatible tags. Retain SEC asset reconciliation as regression evidence.
When the repo is available, import onto its main in a feature branch, run CI,
open PR and merge verified work without force-pushing unrelated local history.

## 2026-11-01 — SEC identity and HTTP transport (latest)

Branch: feat/sec-identity-transport, based on local 8bbd132 checkpoint.
Code commit: 07155884e4c3d81c604293dcd13c5f3faad9cbea (local, no GitHub commit URL available).
Documentation checkpoint hash is recorded in archive CHECKPOINT.txt.

Completed: HTTPS source-host restrictions, redirect refusal, identifying
User-Agent, per-socket timeout and between-read deadline checks, 2 requests/sec
in-process shared limiter, bounded retries/response sizes, Retry-After handling,
access/quota/timeout/API failure separation and sanitized errors. Added strict
SEC directory schema/identity parser, exact class-symbol matching, checksums,
CLI lookup, and real-response replay fixture.

Tests: 60/60 passing, Python 3.12.14. Evidence:
docs/evidence/sec-transport-tests.json; original 37 regression tests retained.
Unit/synthetic integration + full recorded-response replay passed. Diff check
passed. Remote CI has not run. First transport test run 58/58; CLI and
recorded-response tests increased the final total to 60/60. No failing tests.

Real validation: direct Python HTTPS succeeded at 2026-11-01T17:56:42Z.
SEC returned 522,995 bytes and 10,430 directory entries. AAPL, MSFT, NVDA,
BRK-B CIK identities checked against expected identifiers. Raw response checksum
and results: docs/evidence/sec-directory-live.json. Original response:
tests/fixtures/sec-directory-recorded.json. The SEC's own access policy and
schema were checked on its official site before implementation. No financial
metric was collected. These 10,430 entries are NOT an active-common-share count.
Security type and active status are not inferred from the SEC directory.

GitHub: fresh new-repository check still returned 404. Creation/archive tools
remain unavailable; main, PRs and Actions cannot be inspected for this target.
No remote push, PR or merge. Previously reported repository blocker is unchanged;
no repeat user action request. Legacy repository untouched. The workspace
was clean before the new branch; no other local changes were detected.

Stage 1 remains offline-verified with remote CI pending. Stage 2 has one
live-tested identity adapter, not four accepted financial connections.
Financial-model, 100-company, score, backtest, expansion and final acceptance
stages remain incomplete. Financial companies validated: 0.

Limitations: socket-operation timeout is not a hard wall-clock process kill;
read deadline checked between buffered reads. Share the same limiter across
concurrent SEC clients; independent processes need central orchestration.
The directory is not guaranteed complete/accurate by SEC and needs independent
listing/type corroboration. Current snapshot is dated, not a historical universe.

Next concrete task: implement SEC companyfacts ingestion and canonical
accounting-tag/period/unit mappings with fixture tests. Connect the existing
first-valid resolver without skipping Yahoo priority; add a controlled live
metric reconciliation for a few known CIKs, clearly short of the 100-company
acceptance gate. Also integrate filing-aware caching to prevent repeated full
downloads. When target repo becomes available, import onto its main in a feature
branch, run CI and create a normal PR without force-pushing unrelated history.

## 2026-11-01 — offline foundation checkpoint

Branch: feat/auditable-foundation. Repository target: fatalvayn-dot/us-equity-research.

### Completed

Inspected the provided starter ZIP and retained its seven regression tests.
Added packaging metadata, immutable identity/fact/request models, exact
accounting-period/currency/identity matching, publication/retrieval cutoffs,
ordered provider resolution with typed failures, SQLite accepted-fact cache,
score weights/readiness policy, CLI status, architecture/scope/resume docs,
and a GitHub Actions test matrix. Tests: 37/37 passed on Python 3.12.14,
including synthetic resolver-to-cache integration. CLI status and diff check passed.
Evidence: docs/evidence/foundation-tests.json. Fixture tests are not live evidence.

### GitHub and commits

GitHub connection succeeded. get_repo returned 404 for the new repository;
owner repository listing returned only radar-agent. The connected tools expose
neither repository creation nor archive-setting operations; gh CLI is absent.
No new repository main, PR or Actions results could be inspected. No remote
branch, PR, commit push or merge occurred. Foundation commit: 0cbdc14db5862a9dd721f2dd598ed1187301f535 (local only).
Final checkpoint commit is recorded in CHECKPOINT.txt in the delivery archive. The archive includes a Git bundle.

radar-agent remains private, unarchived and unchanged by this session. Admin
permission was visible, but no available archive operation was exposed.

### Acceptance gates

1. Architecture/models/test infrastructure: offline tests passed; remote CI pending.
2. Four live connections: not implemented/accepted.
3. Financial models: not implemented/accepted.
4. 100-company real test: 0 companies; not started.
5. Scoring/ranking: weights only, no scores.
6. Historical testing: protective cutoff only, no backtest.
7. 500/1,000/full universe: not started.
8. Final regression/performance/live acceptance: not accepted.

### Failed attempts and limitations

- New repository metadata: 404; cannot distinguish nonexistent from inaccessible
  with absolute certainty. Accessible repository inventory contains only old repo.
- Initial Library attribute application omitted workspace_path; corrected with
  complete required fields and succeeded. Starter content was preserved.
- One documentation patch was rejected before writing due to duplicate README
  operations; reapplied as valid separate operations.
- No real network financial response was requested. No live source was counted
  as connected or tested. No numerical acceptance threshold is validated yet.
- Cache is standalone; incremental provider integration and revision tracking pending.
- Original core API is deprecated and must not feed the new live pipeline.

### Next concrete task

Create the private target repository with an initial README using an available
repository-creation operation, then import this checkpoint into a feature branch.
Run CI, open/review PR and merge only after verification. If creation remains
unavailable, ask only for repository creation; preserve completed local work.
Next code task: implement a bounded, rate-limited HTTP transport and SEC issuer
mapping adapter with recorded-response contract tests, then run real identity
checks. Full-source connection acceptance follows only with real evidence.

### Scheduled continuation

The previous development automation was paused successfully. A separate enabled
hourly US Equity development automation was created successfully, using timezone
Africa/Mogadishu. New task: 6ae7781d799c8191a98d1442d0d6ec58. Its prompt
references persistent checkpoint libfile_c2f0ce03b15481918f6006f57cf4e7aa.
No future run has been observed yet. Each trigger is a separate session, not
continuous execution. Suppress identical blocker notifications. Repository
creation remains the only requested user action; offline development can continue.

## 2026-11-24 — Skor modeli v3: etiketli alternatif tanımlar (NVDA/AMZN/GOOGL ilk adım)

Kök neden (canlı run 45178797946 ve özgün 10-K denetimi): NVDA sözleşme geliri ve PP&E alımını yayımlamıyor; yalnızca `Revenues` ve `PaymentsToAcquireProductiveAssets` var.
Karar (sahip onaylı): `operating-sector-research-batch-v3`. Zorunlu kavram yoksa ve yalnızca o zaman, `revenue`→`revenue_total`, `capital_expenditure`→`productive_asset_cash_payments` kullanılır.
Her kullanım satırda `alternate_definitions` ve `alternate_definitions_used_not_equivalent_to_required_concepts` ile etiketlenir; büyüme önceki yıl aynı kavramla hesaplanıp SEC ile doğrulanır; zorunlu kavram varsa alternatif yok sayılır.
v2 (`ACTIVE_MODEL_VERSION`) davranışı değişmedi; üretim replay raporları aynı. Beşli akış (`unified_us_five_scoring.py`) v3 kullanır.
Kapsam dışı (sonraki PR): AMZN literal `Liabilities` yok (türev etiketli taşınacak), GOOGL A/B/C sınıf değerleme modeli (B, A ekonomik hakkına endeksli varsayım). Bu PR'dan sonra beklenen canlı sonuç: NVDA skorlanabilir, AMZN ve GOOGL hâlâ puansız. Canlı doğrulama merge sonrası run'da yapılır; yatırım onayı yoktur.

## 2026-11-24 — Tavsiye defteri ve sonuç doğrulaması

`src/equity_research/advice_ledger.py` + `scripts/advice_ledger.py`: hash zincirli, yalnızca ekleme; `AL` katılım doğrulanmadan reddedilir; sonuç kıyas endeksine göre, ±1 puan belirsiz bandı; 25'ten az örnekte oran yok. 11 birim test. Henüz kayıt yok; ilk kayıtlar skorlu şirketlerden ve günlük özetin fiyat gözlemlerinden eklenecek. Günlük veri toplama zaten `adaptive-analyst-daily.yml` ile GitHub Actions'ta çalışır.

## 3 Aralık 2026 — Fresh100 puansız satır onarımı doğrulandı

PR #228, güncel head `9700052aea4c90a0210236b3dc1bc929436e16c0`: üretim skor raporundaki dört puansız satırın (XOM, VLO, GEHC, CAVA) kaynağını mevcut değerleme `price_check.evidence` veya `source_observations` URL/SHA kanıtından bulacak şekilde düzeltildi. İş akışındaki onarım komutunun satır devamları tek ters eğik çizgiyle bitiyor; YAML ayrıştırmasında kabuk komutu doğru birleştirildi.

Canlı run #8’in özgün artifact girdileri kullanılarak ağsız yerel replay yapıldı. Dört sembol ön puan aldı; sonuç 8 tam + 92 ön = 100 puan, 0 puansız oldu. Aynı kabul komutu 100 satırı ve aday SHA-256 `da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34` eşleşmesini doğruladı. Bu yerel replay canlı kabul değildir; run #8’in özgün canlı sonucu 8 tam + 88 ön + 4 puansız olarak kalır. Odaklı yerel testler 12/12 geçti. PR’ın önceki head’i `f98b587` için 3.11/3.12/3.13 CI başarılıydı; yeni belge ve tek-seferlik run isteği eklenen head için CI sonucu bekleniyor.

Tek sonraki iş: yeni head’in CI’ı yeşilse PR #228’i birleştir; güncel aynı-kohort Fresh100 canlı Actions run’ının başlamasını ve sonuç artifact’lerini doğrula. Canlı kabul, 100 satırlı çıktı ve kohort hash eşleşmesi görülmeden #136 kapanmaz.

## 3 Aralık 2026, 14:54 TRT — Fresh100 #9 için hash-zincirli araştırma defteri

### Gerçek teslim

Fresh100 kabulü tekrar koşturulmadı. Run [47063947786](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47063947786), main commit `62e49c05f1faf53c22f54025a76ae73d7f0caed0` ve artifact [15700838071](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47063947786) içindeki `scoring/companies.csv` / `scoring/report.json.gz` kullanılarak 100 benzersiz şirket için `docs/evidence/fresh100/research-ledger-run9-2026-12-03.jsonl` oluşturuldu.

- Artifakt verisinin kesimi: `2026-12-03T08:53:38.581728Z`; kayıt tarihi: `2026-12-03T11:54:20Z`.
- 100 benzersiz sembol ve 100 benzersiz issuer ID: 8 tam puan, 92 ön puan.
- Her satırda skor türü/değeri, gerçek kullanılan ağırlıklar, kapsama, güven, eksik alanlar, risk bayrakları, SEC run/artifact/commit kaynağı ve hash'ler yer alır.
- 100 kaydın tümünde katılım ve alkol faaliyet taraması `pending`; araştırma kararı `inceleme_ertelendi`. `investment_decision=null`, `investment_approved=false`, `investment_order=false`. Bu defter yatırım tavsiyesi veya katılım onayı değildir.
- Örtüşebilen risk bayrağı sayıları: sektör kapsamı belirsiz 92; kısa fiyat geçmişi 54; bilanço açığı 35; faaliyet zararı 22; zarar ve faaliyet nakit çıkışı 21; negatif özkaynak 5; cari bilanço açığı 3. Katılım/alkol taraması bayrağı ayrı ayrı 100 kayıtta açık.
- Hash zinciri başı: `c394ce8766dd20bf1185461246e76d5a37325699b1ec83ffd627933028e3c798`. Artifact digest `sha256:3f5cfb4d32e63c16107a4e2061ffd190e50e43cf2cd26c3493a50fe8d028ed97`; CSV SHA-256 `8c64fd0834ef558d1fa3186d468bec06dfd612200c19723824fe3b10e85e6963`; aday cohort SHA-256 `da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34`.

### Doğrulama ve ayrım

`advice_ledger` mevcut hash-zinciri kullanılarak yalnız `research_snapshot` kaydı eklendi; yeni kayıt türü fiyat/pozisyon/tavsiye istemez ve yatırım kararı üretemez. Üretim-artifaktı biçimli 100 satır fixture, tekillik, zincir, ekran bekleme durumu, kaynağın hash doğrulaması ve çift kayıt reddi test edildi. Odaklı yerel testler: mevcut defter 13/13, Fresh100 üreticisi 2/2; tam yerel CI testi `unittest discover`: 1.194/1.194 geçti (119,241 sn). Tam CI ve üç Python sürümü PR başında bekliyor; henüz yeni Actions doğrulaması veya merge yoktur.

### Sıradaki tek iş

Bu defter aşaması hazır; katılım/alkol sonucu hâlâ doğrulanmadı. Yatırım kararları üretmeden önce Fresh100 içindeki 100 aday için erişilebilir, güncel ve yetkili katılım/iş-faaliyeti kanıtını mevcut kaynak önceliğiyle eşleştir; uygun / uygun değil / belirsiz sınıflandırmasını ayrı kanıta bağla. İleriye dönük öğrenme yalnız uzman tarafından ayrıca kaydedilmiş kararlar ve karar tarihinden sonraki gözlemlerle çalışacak; tarihsel test veya bu ön puanlardan yatırım isabeti çıkarılmayacak.

## 3 Aralık 2026, 15:05 TRT — PR #229 sonucu ve kayıt dosyası bütünlük düzeltmesi

PR #229 merge commit'i `16c93fa3f165f12e051e974347c5b16139a815ab`; exact head Actions run [47101771942](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47101771942) Python 3.11/3.12/3.13 matrisinde başarılı. Tam yerel unittest paketi 1.194/1.194 geçti.

Merge sonrası main'deki 100 satır dosya yeniden okununca Git blob SHA'sı doğrulanmış yerel dosyayla eşleşmedi (`c0252cf...` yerine beklenen `7984c043703c111259e8b8f83471bd3d440d001f`). Bu nedenle PR #229 kod/test teslimi başarılı olsa da public JSONL kanıtını doğru kabul etmedim. Kaynak artifact #9 yeniden taranmadı; doğrulanmış yerel JSONL korunuyor. Düzeltme PR'ı `fix/fresh100-ledger-public-blob` dalında açılacak; exact dosya SHA'sı, 100 satır, 100 benzersiz sembol/issuer, zincir başı `c394ce8766dd20bf1185461246e76d5a37325699b1ec83ffd627933028e3c798`, katılım/alkol pending=100 ve yatırım onayı/emri=0 yeniden kontrol edilmeden defter kabulü tamamlanmış sayılmayacak.

Kayıt içerik özeti ve PR #229 kanıtı yukarıdaki bölümde mevcut. Bu düzeltme kapısından sonra tek araştırma önceliği, 100 adayın yetkili katılım ve iş-faaliyeti kanıtlarını uygun / uygun değil / belirsiz olarak eşleştirmektir.
## 3 Aralık 2026, 16:47 TRT — Fresh100 katılım kanıt envanteri

Fresh100 run #9 tekrar çalıştırılmadı ve yeni ağ isteği yapılmadı. Main’deki 100 satırlı araştırma defteri (SHA-256 `52451bf02afa09f1ae9a108eb0bb9beb363292cee499c76c9692e67130e9b6af`) ile tarama altyapısı `participation_screen.py` incelendi. Mevcut değerlendirme yalnız kaynak URL/hash ve dönem şartlarını denetliyor; onaylı ABD standardı veya mevcut Fresh100 şirketlerine ait finansal/activity sonuçları sağlamıyor.

`docs/evidence/fresh100/participation-matrix-run9-2026-12-03.json` aynı kohortun 100 CIK-sembolünü birebir eşleyip faaliyet ve finansal katılım alanlarını ayrı kaydeder. Sonuç: **uygun 0 / uygunsuz 0 / belirsiz 100**. Bu 100 satır tamamlanmış katılım incelemesi değil, kaynak kanıtı bulunmayan adayların dürüst triage envanteridir. Skor, sektör varsayımı veya fon üyeliğiyle uygunluk çıkarılmadı; yatırım onayı 0.

Yeniden kullanılabilir tek mevcut şirket gözlemi AAPL/CIK 0000320193 için SPUS'un 20.11.2026 tarihli %14,32 fon pozisyonudur. AAPL Fresh100 run #9 kohortunda yok; bu gözlem hiçbir adayın sonucuna taşınmadı. Ayrıca kaynak raporunun ham SHA'sı depoda bulunmuyor; faaliyet veya finansal uygunluk kanıtı sayılamaz. Bu nedenle kesin uygunsuz sonuç da verilmedi.

Yerel test: yeni matris testleri 2/2 geçti; üretim run #9 ledger girdisinden 100 benzersiz issuer/symbol üretildi, 100 bilinmiyor. Yeni test için PR/Actions henüz açılmadı; canlı uygunluk doğrulaması yoktur. Sıradaki tek iş, ABD için kullanıcıca kabul edilmiş sürümlü standardı ve Fresh100'e uyan resmi faaliyet/finansal kaynakları seçip, dar doğrulamayla kanıtlı adayları yeniden sınıflandırmaktır. Standart bulunmadan oran eşiği uydurulmayacaktır.


## 3 Aralık 2026, 21:18 TRT — S&P metodoloji adayı ve 96 belirsiz kayıt

Main’deki #232 sonucu tekrar üretilmedi: 100 SEC kimliği doğrulanmış, 48 SPUS sembol gözlemi, kullanıcının alkol kuralıyla 4 kesin dışlama (TGT/DG/DRI/TXRH), 96 belirsiz; finansal ekran 100/100 belirsiz.

Resmî S&P DJI Shariah methodology incelendi. Görünen metot alkol dâhil iş faaliyeti yasaklarını, %5 uygunsuz gelir toleransını ve faizli borç / 36 aylık ortalama özsermaye piyasa değeri < %33 kaldıraç oranını içeriyor. %5 toleransı kullanıcının katı alkol yasağına uygulanmayacak. Resmî PDF sunucusuna indirme isteği HTTP 403 ile reddedildi; bu aşılmadı, PDF SHA’sı yok. Bu nedenle profil sürüm/hash sabitlenmiş aktif bir kural değildir; inceleme adayı olarak kaydedildi: `docs/reviews/US_PARTICIPATION_METHOD_PROFILE_2026_12_03.md`.

SPUS 03.12.2026 dosyasındaki 48 CUSIP/şirket satırı, SEC isim/CIK kayıtlarıyla isim bazında çaprazlandı; 3 ad farkı (GLW, LOW, SLB) manuel çözüm bekliyor. S&P/SEC listesinde yer alma uygunluk sonucu değildir; 13F-HR yönetici toplam pozisyonudur, SPUS’a özgü holding kanıtı değildir. 96 belirsiz için mevcut SEC arşivinden standarda uygun faizli borç ve 36 aylık piyasa değeri oranı hash’li biçimde tamamlanamadı; oran hesaplanmadı.

Yerel veri kontrolü: her iki CSV 100 satır / 100 benzersiz sembol ve CIK; SPUS ön eşleşmesi 48; katılım durumları 0 uygun / 4 uygunsuz / 96 belirsiz; finansal durum 100 belirsiz. Belge-only değişiklik olduğundan birim testi yok; kaynak dosya indirme 403, tekrar edilmedi. Güncel araştırma PR/CI sonucu bu notta henüz yoktur.

**Tek sonraki iş:** 48 SPUS CUSIP’ini SEC issuer kanıtıyla çözmek, GLW/LOW/SLB ad farklarını bitirmek ve 96 belirsiz için resmî faaliyet kanıtı bulmak. Sayısal finansal ekran, resmi metodoloji dosyası ve oran girdileri hash’lenmeden çalıştırılmayacaktır.


## 5 Aralık 2026 — 500 araştırma kilometre taşı doğrulandı; 1.000 aşamasına devir

PR [#245](https://github.com/fatalvayn-dot/us-equity-research/pull/245) exact head `4528340274e4e4038351abcb8bde914b94d8a4be` main'e `69da6254308f6954f6f787ebf6980797e79ad503` ile birleşmiş durumdadır. Exact-head Foundation run [47502373708](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47502373708) Python 3.11, 3.12 ve 3.13 kontrollerinin tamamında başarılıdır.

Main kanıtı: [us-500-research-milestone-2026-12-05.json](https://github.com/fatalvayn-dot/us-equity-research/blob/main/docs/evidence/us-500-research-milestone-2026-12-05.json), Git blob `70fee26f49a91ef79ba61e609248cb93934c4195`. Sonuç 502 benzersiz araştırma adayı; mevcut puanlar değişmedi: 101 (8 tam, 93 ön), bu genişleme paketinde yeni puan 0. Bu sayı uygunluk, alım eşiği veya yatırım onayı değildir. Pass06 kanıtı [us500-google-frontier-pass06-2026-12-05.json](https://github.com/fatalvayn-dot/us-equity-research/blob/main/docs/evidence/us500-google-frontier-pass06-2026-12-05.json), dosya SHA-256 `92d7431f69a48eaa09c636da568d550438b569cf39bc531c0a369b9c819a5061`; bir sonraki pakete 63 ham Google Finance izi taşır.

Bu oturumda Fresh100, 502 aday veya fiyat/finansal veri taraması yeniden çalıştırılmadı ve 1.000 adayı için yeni canlı veri koşusu başlatılmadı. Yakın dönem GitHub Actions listesindeki son araştırma run'ı `47516592003` tamamlanmış; devam eden eşdeğer Google Finance frontier koşusu gözlenmedi. Geçici saatlik US Equity Research otomasyonu kapalıdır. Normal günlük Adaptif Yatırım Görev Zinciri açık kaldı ve 1.000 aday devam yönergesiyle güncellendi.

**Tek sonraki iş:** pass06 içindeki 63 izi yeni keşif girdisi olarak kullanıp, önceki altı frontier paketini `scripts/google_finance_frontier.py --previous` ile birlikte tekilleştir; yalnız yeni Google Finance bağlantılarını keşfet, SEC/Nasdaq'ı kimlik/adi hisse/finans doğrulamasında kullan. Sonuçları kaynak, tarih, SHA, kapsam ve dışlama/bekletme nedenleriyle yeniden başlatılabilir kanıta yaz. Eski 502 adayı veya önceki 100 iz paketlerini tekrar işleme; yeni puan/katılım/alım onayı üretme.

## 5 Aralık 2026, 23.00 Türkiye: ABD genişletme devam noktası

[Pass 12](evidence/us500-google-frontier-pass12-2026-12-05.json) kapsamında 26 yeni Google Finance izi kontrol edildi. SEC ve Nasdaq yalnız kimlik, kotasyon ve mali kayıt doğrulamasında kullanıldı. 24 yeni araştırma adayı: 16 normal ön, 3 çok düşük güvenli (yalnız izleme), 5 puansız. Kesin dışlama: SRCE. Yeni puanlar yalnız doğrulanmış SEC CompanyFacts girdilerinden; tam risk veya değerleme yapılmadı.

[Kümülatif sonuç](evidence/us-financial-preliminary-pass12-2026-12-05-summary.json): 714 aday, 666 puanlı, 48 puansız; önceki 647 puan ve tarihleri korundu. Kapanış hedefi SPY dahil 667 sembol. Bu keşif koşusu canlı kapanış, prova veya yatırım onayı değildir. 5.000 hedefi tamamlanmadı.

**Sıradaki iş:** Aynı dosyadaki 29 yeni izi önceki 12 paketle tekilleştirerek doğrula ve aynı oturumda puanla. Saatlik pencere bitti; normal araştırma zincirinden sürdür. GitHub'da yalnız exact-head Foundation doğrulamasından sonra birleştir.
