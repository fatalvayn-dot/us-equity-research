# Mali yıl takvimi kontrolü · 6 Aralık 2026

**Sürüm notu: 52/53 haftalık mali yıl sonuna ±7 gün tolerans (yıllık etiket doğrulayıcısı).** Kapsam, takvimi resmi 10-K muhasebe politikasıyla doğrulanan ihraççılardır: ADI, AAPL, COHU, LHX. Yeni bir ihraççıyı açmak için SEC 10-K bağlantısı ve ilk bilinebilir dosyalama tarihi gerekir. Sapma varsa gerçek XBRL bitişi değiştirilmez; referans gün, gün farkı ve kanıt bağlantısı saklanır. Takvim sonu tahmin edilmez. USD, bütün şirket kapsamı, 350–380 gün (akışlar), doğrulanmış yıllık dosya ve çakışmasız değer denetimleri korunur. Aynı hesabın iki farklı tarihli geçerli kaydı çakışıyorsa seçilmez. Büyüme için iki veri döneminin fiilen bitişik olması, nakit akışı bileşeni için girdi dönemlerinin birebir aynı olması gerekir. Canlı V1 girişi değişmedi.

| Şirket | Submissions: `fiscalYearEnd` | Son yıllık `reportDate` · dosyalama | CompanyFacts güncel yıllık doğrulaması |
| --- | --- | --- | --- |
| [BDX](https://www.sec.gov/Archives/edgar/data/10795/000001079526000039/bdx-20260930.htm) | 0930 | 2026-09-30 · 2026-11-24 | 2026 var; gelir, faaliyet kârı ve yatırım harcaması doğrulandı; genel faaliyet nakit akışı etiketi yok. |
| [JCI](https://www.sec.gov/Archives/edgar/data/833444/000083344426000108/jci-20260930.htm) | 0930 | 2026-09-30 · 2026-11-12 | 2026 var; gelir, net sonuç ve yatırım harcaması doğrulandı; genel faaliyet nakit akışı etiketi bu yıllık bağlamda geçmedi. |
| [AAPL](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm) | 0925 | 2026-09-26 · 2026-11-03 | 2026 var; gelir, faaliyet nakit akışı ve yatırım harcaması doğrulandı. |
| [ADI](https://www.sec.gov/Archives/edgar/data/6281/000000628126000089/adi-20261031.htm) | 1031 | 2026-10-31 · 2026-11-24 | 2026 var; gelir, faaliyet nakit akışı ve yatırım harcaması doğrulandı. Önceki 52 haftalık mali yıl 2025-11-01'de kapandı. |
| [LHX](https://www.sec.gov/Archives/edgar/data/202058/000020205826000015/hrs-20260102.htm) | 0102 | 2026-01-02 · 2026-02-12 | İhraççının adıyla FY2025; faaliyet nakit akışı ve yatırım harcaması var, yıllık bütün şirket geliri önceki kapsam denetimini geçmedi. |
| [COHU](https://www.sec.gov/Archives/edgar/data/21535/000143774926004339/cohu20251227_10k.htm) | 1226 | 2025-12-27 · 2026-02-17 | Son yayımlanan FY2025; gelir, faaliyet nakit akışı ve yatırım harcaması doğrulandı. |

Submissions serisindeki `fiscalYearEnd` bir ay/gün alanıdır; en güncel mali yılın tam tarihi, kesim tarihinden önce sunulan yıllık dosyanın `reportDate` alanından gelir. AAPL (0925 / 2026-09-26) ve COHU (1226 / 2025-12-27) doğrudan örnektir. Dönemin bitmiş olması yıllık 10-K'nın yayımlandığı anlamına gelmez. Bu tablo örneklem, tüm evren sayımı değildir.

## BDX reddinin kök nedeni

[CompanyFacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0000010795.json) ve [Submissions](https://data.sec.gov/submissions/CIK0000010795.json) doğrudan kontrol edildi. `0000010795-26-000039` içindeki 2026 dönemi tam olarak `2025-10-01 / 2026-09-30`. Alt tanı `end_not_latest_completed_fiscal_year`, genel `NetCashProvidedByUsedInOperatingActivities` etiketinin dönem dışı geçmiş kayıt sayacıdır; 2026 yıllığının olmadığı anlamına gelmez. 2026 için resmi dosya devam eden faaliyetler nakit akışını `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` ile 3.605 milyar USD, durdurulan faaliyetlerin faaliyet nakit akışını −239 milyon USD ayrı raporluyor. Dar kapsamlı kalem genel kalemin yerine konmadı. Büyüme için aynı `Revenues` etiketindeki FY2025 iki farklı kapsamla yayımlanmış: 2025 dosyasında 21.840 milyar USD, 2026 dosyasının yeniden sunulan karşılaştırmasında 18.544 milyar USD. Güvenli eşleme olmadan büyüme verilmedi. BDX araştırma tekrarında 1 bileşende kaldı.

Sentetik regresyon testleri ±7 ile ±8 ayrımını, sabit tarihli ihraççı reddini, yanlış yıllık dosya/çeyrek/kapsam/para birimi reddini ve tarih çakışmasının korunmasını doğrular. Gerçek SEC örneklerinin dondurulmuş V1'e yazılması amaçlanmadı.
