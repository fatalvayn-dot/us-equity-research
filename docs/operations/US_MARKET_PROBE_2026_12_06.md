# Canlı veri sondası ve ilk kapanışa geçiş

`US market data preflight probe` salt okunurdur. İş, defteri veya dalları
yazmaz ve karar üretmez. GitHub'dan elle tetiklenebilir. 6 ve 7 Aralık
10.10 UTC (13.10 Türkiye), ayrıca 7 Aralık 21.35 UTC (8 Aralık 00.35
Türkiye), ABD'de son tamamlanmış seansa göre ayrı ölçümlerdir.
İlki Cuma barının erişimini, ABD Pazartesi kapanışı sonrasındaki son
ölçüm ise yeni Pazartesi barının zamanında hazır olmasını yoklar.
UTC tarih kapısı zamanlı işleri 2026 ilk kapanış penceresiyle sınırlar.

SPY, AAPL, MSFT ve doğrulanmış puan evreninden tekrar üretilebilir
rastgele 10 benzersiz sembol istenir. Kaynak denemeleri, son bar tarihi,
HTTP/durum kodu, süre ve seans gecikmesi `us-market-data-probe` artefaktında
ayrıdır. Başarı için 13 sembolden en az 12'si ve SPY mutlaka doğru
tamamlanmış seansı vermelidir. Tatil ve hafta sonunda önceki tamamlanmış
normal seans esas alınır. 429/403/boş/bayat sonuçlar ayrıdır. Geçerli
fiyat olmadan taze sonuç veya sağlayıcı başarısı iddia edilmez.

Bu sonda, ayrı dry_run dalının yazma yetkisi/hash zinciri kanıtı değildir.
Dry_run 7 Aralık için 09.20 ve 13.20 UTC'de koşullu denenir.
Geçerli makbuz bulununca sonraki yuva yeni prova başlatmaz.

5 Aralık yerel ön gözleminde Yahoo 10/13 (%76,92) verdi; SPY
mevcuttu fakat üç zaman aşımı nedeniyle kapsam geçmedi. Stooq'un
HTTP 200 tarayıcı doğrulama yanıtı kullanılabilir bar değildir.
Sonda ve canlı Yahoo beklemesi 12 saniyeye çıkarıldı; sonda
geçici zaman aşımını bir kez tekrarlar. Canlı yazıcı 429'da
Retry-After süresini gözetir ve yetki reddinde sağlayıcıyı durdurur.
Taze seans/düzeltilmiş fiyat şartı aynen kalır. Yerel deneme
GitHub kaynak erişiminin veya ilk kapanışın kanıtı değildir.
