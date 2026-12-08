# US-forward kapanış defteri (667): 2026-12-07 New York seansı

**Teşhis: (a) — beş canlı cron için Actions tetikleme kaydı bulunmadı.** GitHub'ın bu koşuları neden üretmediği bilinmiyor; saat başı yükü bu olayın kanıtlanmış nedeni değildir. İnceleme ana dal `ebec1f15fed5f498c8b5b7ad067d501d139aedd9` üzerinden, yeni koşu tetiklenmeden yapıldı.

| Planlı canlı slot (UTC) | Görünen canlı cron koşusu | Canlı iş / close-proof.json |
| --- | --- | --- |
| 2026-12-07 23:00 | Tetikleme kaydı yok | Yok |
| 2026-12-07 23:30 | Tetikleme kaydı yok | Yok |
| 2026-12-08 00:30 | Tetikleme kaydı yok | Yok |
| 2026-12-08 01:30 | Tetikleme kaydı yok | Yok |
| 2026-12-08 02:30 | Tetikleme kaydı yok | Yok |

## İki zamanlanmış, ancak canlı olmayan koşu

| Actions koşusu (attempt 1) | Oluşma UTC | Actions canlı iş durumu | close-proof.json status | close-proof.json reason |
| --- | --- | --- | --- | --- |
| [47939235476](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47939235476) | 2026-12-07T22:55:59Z | `skipped`, job 147048142125; dry-run job 147048138933 `success` | Dosya yok; okunamadı | Dosya yok; okunamadı |
| [47975760889](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47975760889) | 2026-12-08T03:03:29Z | `skipped`, job 147172799674; dry-run job 147172796486 `success` | Dosya yok; okunamadı | Dosya yok; okunamadı |

US-forward kapanış iş akışında dry-run işi yalnız prova cron'larına veya açık dry dispatch'e koşullu; iki olay da `schedule` olduğu için canlı cron değil. Tam prova cron ifadesi kayıtlarda görünmüyor, bilinmiyor. Her iki koşunun Actions artifact listesi boş. GitHub iş sonucu `skipped`, uygulamanın `ATLANDI` statüsü değildir. US-forward için bir canlı kapı sonucu (b) veya canlı iş hatası (c) gözlenmedi. `us-forward-ledger` ref sorgusu 404 döndü; 2026-12-07 için zamanında manuel canlı koşu ve 442175266 watchdog koşusu da listede bulunmadı.

## US-forward geç kayıt kararı

**Bilinen eksik: 2026-12-07 kapanış kaydı yok. Neden: planlı canlı tetikleme veya pencerede manuel canlı koşu için kanıt yok; sonrasında mevcut kod tarihsel canlı hedef kabul etmiyor.** `scripts/forward_closing.py:318–329` yalnız sentetik `--dry-run-clock` seçeneği sunuyor ve gerçek seansı New York anlık tarihinden alıyor. `src/equity_research/forward_closing.py:401–419` gerçek iş için kendi seans penceresini uygular. 7 Aralık seansını mevcut sabit girdisiyle gerçek yazma ve 'geç kayıt' etiketi desteklenmiyor. Yeni iş tetiklenmedi, Alpaca çağrısı yapılmadı, kayıt uydurulmadı.

## US-forward akış düzeltmesi (onay bekliyor, uygulanmadı)

- 23:00 UTC canlı slotunu 23:07 UTC'ye taşı ve iş koşulundaki cron listesini eşleştir; dört yedek aynı kalsın. Mevcut watchdog'un 03:00 UTC slotu da 03:07'ye alınabilir; 03:25 ve 04:05 UTC yedekleri korunur. [GitHub belgesi](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows) saat başından kaçınmayı öneriyor; GitHub cron teslimi garanti değil.
- Yeni workflow eklemeden mevcut watchdog'da normal işlem günü 07:00 TSİ'den itibaren kalıcı ve doğrulanmış seans kaydı yoksa issue'yu seans anahtarıyla tekilleştir ve işi, issue zaten varsa bile, kırmızı bitir. Tatil, hafta sonu ve erken kapanış muaf. Canlı normal seans için `ATLANDI` yeşil sayılmaz; `DEGISIKLIK_YOK` yalnız doğrulanmış önceki kalıcı kayıt varsa geçerli. Prova/CI yeşilinin canlı kanıtla karışmasını engelle. Test matrisi: 06:59/07:00, eksik/mevcut/geçersiz kayıt, tekrar denetim/tek issue, tatil/hafta sonu/erken kapanış ve canlı `ATLANDI`/idempotent tekrar. GitHub hiç koşu yaratmazsa kırmızı koşu da yaratamaz; o durum var olan bağımsız gözlemle görünür kalır.
- US-forward V1 puan dosyası, 667 kapsam, ana dal ve canlı defter değiştirilmedi. Bu commit yalnız kanıttır.

## Ayrı 100 şirketlik öğrenme prototipi

100 şirketlik öğrenme prototipinin 7 Ocak vade kontrolü [#47833872707](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/47833872707) koşusunun korumalı karar anlık görüntüsüne ve Alpaca SIP bölünme düzeltmeli giriş/vade çubuklarına dayanır; US-forward 7 Aralık defter kaydına bağlı değildir ve bu eksikten etkilenmez.
