# ATLAS günlük araştırması

30 Aralık 2026 · Referans seans 29 Aralık 2026

Günlük araştırma raporunun ATLAS bölümü, doğrulanmış us-score-ledger zincirini ve o rapordaki katılım incelemesini okur. Ek bir piyasa çağrısı yapmaz. 25 ve 100 şirket, 666 şirketin içinde yer alır. SPY karşılaştırma aracıdır. Şirket listesi sabit kalır. Son denemede puanı olmayan şirket için eski puan kullanılmaz. Puan seansı, raporun hazırlandığı zamandan ayrıdır.

| Şirket | Son kaydında ön puanı olan | 29 Aralık seansından puan | Altı bileşeni tam |
| ---: | ---: | ---: | ---: |
| 25 | 25 | 5 | 0 |
| 100 | 98 | 15 | 0 |
| 666 | 664 | 133 | 0 |

Kontrol sırasında 13 tarama grubunu içeren [puan defteri](https://github.com/fatalvayn-dot/us-equity-research/tree/78df57e7fc39e643d659891a640f7b08b9240a16) ile [günlük rapor](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/52670243167) karşılaştırıldı. 664 puan, kimlik, seans ve tamlık oranı eşleşti. VLO ve XOM için yeterli alan bulunmadı. [Son taramada](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/52669846601) üç piyasa isteği de 403 aldı. Tüm evrende risk ve değerleme eksik. Sonraki taramalarda #368 zaman sınırının etkisi ayrıca ölçülmeli. Katılım taraması 20 belirsiz sonuç verdi. Diğer 646 şirket bu raporun katılım örnekleminde yok.

[İleriye dönük izleme](https://github.com/fatalvayn-dot/us-equity-research/tree/4c6772128b7381f7794db427b61a7034eb24faff) 31 aday, 55 kontrol, sıfır sonuç içeriyor. İlk vade 15 Ocak 2027. Yedi araştırma profilinin alan gereksinimleri 100 şirkette kontrol edilir. Diğer 566 şirkete genel sektör varsayımı uygulanmaz. Sektöre özel derin puan, katılım teyidi ve bağımsız kaynak kontrolü eksikken yatırım kararı üretilmez. Bu çalışma IEX kabulü veya getiri testi sağlamaz.

## Yeniden üretim

Depo kökünden geçerli puan ve aday defteri çalışma kopyalarıyla çalıştırın. Çıktı adı daha önce kullanılmamış olmalıdır.

```sh
PYTHONPATH=src:. python -m scripts.atlas_research --ledger _score_ledger --journal _candidate_ledger --full --output atlas.md
```

Günlük raporun içinde katılım kanıtı da işlenir. Bağımsız komutta bu kanıt yoktur. Defterin bütünlüğü doğrulanamazsa o kaynağa bağlı sonuç kullanılmaz. Tek şirketin geçersiz tarih veya kimliği, bağlı olmayan şirketlerin görünümünü engellemez. Raporlama modülü kaldırılırsa eski defterler ve seçilmiş şirketler değişmez.

## Sektör kapsamının genişletilmesi

6 Aralık tarihli 666 şirketlik sınıflandırma, aynı V1 kimliği, şirket ve sembol çifti, SEC kaynağı, belge özeti ve inceleme tarihi ile doğrulanır. Şirketin bildirimine göre özel olarak sınıflandırılmış 9 şirketin sektör bilgisi korunur. Bu şirketlere yalnız SIC koduyla model atanmaz. 17 model ailesinin gerektirdiği alanlar, 100 şirketlik profil kontrolüne eklenir. Hiçbir ön puan, sektörün derin puanına dönüştürülmez.

29 Aralık seansıyla sınırlı yeniden çalıştırma 666 sektör, 374 doğrudan model eşleşmesi, pilot profilleriyle birlikte 395 alan kontrolü gösterdi. SBET eski sektör filtresine, STZ ise [ihraççının faaliyet açıklamasına](https://www.sec.gov/Archives/edgar/data/16918/000001691826000039/stzex991_83120268kearnings.htm) göre ATLAS araştırma görünümünden çıkarıldı. 664 kaynak puanından 662'si kaldı. Tarihsel defterler değişmedi.
