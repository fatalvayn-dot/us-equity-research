# Kapanış deneme dalı ve sessiz atlama denetimi

`US close forward journal` elle çalıştırılırken `dry_run=true`, sabit
test saatini ve test verisini kullanır. Yerel prova hiçbir dış fiyat isteği
yapmaz. GitHub provası `us-forward-ledger-dryrun:runs/<id>/` altında
`journal.jsonl` ve `proof.json` yazar. Hash zincirini, uzak dry dalının
commit'ini ve değişmeyen canlı dal SHA'sını doğrulayınca aynı klasöre
`verification.json` ekler. Kanıt artefaktı `us-close-forward-dryrun-proof`.
6 Aralık 2026 12.20 Türkiye saati ilk prova; 7 Aralık 12.20 ve 16.20'deki iki tekrar yuvası yalnız 6–7 Aralık zaman damgalı ve hash ile doğrulanmış makbuz
yoksa çalışır. İkisi de 2026 ile sınırlandırılmıştır.
PR testinde yalnız geçici dosyalar kullanılır; bu GitHub yazma kanıtı değildir.
Canlı dal `us-forward-ledger`, canlı kapanışın normal ilk zaman kapısını korur.

Canlı kabul: aynı kapanış/seans ve koşu kimliğiyle en az bir yeni
`shadow_prediction` (kararsız dahil) ve bir `score_snapshot` kalıcı deftere
yazılmalıdır. Çekirdekteki sayılar, gerçek yeni olay özetleriyle eşleşir.
Gözlem sayısı hedefin %90'ından az ama sıfırdan büyükse koşu `KISMİ`
yazılır ve kayıtlar kalıcı deftere işlendikten sonra seans başına tek
issue açılır. Sıfır gözlem başarısızdır. Yedi günden eski puan girdisi
`ESKİ PUAN GİRDİSİ` uyarısıyla kaydedilir; üretim ve gerçek hesap zamanı
aynı şey değildir. Aylık kohort kapısı ilk işlem seansında açılır;
günlük tekrarlar etkin örnek sayısını artırmaz. Kıyas dosyası ayrı
artefakttır: henüz dolmamış bir vade sonuç gibi sayılmaz. Karar girdisi
bulunmaması tek başına hata değildir.

`US close forward watchdog` Türkiye 06.00'da önceki ABD seansının
defter kaydını okur. Tatil ve hafta sonu alarm üretmez. Beklenen kayıt
yoksa `ABD kapanış koşusu beklenirken atlandı: YYYY-MM-DD` açar; aynı
başlık tekrar açılmaz. Hash zinciri bozuksa yok varsaymaz, denetim hata verir.
