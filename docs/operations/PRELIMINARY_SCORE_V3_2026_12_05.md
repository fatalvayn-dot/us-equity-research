# Finansal ön puan v3: eşik 2 → 1 (çok düşük güven)

`fresh100-common-core-preliminary-v3` yeni koşular için varsayılandır:

- İki veya daha fazla kaynaklı bileşen: normal ön puan. Güçlü aday, tam inceleme ve katılım kuralları ayrıca yürür.
- Tek kaynaklı bileşen: sayısal ön puan, `very_low` (çok düşük güven), yalnız alfabetik liste/kart. Sıralamaya, güçlü aday seçimine veya AL/SAT dahil karar etiketlerine girmez. `ranking_eligible` ve `decision_eligible` ikisi de kapalıdır.
- Sıfır bileşen: puan yok, neden tutulur; hedefli haftalık yeniden deneme.

#251 geri alınmadı. V1 ve V2 açıkça sürüm seçilerek yeniden üretilebilir;
arşiv dosyaları değişmez. Kaynak ve model sürümü eşleşmeden eski canlı önbellek
kullanılmaz. Normal ön puan hiçbir zaman tek başına yatırım onayı değildir.

Kanıt: 584 arşiv adayında 8 tam, 457 normal ön, 95 tek bileşenli ön ve
24 puansız (15 yıllık USD dönem, 9 bileşen yok). Bu yalnız arşiv üstünde
uygunluk görünümüdür; yeni finansal tarama veya yeni fiyat değildir.
Arşiv kaynak özetleri ve 95 satır
`docs/evidence/us-preliminary-v3-archive-transition-2026-12-05.json`
dosyasında, tekrar üretim komutu
`PYTHONPATH=src python scripts/export_preliminary_v3_transition.py`.
