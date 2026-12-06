# 6 Aralık 2026 | 84 şirkette yıllık etiketlerin yeniden doğrulanması

Kesim: 2026-12-06 08:44:11.491938+00:00. Kaynak SEC CompanyFacts ve SEC Submissions. 84/84 kaynak çifti doğrulandı, 84 puan yoluna ulaştı. Dondurulmuş V1, geçmiş dosyalar ve kalıcı defter değişmedi.

- Altıncı tur aynı 84 vaka için arşiv karşılaştırması: **51 → 18** tek bileşen.
- Çok düşük güvenden birden çok bileşene geçenler (32): AAON, ACN, AEE, AWR, CHTR, COHU, DE, DHI, DIS, DOW, DUK, EPD, ETR, GGG, HPE, HTZ, KMB, LEN, LLY, MRK, MSEX, NVR, SEDG, SGRY, SWK, TCX, TJX, VLO, VRNS, VZ, WTRG, XEL.
- Yeni tek bileşenli: yok. Büyüme eklendi: 57; nakit akışı eklendi: 51. Bunlar araştırma ön puanı, alım veya güçlü aday onayı değil.
- MLYS 1 → 0: son yıllıkta Liabilities doğrulaması yok. Ayrı V1 karşılaştırması: eski 117 çok düşük güvenlinin 73’ü bu 84 içinde; bunların 54’ü 2+ bileşen, 18’i tek bileşen, 1’i puansız. Diğer 44 kapsam dışı.
- Puan yoluna giremeyenler: yok. Girdi: 84, altıncı turdaki tam hedef kümedir; tüm 117 eski tek bileşenlinin toplu yeni sayımı değildir.

Faktlar 350–380 gün, USD, 10-K/10-K/A, SEC Submissions'ın onayladığı en güncel açıklanmış mali yıl sonu ve çakışmasız değerle sınırlandı. Bilanço için aynı mali yıl sonundaki anlık gözlem kullanılır, süre uydurulmaz. Büyüme aynı literal gelir etiketi ve birbirine bitişik iki tam yıl gerektirir. [SEC CompanyFacts kapsamı](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) tüm ihraççıya ait standart taksonomi olgularıdır; açık segment işareti varsa reddedilir. Alternatif raporlama tanımı özgün adıyla korunur; vergi hariç gelir veya PP&E ile eşdeğer gösterilmez.

## Özel istenen 11 şirket

| Sembol | Önce puan / bileşen | Sonra puan / bileşen | Yeni bileşen veya bekleme nedeni |
|---|---:|---:|---|
| ACN | 66.6667 / 1 | 60.0000 / 3 | cash_flow, growth.  |
| CHTR | 100.0000 / 1 | 40.0000 / 3 | cash_flow, growth.  |
| DE | 66.6667 / 1 | 40.0000 / 3 | cash_flow, growth.  |
| DIS | 66.6667 / 1 | 60.0000 / 3 | cash_flow, growth.  |
| DOW | 0.0000 / 1 | 0.0000 / 3 | cash_flow, growth. [Denetimli 10-K](https://www.sec.gov/Archives/edgar/data/1751788/000175178826000018/dow-20251231.htm) 2.479 milyar USD sermaye harcaması; productive-asset etiketi korundu. |
| KMB | 66.6667 / 1 | 50.0000 / 2 | cash_flow. [Denetimli 10-K](https://www.sec.gov/Archives/edgar/data/55785/000162828026007567/kmb-20251231.htm) 1.138 milyar USD sermaye harcaması; productive-asset etiketi korundu. 2024 gelirinde çakışan değer kaldı. |
| LEN | 33.3333 / 1 | 14.0000 / 3 | cash_flow, growth.  |
| LHX | 50.0000 / 1 | 50.0000 / 1 | yeni bileşen yok. Üç aylık 91 günlük gelir olgusu reddedildi. [Yıllık iXBRL](https://www.sec.gov/Archives/edgar/data/202058/000020205826000015/hrs-20260102.htm) yıllık aynı etiketi yalnız segmentli veriyor, önceki yıl yıllık konsolide gelir var. Kaynak SHA256 ce7206bb5cb4e88a41bbd21dae780b476d3972534633d98fa8318bd939597ab9. |
| LLY | 100.0000 / 1 | 83.3333 / 2 | cash_flow. [Denetimli 10-K](https://www.sec.gov/Archives/edgar/data/59478/000005947826000013/lly-20251231.htm) 7.841 milyar USD PP&E alım satırını açıkça doğrular. 2024 gelirinde çakışan değer kaldı. |
| MRK | 100.0000 / 1 | 60.0000 / 3 | cash_flow, growth.  |
| NVR | 66.6667 / 1 | 40.0000 / 3 | cash_flow, growth.  |

## Hâlâ tek bileşenli veya eksik

| Sembol | Puan / bileşen | Eksik bileşenlerin nedeni |
|---|---:|---|
| AARD | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerIncludingAssessedTax: end_not_latest_completed_fiscal_year · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| ABOS | 87.5000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: tag_not_present; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present · Nakit akışı: RevenueFromContractWithCustomerExcludingAssessedTax: tag_not_present; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present |
| ADGM | 62.5000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: duration_days:154 · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| ALLO | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| AMLX | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| ANVS | — / 0 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: PaymentsToAcquirePropertyPlantAndEquipment: tag_not_present; PaymentsToAcquireProductiveAssets: tag_not_present |
| APRE | — / 0 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: tag_not_present; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present · Nakit akışı: RevenueFromContractWithCustomerExcludingAssessedTax: tag_not_present; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present / PaymentsToAcquirePropertyPlantAndEquipment: end_not_latest_completed_fiscal_year; PaymentsToAcquireProductiveAssets: tag_not_present |
| BDX | 33.3333 / 1 | Büyüme: Revenues: conflicting_annual_values_or_starts · Nakit akışı: NetCashProvidedByUsedInOperatingActivities: end_not_latest_completed_fiscal_year |
| CAPR | 100.0000 / 1 | Büyüme: Revenues: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| CLX | — / 0 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: end_not_latest_completed_fiscal_year; Revenues: end_not_latest_completed_fiscal_year; SalesRevenueNet: end_not_latest_completed_fiscal_year; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present · Nakit akışı: RevenueFromContractWithCustomerExcludingAssessedTax: end_not_latest_completed_fiscal_year; Revenues: end_not_latest_completed_fiscal_year; SalesRevenueNet: end_not_latest_completed_fiscal_year; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present / PaymentsToAcquirePropertyPlantAndEquipment: end_not_latest_completed_fiscal_year; PaymentsToAcquireProductiveAssets: tag_not_present / NetCashProvidedByUsedInOperatingActivities: end_not_latest_completed_fiscal_year |
| CMPX | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerIncludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| DNLI | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| LHX | 50.0000 / 1 | Üç aylık 91 günlük gelir olgusu reddedildi. [Yıllık iXBRL](https://www.sec.gov/Archives/edgar/data/202058/000020205826000015/hrs-20260102.htm) yıllık aynı etiketi yalnız segmentli veriyor, önceki yıl yıllık konsolide gelir var. Kaynak SHA256 ce7206bb5cb4e88a41bbd21dae780b476d3972534633d98fa8318bd939597ab9. |
| MBRX | 62.5000 / 1 | Büyüme: Revenues: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| MLYS | — / 0 | Son tamamlanmış yıl için Liabilities yalnız 10-Q ile geldi; aynı yılın 10-K/10-K/A doğrulaması yok. 100/1 → puansız. |
| PRAX | 100.0000 / 1 | Büyüme: Revenues: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| RCKT | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| RVMD | 87.5000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| SMMT | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: end_not_latest_completed_fiscal_year; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present · Nakit akışı: RevenueFromContractWithCustomerExcludingAssessedTax: end_not_latest_completed_fiscal_year; Revenues: tag_not_present; SalesRevenueNet: tag_not_present; RevenueFromContractWithCustomerIncludingAssessedTax: tag_not_present |
| SRRK | 87.5000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: end_not_latest_completed_fiscal_year · Nakit akışı: bileşen bağlamı veya pozitif gelir koşulu sağlanmadı |
| SYRE | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: PaymentsToAcquirePropertyPlantAndEquipment: end_not_latest_completed_fiscal_year; PaymentsToAcquireProductiveAssets: tag_not_present |
| VKTX | 100.0000 / 1 | Büyüme: RevenueFromContractWithCustomerExcludingAssessedTax: nonpositive_revenue · Nakit akışı: PaymentsToAcquirePropertyPlantAndEquipment: tag_not_present; PaymentsToAcquireProductiveAssets: tag_not_present |

Makine kanıtı, 84 şirketin tamamı için önce/sonra, kaynak URL/hash, yıllık tarih ve kabul/red sayaçlarını taşır.
SHA-256: fc70ea09d111ab052770481d9da440c99bc0f6fbe02d1d022257fe1ab8ecf29b.
