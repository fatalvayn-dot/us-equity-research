# Kapanış deneme dalı ve sessiz atlama denetimi

`US close forward journal` elle çalıştırılırken `dry_run=true`, sabit
test saatini ve test verisini kullanır. Yerel prova hiçbir dış fiyat isteği
yapmaz. GitHub provası `us-forward-ledger-dryrun:runs/<id>/` altında
`journal.jsonl` ve `proof.json` yazar. Hash, uzak dry dalının commit'i,
ve canlı dal SHA'sının değişmediği test edilir. Kanıt artefaktı
`us-close-forward-dryrun-proof`. Bir GitHub provası 6 Aralık 2026
12.20 Türkiye saatine planlanmıştır; tarihi kazara sonraki yıllarda
çalıştırmamak için takvim yılına göre sınırlandırılmıştır.
PR testinde yalnız geçici dosyalar kullanılır; bu GitHub yazma kanıtı değildir.
Canlı dal `us-forward-ledger`, canlı kapanışın normal ilk zaman kapısını korur.

Canlı kabul: aynı kapanış/seans ve koşu kimliğiyle en az bir yeni
`shadow_prediction` (kararsız dahil) ve bir `score_snapshot` kalıcı deftere
yazılmalıdır. Çekirdekteki sayılar, gerçek yeni olay özetleriyle eşleşir.
Kıyas dosyası ayrı artefakttır: vadesi henüz dolmamış bir olay olumlu
kıyas sonucu gibi sayılmaz. Karar girdisi bulunmaması tek başına hata değildir.

`US close forward watchdog` Türkiye 06.00'da önceki ABD seansının
defter kaydını okur. Tatil ve hafta sonu alarm üretmez. Beklenen kayıt
yoksa `ABD kapanış koşusu beklenirken atlandı: YYYY-MM-DD` açar; aynı
başlık tekrar açılmaz. Hash zinciri bozuksa yok varsaymaz, denetim hata verir.
