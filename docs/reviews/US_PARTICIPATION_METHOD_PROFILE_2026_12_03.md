# ABD katılım metodolojisi profili — 2026-12-03

## Durum

Bu, Fresh100 run #9 için **inceleme adayı** profildir; kullanıcı adına dinî uygunluk hükmü veya şirket onayı değildir. ABD evreni için kaynaklı ve açık bir sayısal metot ihtiyacını kapatmaya adaydır. Resmî S&P DJI PDF’si bu oturumda web aramasında okunabildi, fakat PDF’yi resmi sunucudan arşivlemek HTTP 403 ile reddedildi. Bu nedenle özgün dosya SHA-256’sı yoktur ve profil sürüm/hash sabitlenmiş kabul edilemez. 403 aşılmadı.

## Resmî aday kaynak ve yöntem

- S&P Dow Jones Indices, *S&P Shariah Indices Methodology*: https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-Shariah-indices.pdf
- S&P DJI aynı konuya ait FAQ: https://www.spglobal.com/spdji/en/documents/additional-material/faq-shariah-indices-methodology.pdf
- SP Funds, SPUS resmî ürün/portföy sayfası: https://www.sp-funds.com/SPUS/
- SPUS 03.12.2026 portföy dosyası: https://www.sp-funds.com/wp-content/uploads/data/TidalFG_Holdings_SPUS.csv (gözlenen CSV SHA-256: `bb40e762737dfd2d66db5abe575b085f802da8a26d0efeacc71931e16194a6ba`)
- SEC 13F-HR, SP Asset Management LLC, CIK 0001962086, accession `0001962086-26-000006`: https://www.sec.gov/Archives/edgar/data/1962086/000196208626000006/0001962086-26-000006-index.htm (report period 2026-09-30; filed 2026-11-05)

Görünen S&P DJI metodolojisi konvansiyonel finansal hizmetler ve alkol dâhil yasak faaliyetleri listeliyor; iş faaliyeti gelirlerine faiz gelirini de katan %5 toleransını içeriyor. Görünen mali ekran kaldıraç için `faizli borç / 36 aylık ortalama özsermaye piyasa değeri < %33` biçimindedir. Yöntem ayrıca önceki endeks durumuna göre iki puan tamponu ve ardışık değerlendirme kuralları tanımlar. Bunlar S&P endeksinin kurallarıdır; doğrudan kişisel uygunluk veya anlık yatırım onayı olarak yorumlanmayacaktır.

## Bu kullanıcı için zorunlu ekler

1. Banka ve sigorta şirketleri aday/araştırma evreninin dışında kalır.
2. Kullanıcının alkol yasağı, S&P’nin %5 toleransından daha katıdır: şirketin alkol üretimi, dağıtımı veya satışına dair doğrulanmış faaliyet varsa dışla. Sadece sektör adı, fon üyeliği veya kanıt bulunmamasıyla dışlama/uygunluk üretme.
3. SPUS portföyünde görünmek uygunluk sonucu değildir. Portföyde görünmemek de uygunsuzluk değildir.
4. Katılım sonucu, incelenen standardın adı/sürümü, sembol+CIK, menkul kıymet sınıfı, özgün kaynak URL’si, yayın/dönem tarihi ve kaynak SHA’sı olmadan `belirsiz` kalır.
5. Eksik finansal tanım sıfırlanmaz ve benzer adlı farklı muhasebe kalemleri birleştirilmez.

## Run #9 mevcut kanıt sınırı

Main’deki `docs/evidence/fresh100/us-participation-evidence-run9-2026-12-03.json` 100/100 SEC CIK-kimlik eşleşmesini kaydeder; 48 SPUS sembol gözlemi ve kullanıcı alkol kuralıyla dört dışlama (TGT, DG, DRI, TXRH) içerir. Sonuç 0 uygun / 4 uygunsuz / 96 belirsizdir. Dört dışlamanın faaliyet URL’si vardır; finansal alanlar 100 şirketin tamamında belirsizdir.

03.12 SPUS dosyasındaki 48 sembol satırında issuer adı ve CUSIP bulunur. Bu, CUSIP–CIK eşleşmesi olarak tek başına yeterli değildir. Üç isim yazım/kurumsal ad farkı (GLW, LOW, SLB) ayrıca manuel incelenmelidir. SEC 13F-HR SP Asset Management LLC (CIK 0001962086), 30.09.2026 dönem sonu ve 05.11.2026 yayın tarihiyle portföy bilgisi verir; 13F yöneticinin toplam raporlanan menkul kıymetlerini gösterir, SPUS fonuna özgü sahipliği kanıtlamaz. SPUS’un ürün bazlı portföyü ayrı kaynak olarak kullanılmalıdır.

Ön eşleştirme girdileri (yeniden üretilmedi): 100 satırlı SPUS CSV SHA-256 `e9500112784b59e0981286dea22d7b433d96be4e188af5f3cdd443af5a5303a7`; ana kanıt JSON Git blob `d5b192acd72cead95449e6cd546cd01f7602e472`. CUSIP–CIK bağı bağımsız ve birincil kaynakla doğrulanana kadar 48 gözlemin katılım kararı `belirsiz` kalır.

## Finansal kaynak açığı

Mevcut SEC CompanyFacts/filing arşivi bazı issuer’larda dönemli finansal alanlar içerir; ancak bu oturumda run #9’daki 96 belirsizin tamamı için S&P borç tanımına uygun faizli borç ve 36 aylık piyasa değeri serisi, yeniden kullanılabilir ve SHA-pinned olarak bulunamadı. Bu nedenle oran hesaplanmadı. SPUS fon üyeliği, 13F pozisyonu ve ham borç toplamı bu açığı kapatmaz.

## Karar ve sonraki dar iş

- Aktif kural profili: **yok**; yukarıdaki S&P profili sürüm/hash doğrulanamadığı ve S&P’nin %5 alkol toleransı kullanıcı kuralıyla çatıştığı için aday düzeyinde.
- Run #9 sonucu değişmedi: **0 uygun / 4 uygunsuz / 96 belirsiz**.
- Sonraki iş: 48 SPUS CUSIP’ini SEC şirket adı/CIK ile kanıtlı olarak çaprazla ve 3 ad farkını çöz; eşzamanlı olarak 96 aday için son resmî dosyalardan faaliyet kanıtı ara. Finansal oran hesaplamasına ancak resmî yöntem dosyası sabitlenip uygun dönemli girdiler hash’lenince geç.
