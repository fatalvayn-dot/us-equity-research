# Faz R — katılım kanıt ölçümü (aşama 2)

Kaynak yöntem aynen docs/reviews/US_PARTICIPATION_METHOD_PROFILE_2026_12_03.md; aktif profil yok. S&P PDF SHA/sürüm sabitlenmedi; görünen %5 gelir toleransı, 36 aylık ortalama özsermaye piyasa değeri tabanlı <%33 faizli borç eşiği sadece aday yöntem, uygulanmadı. Nakit kriteri sürüme bağlı ve belirlenmemiş. Kullanıcı banka/sigorta/alkol dışlaması korunur. Kod mevcut definite_primary_activity_exclusion fonksiyonunu kullanır; geniş SIC kodundan olumlu/olumsuz karar türetmez.

Örneklem: eski 100 şirket (3 Aralık, tarihsel 0 uygun/4 uygunsuz/96 belirsiz) ve ilk ledger koşusundaki 134 şirket. Kimlik kesişimi tek sorgulanır. Yeni ölçüm yalnız SEC kaynaklıdır. Önceki DG/TGT dışlama makbuzları şirket siteleri olduğundan SEC-only yeni ölçümde tek başına kabul edilmez; tarihsel kullanıcı dışlaması değişmez. DRI ve TXRH için özgün SEC 10-K alkol satış yüzdesi doğrudan doğrulanır. SIC makbuzunda accession yoktur (issuer metadata, uydurulmaz). SEC CompanyFacts içinde yalnız aynı yıllık dosya accession/form/filing tarihi/period end, USD, süre/anlık bağlam ve tekil değerli kavramlar gözlenir. Bu aday muhasebe kalemleri yöntem tanımı veya tüm faizli borç/gelir kapsamını kanıtlamaz. Şirket başına kriter durumları ve SEC kaynak SHA'sı, erişim numarası, kavram, bağlam, değer makbuzu yayımlanır; tam SEC yanıtı, piyasa değeri, fiyat, hacim ve mutlak hedef yoktur. CompanyFacts ham contextRef kimliğini sağlamaz; bağlam makbuzu rapor dönemini ve birimi verir.

| Kriter | Otomatik durum |
|---|---|
| Kesin banka/sigorta veya alkol ana faaliyet SIC | Belirleyici dışlama, doğrulanmış SEC kimliği ile |
| Alkol satışına açık SEC 10-K ifadesi | DRI/TXRH için belirleyici kullanıcı dışlaması |
| Yasak faaliyet yokluğu ve bütün segmentler | Belirsiz; SIC yokluk kanıtı değil |
| Borç ve faiz geliri kavramları | XBRL aday kalem envanteri, kesin oran değil |
| Faizli borç / 36 aylık ortalama özsermaye piyasa değeri | Belirsiz; onaylı yöntem, güvenilir dönemsel pay sayısı ve aynı bazda geçmiş fiyat eksik |
| Uygunsuz gelir oranı | Belirsiz; tüm faaliyet ve faiz geliri kapsamı eksik |
| Faizli nakit/menkul kıymet | Belirsiz; geçerli sürüm ve tanım eksik |
| Menkul kıymet sınıfı, metodoloji ve sürüm | Belirsiz; bağımsız kanıt gerekli |

Ücretli geçmiş veri veya lisans gerektiren çözümler NO-GO. Ücretsiz çözüm adayı: resmi yöntem dosyasının erişim izni dahilinde SHA/sürüm doğrulaması, SEC dönemsel pay sayısı ve orijinal dosya ile sınıf kontrolü, izinli Alpaca geçmişiyle bellek içi hesap (bölünme ve veri kapsamı doğrulanırsa); segment dipnotlarının manuel/kanıta bağlı ayrıştırılması. Bu PR bu çözümleri uygulamaz ve AL kapısını açmaz. En çok 501 SEC GET, 5/s, hata gövdeleri yayımlanmaz. Read-only ölçüm; artifact 7 gün. Aşama 1 raporu ve korunan sistemler değiştirilmez.
