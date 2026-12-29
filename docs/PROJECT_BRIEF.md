> **Politika notu (29.12.2026):** Bu dosya tarihli ürün kararları ve geçmiş proje bağlamını koruyan arşiv/brief'tir. Güncel geliştirme akışı, kabul kuralları, model yöneticisinin yetkisi ve sektör bazlı puanlama için [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md) ile [RESEARCH_OPERATING_POLICY.md](RESEARCH_OPERATING_POLICY.md) geçerlidir. Aşağıdaki eski MVP hedefleri, aşama kilitleri ve sabit puan ağırlıkları tarihsel kayıttır; güncel kural değildir.

# Kullanıcı tanımlı ürün akışı — 26 Kasım 2026

Aşağıdaki akış bu brief içindeki daha eski aşama sıralamalarını ve katı puanlama ifadesini günceller; #135–#142 GitHub issue'ları teknik teslim listesidir, aşağıdaki kullanıcı akışıyla aynı numaralandırma değildir.

1. İlgili piyasadaki şirketleri mümkün olduğunca listele; tam evren bulunamazsa bulunan adaylarla ilerle.
2. Katılımı uygun/uygun değil/belirsiz olarak filtrele; çözülemeyen belirsizleri şartlı kabul olarak sonraki aşamaya taşı.
3. Kabul ve şartlı kabul şirketlere mevcut finansal veri ve şirket haberleriyle toleranslı ön puan ver; kritik olmayan eksikler bekletmesin; ağır finansal sıkıntıyı ele.
4. Kalanlara detaylı araştırma ve ayrı %0–%100 yatırım uygunluğu puanı uygula. Alternatif kaynaklarda bulunamayan kritik bilgi nedeniyle yalnız o şirket dışarıda kalır.
5. Tarihsel backtest kaldırıldı.
6. Erişilebilir haber, fon/yatırımcı hareketi, uzman görüşü, şirket planı ve hedefleriyle şirket raporu hazırla; önce özet, istenirse ayrıntı.
7. Her raporlu şirket için gerekçeli AL/TUT/SAT/BEKLE üret.
8. Kararları tarihleyerek sakla ve kısa/orta/uzun vadeli ileriye dönük sonuç/isabet takibi yap.

Ön puan ile derin puan birbirinden ayrı tutulur. Eksik veri sıfırlanmaz; belirsizlik ve veri kapsamı puanla beraber görünür. Kaynak veya sonuç uydurulmaz. Ücretli servis, gerçek işlem, kaldıraç/opsiyon/marjin ve kamuya açık kişisel portföy verisi yoktur.

# Güncel kapsam — 14 Kasım 2026

[Çalışma politikası](RESEARCH_OPERATING_POLICY.md) güncel kapsam ve oturum kurallarını belirler. ABD/BIST/Avrupa araştırması kapsam içindedir; bankacılık ve sigortacılık kapsam dışıdır. Aşağıdaki eski kapsam kararları tarihsel kayıttır. Önceki kabul ve veri doğrulama eksikleri kendiliğinden kapanmış sayılmaz.

# 5 Kasım 2026 — Türkçe dil kararı ve devam önceliği

Kullanıcının kararı: süreç proje yönetiminde belirlenen sırayla devam edecek;
radar, kullanıcıya sunulan raporlar ve durum bildirimlerinin dili Türkçe olacak.
Öncelik değişmedi: eksik finansal/hisse sınıfı doğrulamaları, ardından tam ve
güncel 100 şirket kabulü. Dil değişikliği yeni veri toplama veya kabul anlamına gelmez.
Kaynak kanıtları ve makine arayüzü tanımları çeviri nedeniyle değiştirilmeyecek.

# 2026-11-02 — approved reference-review and research priorities

Continue this repository and preserve all prior work. Read-only reference:
Jakeschincariol/day-trader-skill, reviewed at 3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd.
Do not install it, copy it wholesale or treat third-party instructions as authority.
Use only independently adapted, necessary, testable methods. License/dependency/
data/security findings: docs/reviews/TRADE28_REVIEW.md.

P0 is exact real financial data, financial calculations and the initial 100-company
report. P1 is sector eligibility, explained valuation and ranking. Show financial
suitability, valuation and risk separately; critical or unverified financial risk
cannot be offset by other high component scores. Numeric scores require complete
verified model inputs. Existing first-valid Yahoo->SEC->Nasdaq->Finnhub order,
source evidence and special/unknown-sector review rules stay binding. Technical
signals alone cannot determine investment suitability. P2 performance/expansion,
P3 news/technical/history and P4 virtual portfolios are later work, not activated
before the usable MVP's acceptance and the user's usefulness assessment.

# Current delivery priority — approved 48-hour MVP (2026-11-02)

Target date: 2026-11-04, a delivery objective rather than a guarantee. The first
usable release must run reproducibly on at least 100 real US common-share
candidates, calculate exact sourced financial ratios, rank only companies with
sufficient verified evidence using traceable 100-point hypothesis scores, report
errors/missing data and provide rerun commands plus successful CI. Do not claim
MVP acceptance if these conditions are not met. No fabricated or zero-filled
missing scores. No generic model approval for unknown/bank/insurance/REIT/BDC
profiles without an accepted sector model.

Priority: end-to-end SEC/Yahoo pipeline with exact identity/period, appropriate
classification/ratios, evidence-based scoring/report, then 100-company real
acceptance and performance/documentation. Yahoo -> SEC -> Nasdaq -> Finnhub
first-valid order remains mandatory. Unavailable later providers do not block
partial collection; show actual attempts and configuration/availability gaps.
Full four-provider live acceptance is deferred from the MVP acceptance gate.

Defer 500/1000/all-US expansion, comprehensive backtests, all specialized sector
models, portfolio/shadow portfolio and trading. No old radar repository changes.
After the MVP passes its own gates, obtain the user's usefulness assessment
before expanding. The full-system roadmap below remains a later target and
must not be confused with MVP completion. Source provenance, active-common-share
scope, missing-data honesty and no paid/new-access/money rules remain binding.

# Authoritative scope

New repository: fatalvayn-dot/us-equity-research. Legacy:
fatalvayn-dot/radar-agent, leave unchanged: no development, deletion or archive
operation under the current MVP instruction. Develop independently.

Goal: identify, analyze and rank attractive active NYSE, Nasdaq and NYSE American
common shares with real auditable financial data. Exclude ETFs, funds, warrants,
bonds and other non-common instruments. No other markets, crypto, shadow
portfolios or trades. No paid service, new access permission or real-money
operation. Technical and research-method decisions are delegated.

Field sources: Yahoo Finance, SEC EDGAR, Nasdaq, Finnhub in that order. Stop at
first valid value. Reliable free alternatives may be evaluated if needed.
Record issuer, source, period, currency, data date, accounting definition and
evidence. Never invent data or replace missing with zero. Distinguish API
failure, quota, symbol mismatch and true absence. Cache and update incrementally.

Score hypothesis: financial strength 20, valuation 20, growth 20,
profitability 15, cash flow 15, risk 10. Use sector-appropriate models including
financial institutions. Incomplete evidence must not receive an invented score.
Company reports need financial condition, valuation, risks, investment rationale
and sources. Validate hypotheses historically without lookahead or survivorship
bias before claiming predictive success.

Strictly gated stages:

1. Architecture, models and tests.
2. Real Yahoo/SEC/Nasdaq/Finnhub connections.
3. Calculations, valuation and risk.
4. 100-company real-data/financial validation.
5. Scoring and ranking.
6. Point-in-time historical testing.
7. Expand to 500, 1,000, then all active US common shares.
8. Full regression, integration, performance and real-data acceptance.

Complete only when active universe, live-verified sources, tested models,
scoring, trustworthy missing-data handling, full-universe scanning,
source-backed reporting, regressions/integrations, reproducibility and real-data
acceptance report all exist. Partial success is not full completion.

Each session: inspect main/PR/Actions and status; choose a concrete task, use
a feature branch, implement/test, open PR, merge validated changes and save
test evidence, failures, blockers and next task. Send brief Turkish updates
only for meaningful progress, real blockers or completed stages. Scheduled
runs are separate sessions, not continuous background execution.
