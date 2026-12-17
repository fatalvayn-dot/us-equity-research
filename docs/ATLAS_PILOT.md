# Atlas • ABD pilotu

Atlas, mevcut araştırma evreninden seçilen 25 şirketlik bir deneydir.
Seçim sektör çeşitliliği ve kaynak erişimi gözetilerek elle yapıldı. Evren
ABD piyasasını temsil etmez. Sektör sınıfları araştırma gruplarıdır.
Ön puan, finansal veri kapsamı ve güven ayrı gösterilir. Başarı olasılığı
hesaplanmaz. Portföyler yalnızca simülasyondur.

## Çalıştırma

Python 3.12 ve Git yeterlidir. Depo kökünde bir kere kaynakları alın.

```sh
mkdir -p build/inputs
git clone --depth=1 -b us-score-ledger --single-branch https://github.com/fatalvayn-dot/us-equity-research.git build/inputs/scores
git clone --depth=1 -b us-forward-ledger --single-branch https://github.com/fatalvayn-dot/us-equity-research.git build/inputs/forward
export PYTHONPATH=src:.
python -m unittest discover -s tests -p test_atlas_pilot.py
python -m scripts.atlas_pilot --out build/offline
python -m scripts.atlas_pilot --symbol AAPL --out build/query
```

İlk komutlar defterlerin kopyalarını alır. Kopyalar günlük tarama öncesi
`git -C build/inputs/scores pull --ff-only` ve
`git -C build/inputs/forward pull --ff-only` ile yenilenir.
Her defter kendi bütünlük kontrolünden geçer. Çevrimdışı mod fiyat
geçmişi üretmez. Ekran çıktı klasöründeki `Atlas.html` dosyasıdır.

GitHub Actions üzerinde **Atlas US pilot** koşusunun **atlas-us** paketini
indirip açın. Kapanış sonrası ana ve yedek saatler salı–cumartesi 04.40
ve 07.40 UTC. Ana dalda elle de başlatılabilir. GitHub zamanlaması
dakika garantisi vermez. İş yalnızca okuma yetkisiyle çalışır.
`--live` kipinde mevcut Alpaca SIP ve SEC erişimleri kullanılır.
Ücretsiz dil modeli yalnızca mevcut etkinleştirme ayarı ve anahtarıyla
çalışır. Gizli anahtarları yerel dosyaya kopyalamayın.
Ham fiyatlar, API cevapları ve modelin serbest metni kaydedilmez.
Yerel fiyat kutusu hiçbir yere gönderilmez. 666 şirketin içinden tek
sembol için `--symbol` kullanılabilir. Bu çağrı günlük kaydı değiştirmez.

## Hesap ve kanıt sınırları

- Kimlikler mevcut CIK ve sembol eşlemesinden gelir. K2 puanı ön araştırmadır.
  7 günü aşmış puan yenileme gerektirir. Eksik finansal alanlar sıfır değildir.
  Bilinen katılım ihlali yalnızca uyarıdır. Şu anda 3 Aralık tarihli yerel
  faaliyet kanıtı kullanılır. Diğerleri teyitsiz kalır. AL için gerekli
  bağımsız tam finansal teyidi bu sürüm üretmez.
- İç ağırlıklar kodda WEIGHTS tablosundadır. Sektöre özel değerleme henüz yok.
  Momentum, SPY farkı, hareketli ortalamalar ve zirve yakınlığı trend puanını
  oluşturur. Basit RSI, MACD ve oynaklık ayrı teşhislerdir. Bazı göstergeler
  aynı bilgiyi taşır. K2 bileşenleriyle çifte sayım ayrıca sınanmalıdır.
- 790 takvim günlük düzeltilmiş kapanış penceresinde, 5/21/63/126 seanslık
  log değişimleri sürenin kareköküyle ölçeklenir. Beşer seans aralıklı
  örnekler arasından Öklid uzaklığına göre en yakın 25 geçmiş örneğin
  ertesi kapanıştan itibaren getirileri kullanılır. Yalnızca veri kesiminde
  sonucu bilinen örnekler eğitime girer. Bağımsız geçmiş performans sınaması yapılmaz.
  Ortanca hedef, yaklaşık %20–80 örnek aralığı ve hedefi gören örneklerin
  ortanca ilk temas süresi raporlanır. Aralık kalibre edilmemiştir.
  %0,20 ve altında mutlak merkez değişimi kararsız kalır.
- Giriş, kayıt sonrası ilk takvim kapanışı. Vade girişten H seans sonradır.
  Temas düzeltilmiş kapanışta ölçülür. Gün içi temas sayılmaz. Başlangıca
  göre USD toplam getiri vekili kullanılır. Kullanıcının girdiği fiyata
  uygulanan oran örnek bir dönüşümdür. Bölünme ve temettü gerçekleşirse
  işlem fiyatıyla doğrudan karşılaştırılamaz. Net sonuçta 20 baz puan
  gidiş dönüş varsayımı, kıyasta maliyetsiz SPY var. Vergi, kur ve gerçek
  kayma modellenmez.
- Temel, Trend ve Karma portföyleri beşer %20 pay ayırır. Yeterli aday yoksa
  boş paylar nakitte kalır. 21 seanslık dilimler çakışmaz. İleri tarihli
  plan gerçekleşmiş işlem sayılmaz. Eksik veri başarıya veya sıfıra dönüşmez.
- Hata takibi aynı vadede en az 50 sonuç ve 10 ayrı giriş tarihiyle alternatif
  hedef üretir. Ortanca tahmin hatasının yarısı ±3 puanla sınırlıdır.
  Yeni alternatifin mutlak hata farkı ileri tarihte ölçülür. Asıl modeli
  otomatik değiştirmez. Tahminler örtüşebilir. Tam dönem dışı kabul için
  bağımsız dönemler, farklı piyasa koşulları ve maliyet duyarlılığı gerekir.
- İlk ana dal çalışması [ilk tahmin kaydını](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/50103158072)
  sabit zincir özetiyle doğrular. Sonrasında deney defteri aynı dalın önceki Actions paketinden sürdürülür. 30 günlük
  saklama uzun süreli arşiv değildir. Yeni paket geçmişi taşır. Süresi geçen
  kayıt ve bozuk zincirde işlem durur. Takvim 2027 sonuna kadardır. En uzun
  vade bu sınırı aşmadan önce takvim güncellenmelidir.
- Henüz genel haber, merkez bankası, küresel olay ve yönetim bağlamını
  tüm şirketlerde kapsayan bir uzman yoktur. Yeni modelin kalıcı olması
  için kaynak kapsamı, yön başarısı, hedef hatası ve net kıyas farkı ayrıca izlenmelidir.
