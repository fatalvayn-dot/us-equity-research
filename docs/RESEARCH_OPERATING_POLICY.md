# Atlas — güncel araştırma ve ürün politikası

> Bu dosya ürün akışını ve kullanıcı sınırlarını özetler. Yazılım geliştirme, kabul kapıları, paralel çalışma, model yetkisi ve eski kuralların önceliği için tek yetkili belge [ATLAS_GOVERNANCE.md](ATLAS_GOVERNANCE.md)'dir. Bu dosyadaki veya tarihli belgelerdeki çelişen hükümler uygulanmaz.

## Ürün akışı

1. İlgili piyasalardaki şirketleri mümkün olduğunca keşfet; evren eksikse mevcut adaylarla ilerle.
2. Katılım durumunu uygun / uygun değil / belirsiz olarak sınıflandır. Çözülemeyen belirsizler şartlı araştırmaya devam eder.
3. Uygun ve şartlı adaylara mevcut güvenilir finansal veri ve haberlerle ön puan üret. Kritik olmayan eksikler araştırmayı durdurmaz; eksik kapsam görünür kalır.
4. Derin araştırmada sektörün kritik finansal, değerleme ve risk girdilerini doğrula. Kritik veri bulunamazsa yalnız ilgili şirketin derin puanını/kararını beklet.
5. Ön puan ile derin yatırım uygunluğu puanını ayrı sakla. Puanlama kriterleri ve ağırlıkları değişmez değildir; yatırım uzmanı/model yöneticisi bunları kanıta dayalı, sürümlenmiş sektör modelleriyle geliştirebilir.
6. Şirket, haber, fon/yatırımcı hareketi, uzman görüşü, şirket planı ve hedeflerini erişilebilir kaynakları ve tarihleriyle araştır. Kaynağı veya sonucu uydurma.
7. Raporu bulunan şirket için gerekçeli AL / TUT / SAT / BEKLE kararı üret. Puan tek başına karar değildir. Katılım uygunluğu teyit edilmeden AL üretilemez.
8. Kararları tarih, veri kesimi, kaynak ve model sürümüyle kaydet; kısa/orta/uzun vadeli ileriye dönük sonuçları izle. Tarihsel backtest ürün akışında yoktur.

## Kullanıcı sınırları

- Bankacılık ve sigortacılık yatırım evreni dışındadır; uygun model bulunmayan sektörler genel modelle zorla puanlanmaz.
- Kaldıraç, opsiyon, marjin ve vadeli işlem önerisi yoktur.
- Gerçek emir, otomatik para dönüşümü, ücretli servis veya abonelik yoktur.
- Kişisel portföy verileri kamuya açık depoya yazılmaz.
- Eksik veri sıfır yapılmaz; kaynak, finansal sonuç ve performans uydurulmaz.
- Ham fiyat, hacim, piyasa değeri ve ham sağlayıcı yanıtları yeni artifact/log/raporlara yazılmaz; yalnız izinli türetilmiş metrikler ve kaynak kanıtı kullanılır.
- 13F bilgisi açıklanma tarihinden önce biliniyormuş gibi kullanılamaz.
- Türkçe rapor ve durum bildirimi üretilir; makine alanları ve kaynak etiketleri değiştirilmez.

## Kaynak politikası

Yahoo Finance → SEC EDGAR → Nasdaq → Finnhub sırası ilk geçerli alanı maliyet/verimlilik amacıyla bulmak için başlangıç sırasıdır. Kritik finansal alanlarda bağımsız doğrulama ve kaynak semantiği kontrolü gerekir. Sonraki sağlayıcıya ihtiyaç yoksa sorgu gönderilmez. Erişilemeyen/izin verilmeyen servis sorgulanmış gibi gösterilmez. Ücretsiz ve mevcut erişimle alternatif kaynak değerlendirmesi yapılabilir.

## Kabul ve ilerleme

Teknik doğrulama, gerçek veri doğrulaması, araştırma/karar doğrulaması ve yatırım performansı doğrulaması ayrı raporlanır. Birindeki başarı diğerinin yerine geçmez. Bağımsız şirket ve modüller paralel ilerler; yalnız gerçek bağımlılık bekler. Ayrıntılı ve bağlayıcı geliştirme kuralları [Atlas yönetişim politikasındadır](ATLAS_GOVERNANCE.md).
