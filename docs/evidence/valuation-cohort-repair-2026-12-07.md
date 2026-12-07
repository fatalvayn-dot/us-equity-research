# Değerleme durumunun Fresh100 kohortuyla yeniden üretimi

- [İlk hata 46610097654](https://github.com/fatalvayn-dot/us-equity-research/actions/runs/46610097654): 100 adayın karşısına eski finansal koşu 44526775886 seçildi. Çakışma 0. Paket yeniden yayımlanınca 5 ve 6 Aralık koşularının güvenlik kontrolü durdu.
- Arşiv kaynak koşusu 46611758147: finansal kanıt 15472056294, değerleme kanıtı 15471737256, finansal kaynak arşivi 15471877852. Yeni SQLite yalnız doğrulanmış özgün gözlemlerden üretilir; eski SQLite veya uyuşmayan finansal paket kullanılmaz. Kaynaklar tekrar çağrılmadığı için çalışma taze fiyat, yeni puan veya karar değildir.
- Kanıt: PR koşusundaki `valuation-cohort-rebuild-proof` içinde `mismatch.log`, `rebuild.json`, `verified.json` ve mühürlü `checkpoint/`. Özgün değerleme raporunun tarihi korunur.
- Canlı değerleme hattında önce aday, finansal paket, değerleme satırları ve devam planı tam (CIK, sembol) eşleşir. Run kimliği, dosya hash’leri ve kaynak gözlemleri de doğrulanır. Uyuşmayan/hatalı pakette daha eski duruma geçilmez; hata anotasyonu ve koşu özeti oluşur. Başarısız koşu devam paketi yayımlamaz.
- Zamanlama: 12:17 ve 12:52 TSİ. Yedek, aynı günün doğrulanmış paketi varsa yeni kaynak çağrısı yapmaz.
