# K3 koşu öncesi makbuz taslağı — 17 Aralık 2026

**ONAY BEKLİYOR — gerçek koşu kapalı.** Bu belge fiyat, SEC belge içeriği veya ham sağlayıcı yanıtı içermez; onaylı tek yoklamanın türetilmiş sayıları aşağıdadır. Makbuz onayı kapsam yoklaması onayı değildir; kapsam yoklaması onayı da gerçek backtest onayı değildir.

## Kapsam ve feed

Alpaca Trading API dokümantasyonunda Basic ve Algo Trader Plus için geçmiş 2016'dan itibaren sunulur; Basic gerçek zamanlı IEX, SIP tarihsel sorguda bitiş en az 15 dakika geçmişte; Plus SIP gerçek zamanlı ve bu gecikme kısıtı yok. Belgelere göre 2016–16.12.2026 yaklaşık 132 takvim ayı üst sınırıdır, kesin ilk gün veya tüm sembollerin kapsamı bilinmiyor. SEC XBRL zorunluluğu 2009'da başlamış, submissions ve eski dosya dizinleri mevcut; tüm şirketler ve kabul zamanlarının kapsamı bilinmiyor. Hesap planı bilinmiyor; eski tarihli SIP seçimi bu nedenle koşullu. IEX tek borsadır; SIP ile birleştirme veya sessiz geçiş yok. Özellikle riskin hacim duyarlı girdileri için feed eşdeğerliği ayrıca gerekli. Kaynak URL'leri aşağıdaki makbuzda.

İstenen kapsam yoklaması 01.01.2019–16.12.2026. 96 takvim ayı; gerçekleşen veri kapsamı değildir. 667 mevcut sembol 666 şirket + SPY kıyasıdır. SPY için şirket 10-K/10-Q oranı uygulanmaz; paydaya alınmaz. SEC CIK, sembol değişimi ve form eşleşmesi, sayım ve zaman dilimi doğrulaması kapsam ölçümü sonrası ayrıca incelenir. Tarihsel belge sayısı PIT değerlerin doğru yeniden üretildiğini kanıtlamaz.

## Takvim (öneri)

Offline XNYS exchange_calendars 4.13.1 ile üretilen 2.001 seans; resmî takvim ve olağan dışı kapanışlarla ileride karşılaştırılacak. İlk seans 02.01.2019, son 16.12.2026. 2019: 252 hazırlık seansı, formasyon yok. İlk aylık formasyon 02.01.2020. Geliştirme 02.01.2020–30.12.2022: 35 formasyon; 21 seans boşluk 03.01.2023–01.02.2023; doğrulama 02.02.2023–31.12.2024: 21 formasyon (ilk 01.03.2023); 21 seans boşluk 02.01.2025–03.02.2025; nihai test 04.02.2025–16.12.2026: 21 formasyon (ilk 03.03.2025, son 02.11.2026, son vade 03.12.2026). Toplam 77 potansiyel formasyon; geçerli IC ayı sayısı henüz bilinmiyor. Boşluğa veya diğer bölüme taşan hedefler çıkarılır. Başlangıçtaki kısmi ayın yerine başka gün kullanılmaz.

Karar 14:00 UTC (normal ABD açılışından yaz saati döneminde sonra, kış döneminde önce; V1 girdileri için yalnız önceki tamamlanmış seans ve o anda gerçekten yayımlanmış SEC verileri). Tarihsel fiyat bilgisi ancak önceki kapanıştan; formasyon günü henüz tamamlanmamış veri kullanılamaz. Giriş sonraki seans kapanışı, vade girişten 21 seans sonraki kapanış; erken kapanışlar gerçek takvimle. Saat bilgisi yoksa SEC yayımından sonraki ilk seans; geçmişe düzeltme yazma yok. İlk/son tarih sayısı işlem yapılabilirliği kanıtlamaz.

## PIT ve kabul

Altı gerçek V1 bileşeni: 0 kanıtlı, 5 kısmi, 1 yeniden üretilemedi (risk: tarihsel tam inceleme ve kaynak eşdeğerliği yok). Teknik/makro bağımsız V1 bileşeni değildir. V1 mevcut ağırlık ve eksik girdinin dışlanması davranışı değiştirilmez; eksik bileşen sıfırla doldurulmaz ve kısmi model tam V1 gibi sunulmaz. İlk doğrulanmış evren 05.12.2026; önceki üyelik bilinmiyor, hayatta kalma yanlılığı mevcut evrenle sınırlı. Kapsam sayımı bu iki engeli tek başına çözmez. Makbuzun mevcut sonucu BELİRSİZ/PİLOT; hiçbir avantaj veya gerçek portföy geçişi iddiası yok.

H=21, embargo=21, seed=20261217, null sha256-rank-v1, formasyon başına 1000 adet 5 eşit ağırlıklı portföy. HAC lag 1: komşu aylarda H=21 hedef pencereleri örtüşebilir; önceden sabit Bartlett/Newey-West duyarlılığı. Aylık IC std planlama 0,05–0,10; örnek std / sqrt(geçerli ay), iki taraflı %95 t aralığı. Öneri toplam gidiş-dönüş 20 bp (10 bp kayma + 10 bp diğer maliyet), V1 ve null/SPY için aynı kural, brüt/net ayrı. EUR için yalnız işlem anında erişilebilir kur; kur ve kurumsal işlem kanıtı eksikse ölçülemez. Ekonomik karşılaştırmada bir eksik aday sonucu formasyonu bloke eder; IC için uygun havuz paydasında eksikler kalır, 30 eşleşme ve %80 kapsama alt sınırı; eksik ayda HAC hesaplanmaz.

Protokol §6 kapıları: nihai test ortalama IC ve %95 alt sınır pozitif; bağımlılık duyarlılığı tersine dönerse başarı yok (önceden daha sıkı öneri HAC alt sınırı da pozitif). V1 ilk beş maliyet sonrası getirisi null medyanından yüksek; birincil ve ekonomik sonuç çelişirse karışık, başka metrikle başarı yok. En az 12 geçerli nihai IC ayı, 36+ toplam ay tercih; 12 ay toplam yalnız pilot. PIT, kapsam, süre veya bağımlılık kanıtı yetersizse BELİRSİZ/PİLOT. Yeterli kanıtta birincil kapı sağlanmazsa başarısız; karışık durum ayrı. Hayatta kalma çözülmediyse yalnız mevcut evrene ilişkin sınırlı sonuç. Nihai test tek bakış; eşikler sonuç sonrası değişmez.

## Tamamlanan tek seferlik kapsam yoklaması

[Manuel kapsam yoklaması #50028077442](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50028077442) yalnız SIP ve SEC sayımlarını üretti. SIP sorgusu 667/667 sembolde tamamlandı ve her birinde çubuk vardı: toplam 1.199.019. Başlangıç sınırına 480, bitiş sınırına 666 sembol ulaştı; her iki sınırda gözlemi ve 2.001 çubuğu olan 479 sembol var. SPY 2.001/2.001. Toplamlar ve uç tarihler tek tek seansların sürekliliğini veya aylık karar/giriş/vade uygunluğunu kanıtlamaz. Bu yüzden önerilen 77 tarih değişmedi; geçerli ay sayısı bilinmiyor.

SEC sayımı SPY hariç 666/666 şirkette tamamlandı. 18.998 özgün bildirimin tümünde kabul zamanı var: 4.685 yıllık, 14.313 çeyreklik; 487 düzeltme ayrı. Kabul zamanı bulunan bildirim oranı %100; bu, V1 bileşenlerinin o anda mevcut veya geçmiş evren üyeliğinin doğrulanmış olduğu anlamına gelmez. PIT dereceleri değişmedi. Bir kez verilen yoklama yetkisi kullanıldı; tekrar veya gerçek backtest yetkisi yok.

## Hash bağlı makbuz

SHA-256: aşağıdaki JSON'un receipt_sha256 alanı hariç, UTF-8, anahtarları sıralı, boşluksuz JSON. Model SHA-256 kaynak dosyasıdır; score manifest SHA-256 sabit V1 arşiv kimliğidir. Politika SHA-256 sıralı dosya/yazılı içerik SHA-256 çiftlerinin kanonik JSON hash'idir; tüm dosyalar model_commit noktasından okundu. PIT matrisi hash'i durum ve gerekçeleri bağlar. Bu bir öneri makbuzudur; sayım tamamlandı, hesap planı ve V1 zamanında erişilebilirlik teyitsiz. 

```json
{
  "schema": "k3-pre-run-draft-v1",
  "approval": "required",
  "real_run_authorized": false,
  "coverage_probe_authorized": false,
  "reference_date": "2026-12-17",
  "source_scope": {
    "feed": "sip",
    "alternative_feed": "iex_not_equivalent_no_automatic_fallback",
    "account_plan": "unknown",
    "documented_history_start_year": 2016,
    "basic_sip_end_delay_minutes": 15,
    "algo_trader_plus_end_delay_minutes": 0,
    "sec_xbrl_start_year": 2009,
    "probe_start": "2019-01-01",
    "probe_end": "2026-12-16",
    "actual_access": "counts_measured_sip_and_sec_submissions",
    "actual_coverage_pct": null,
    "scope_symbols": 667,
    "issuer_count": 666,
    "benchmark": "SPY",
    "benchmark_sec_status": "not_applicable",
    "docs": [
      "https://docs.alpaca.markets/us/v1.4.2/docs/about-market-data-api",
      "https://docs.alpaca.markets/us/v1.4.2/docs/market-data-faq",
      "https://docs.alpaca.markets/us/reference/stockbars",
      "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
      "https://www.sec.gov/about/webmaster-frequently-asked-questions"
    ]
  },
  "calendar": {
    "source": "exchange_calendars XNYS 4.13.1 offline provisional",
    "calendar_start": "2019-01-01",
    "calendar_end": "2026-12-16",
    "session_count": 2001,
    "calendar_months": 96,
    "formation_rule": "first_exchange_session_of_month",
    "warmup_sessions": 252,
    "excluded_weekdays": [
      "2019-01-01",
      "2019-01-21",
      "2019-02-18",
      "2019-04-19",
      "2019-05-27",
      "2019-07-04",
      "2019-09-02",
      "2019-11-28",
      "2019-12-25",
      "2020-01-01",
      "2020-01-20",
      "2020-02-17",
      "2020-04-10",
      "2020-05-25",
      "2020-07-03",
      "2020-09-07",
      "2020-11-26",
      "2020-12-25",
      "2021-01-01",
      "2021-01-18",
      "2021-02-15",
      "2021-04-02",
      "2021-05-31",
      "2021-07-05",
      "2021-09-06",
      "2021-11-25",
      "2021-12-24",
      "2022-01-17",
      "2022-02-21",
      "2022-04-15",
      "2022-05-30",
      "2022-06-20",
      "2022-07-04",
      "2022-09-05",
      "2022-11-24",
      "2022-12-26",
      "2023-01-02",
      "2023-01-16",
      "2023-02-20",
      "2023-04-07",
      "2023-05-29",
      "2023-06-19",
      "2023-07-04",
      "2023-09-04",
      "2023-11-23",
      "2023-12-25",
      "2024-01-01",
      "2024-01-15",
      "2024-02-19",
      "2024-03-29",
      "2024-05-27",
      "2024-06-19",
      "2024-07-04",
      "2024-09-02",
      "2024-11-28",
      "2024-12-25",
      "2025-01-01",
      "2025-01-09",
      "2025-01-20",
      "2025-02-17",
      "2025-04-18",
      "2025-05-26",
      "2025-06-19",
      "2025-07-04",
      "2025-09-01",
      "2025-11-27",
      "2025-12-25",
      "2026-01-01",
      "2026-01-19",
      "2026-02-16",
      "2026-04-03",
      "2026-05-25",
      "2026-06-19",
      "2026-07-03",
      "2026-09-07",
      "2026-11-26"
    ],
    "calendar_sha256": "4f198167ac847495e191f8de690ec35ef30772e04fb484e22b35a2d5e82f3f51",
    "formation_sha256": "a507710b98fac9b1d77baf73f1c9e9051c9ad560e8b4f3746cf5de6cb99c3bfe",
    "spans": [
      {
        "name": "development",
        "start": 252,
        "stop": 1008,
        "count": 35
      },
      {
        "name": "validation",
        "start": 1029,
        "stop": 1510,
        "count": 21
      },
      {
        "name": "test",
        "start": 1531,
        "stop": 2001,
        "count": 21
      }
    ],
    "horizon_sessions": 21,
    "embargo_sessions": 21,
    "cutoff_utc": "14:00:00",
    "entry_policy": "next_session_close",
    "due_policy": "entry_plus_21_sessions_close",
    "formation_close_data": "prior_completed_session_only",
    "actual_calendar_coverage": "daily_sequence_and_valid_formation_months_unverified",
    "eligible_formation_months": null,
    "proposed_formation_months": 77
  },
  "model_commit": "5d4f2602c750d97befa9ee0b72e123536adc4f33",
  "model_version": "fresh100-common-core-preliminary-v3",
  "model_path": "src/equity_research/preliminary.py",
  "model_sha256": "86daf634c9de6ec4d796579e5844f50569747c9ac9980be35209eed35dfca8bf",
  "score_manifest_path": "data/analyst/us-forward-scored-input.json",
  "score_manifest_sha256": "975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be",
  "universe_path": "data/analyst/us-forward-universe-history.json",
  "universe_sha256": "84cb7a7078655db6c35282c9d87655597a40fc91849ffd8eec78e3c46451a978",
  "policy_files": [
    {
      "path": "src/equity_research/fields.py",
      "sha256": "0400b4a80a2dd2a20b0d9f35662fb127ae3e9309a1dea10c2d8307b55dc0177b"
    },
    {
      "path": "src/equity_research/companyfacts.py",
      "sha256": "1350891a9f20e0068b2448aa8fc6293f089056e446cb4df1a91b2b9ad2ef7c30"
    },
    {
      "path": "src/equity_research/valuation.py",
      "sha256": "e3a9d04ba6167a5dc8244c85db45ad97e5eb88f588bc464437a19ef9eeb92026"
    },
    {
      "path": "src/equity_research/sector_policy.py",
      "sha256": "a42f4457834c968a043bc8f40f35cfa5891bfdcd1de95211275d13fc4b0ad1f4"
    },
    {
      "path": "src/equity_research/forward_universe.py",
      "sha256": "f559ca098aa24c6e81298dabd59726ba93457c6f5cbebdc85817ee941bba3dd5"
    },
    {
      "path": "scripts/forward_score_input.py",
      "sha256": "1c80cedb61415ae17cfe2e95b86382ea693a4be79033e90c7be0f6bae7ccf77e"
    },
    {
      "path": "scripts/us_forward_volume_probe.py",
      "sha256": "a6a1fd3da11e78aedf9f20ccf134df14f6b5cbf234d42619adcfa5c5d0eea68c"
    },
    {
      "path": "scripts/rotating_preliminary_v3.py",
      "sha256": "ce2e660e32fada178f39e379ede3931a2cb35b4a6b543a0a436df1935fdfb92e"
    },
    {
      "path": "scripts/annual_input_map.py",
      "sha256": "32528e0db6273a98203f4cb9dca8413c4b81df216adce88a90f75f73406e8f0f"
    },
    {
      "path": "scripts/forward_alpaca.py",
      "sha256": "d2939779f08fc93ea2b3b09906bb594abce533c6da75b7602b93c3ca7bb437ca"
    },
    {
      "path": "docs/operations/K3_BACKTEST_PROTOCOL_V1_1.md",
      "sha256": "57bc95850bdaadd34f4c752a7ef281f0958e97f7ffd5bb311a2cee6c95c18dac"
    },
    {
      "path": "src/equity_research/k3_backtest.py",
      "sha256": "aaa5575387e74fa087c40cc874df19305bf6584e45a33c657f39dd3c9c353f69"
    }
  ],
  "policy_sha256": "88cb4982c358f88335a71ce30c7ea5b7fcd23e29b866cd92c3d3689b6643a7f9",
  "pit_matrix": [
    {
      "name": "financial_strength",
      "weight_pct": 20,
      "status": "partial",
      "source": "SEC annual original filing",
      "reason": "Balance sheet same-period concepts; accession and original acceptance evidence not audited. Coverage receipt measures counts, not historical V1 input availability at each decision.",
      "coverage_pct": null
    },
    {
      "name": "valuation",
      "weight_pct": 20,
      "status": "partial",
      "source": "SEC shares/class and Alpaca SIP",
      "reason": "Historical class identity, disclosed share timing, split basis and exact historical quote not proven; source substitution equivalence unproven. Coverage receipt measures counts, not historical V1 input availability at each decision.",
      "coverage_pct": null
    },
    {
      "name": "growth",
      "weight_pct": 20,
      "status": "partial",
      "source": "SEC comparable annual revenue",
      "reason": "Original comparable periods and concept identity, amendments and filing cutoff not audited. Coverage receipt measures counts, not historical V1 input availability at each decision.",
      "coverage_pct": null
    },
    {
      "name": "profitability",
      "weight_pct": 15,
      "status": "partial",
      "source": "SEC same-period operating/net/gross margin",
      "reason": "Exact fallback branch and filing availability per issuer not audited. Coverage receipt measures counts, not historical V1 input availability at each decision.",
      "coverage_pct": null
    },
    {
      "name": "cash_flow",
      "weight_pct": 15,
      "status": "partial",
      "source": "SEC annual operating cash flow/capex/revenue",
      "reason": "Original consolidated concepts and same-period availability not audited. Coverage receipt measures counts, not historical V1 input availability at each decision.",
      "coverage_pct": null
    },
    {
      "name": "risk",
      "weight_pct": 10,
      "status": "not_reproduced",
      "source": "V1 financial review; market-only 63-session or 5-session fallback",
      "reason": "Historical full financial review/watch flags and original source-bound fallback equivalence unavailable. SIP bar count cannot establish V1 risk reconstruction.",
      "coverage_pct": null
    }
  ],
  "pit_matrix_sha256": "4f87f679dd3960fdee4e0da1263c0e0acc7750d479ba1505df489893c18237ac",
  "pit_verified": false,
  "historical_universe_verified": false,
  "survivorship_label": "current_universe_only",
  "universe_first_verified_at": "2026-12-05T20:03:10+00:00",
  "statistics": {
    "null_seed": 20261217,
    "null_algorithm": "sha256-rank-v1",
    "null_count": 1000,
    "portfolio_size": 5,
    "hac_lag": 1,
    "hac_reason": "Adjacent monthly H=21 outcome windows may overlap; Bartlett Newey-West lag one fixed before outcomes.",
    "ic_method": "monthly_spearman_average_rank",
    "std_assumption_min": 0.05,
    "std_assumption_max": 0.1,
    "confidence_interval_pct": 95,
    "currency": "EUR",
    "benchmark": "SPY",
    "roundtrip_cost_bps": 20,
    "roundtrip_slippage_bps": 10,
    "roundtrip_other_cost_bps": 10,
    "missing_economic": "block_formation",
    "missing_ic": "retain_eligible_denominator_exclude_missing_pairs",
    "missing_month_hac": "unmeasurable",
    "fx": "point_in_time_available_at_execution",
    "corporate_actions": "verified_or_unmeasurable"
  },
  "gates": {
    "min_matched": 30,
    "min_coverage_pct": 80,
    "min_test_months": 12,
    "preferred_calendar_months": 36,
    "success": "positive_mean_ic_and_positive_t95_lower_and_positive_hac_lower_and_top5_above_null_median",
    "failure": "adequate_evidence_but_primary_ic_gate_not_met",
    "mixed": "primary_and_economic_disagree",
    "inconclusive": "pit_failed_or_coverage_failed_or_duration_failed_or_hac_unmeasurable_or_dependence_reverses",
    "current_status": "BELIRSIZ_PILOT"
  },
  "publication": {
    "raw_persistence": false,
    "provider_response_persistence": false,
    "derived_only": true,
    "real_backtest": false
  },
  "coverage_probe": {
    "status": "completed_one_time_counts_only",
    "workflow_created": true,
    "permissions": "contents: read",
    "trigger": "workflow_dispatch",
    "scope": "667 symbols including SPY; 666 issuer filing counts; SPY SEC N/A",
    "daily_bars": "distinct session count and first/last session; paginate completely; no market operands published",
    "sec": "count unique original 10-K/10-Q accessions; include older submissions pages; acceptance timestamp valid and timezone-aware proportion; amendment counts separate if audited",
    "output": "symbol identifiers, counts, dates, coverage percentages, fixed error codes only",
    "missing": "null not zero on unavailable or incomplete pagination; separate completed/partial/error counts",
    "secrets": "existing Alpaca secret only; no credential or body logs",
    "no_automatic_fallback": true,
    "evidence": {
      "run_id": 50028077442,
      "artifact_id": 17103321585,
      "source_receipt_sha256": "fd7e8552bfa7bad878c9474d69276e078fb830f06c58a32982ad749cadebd78b",
      "artifact_json_sha256": "7d043e0178308f053b5350239883dce3b3a93a07200a30ca098895bde150159a",
      "sip_completed": 667,
      "sip_nonempty": 667,
      "sip_bar_count": 1199019,
      "sip_first_session": "2019-01-02",
      "sip_last_session": "2026-12-16",
      "sip_symbols_at_first_session": 480,
      "sip_symbols_at_last_session": 666,
      "sip_symbols_at_both_bounds_with_2001_bars": 479,
      "spy_bar_count": 2001,
      "sec_completed": 666,
      "sec_original_filings": 18998,
      "sec_acceptance_count": 18998,
      "sec_annual": 4685,
      "sec_quarterly": 14313,
      "sec_amendments": 487
    }
  },
  "receipt_sha256": "8a694f53ac9dae022d63218cbfed3275361d81f20b805b081fc948c7bdd440c5"
}
```
