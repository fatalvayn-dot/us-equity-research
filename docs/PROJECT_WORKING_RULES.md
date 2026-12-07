# Yatırım Radarı: kalıcı çalışma kuralları

Bu kurallar 7 Aralık 2026 kullanıcı talimatıyla tüm proje turlarında uygulanır.

1. Kanıt: Her tamamlandı/geçti/düzeldi iddiası commit SHA, PR, koşu, dosya veya gerçek sayısal çıktı ile desteklenir. Sayı ve hash çıktısından aynen alınır; tahmin kanıt değildir.
2. Uydurma yok: Kaynakta olmayan isim, tarih, sayı, URL ya da sonuç yazılmaz. Çalıştırılamayan/okunamayan iş, nedeniyle belirtilir. Gerçek veri, test, deneme ve örnek dışı sonuç ayrı yazılır.
3. Kapsam: Yalnız istenen değişiklik yapılır. Yan bulgu raporlanır, ayrı iş önerilir. Açık talimat olmadıkça V1 puan dosyası, 667 sembollük evren, canlı defter, kapanış akışları ve SHA değerleri sabittir.
4. Hız: Başlamadan soru sorma; makul varsayımı rapor başında belirt ve ilerle. Yalnız geri alınamaz ve iki yönlü kararda dur. Önce uçtan uca çalıştır, sonra iyileştir. Geçmiş turları tekrarlama.
5. Kontrol: Önce sınır testi ve gerçek koşu; PR öncesi yerel, merge öncesi GitHub testi. Kritik zamanlı işte yedek dilim ve görünür başarısızlık uyarısı gerekir. Kaynak doğrulanmazsa açık nedenle dur, sessizce eski pakete dönme. Aynı hata koşulunu tekrar dene.
6. Tekrar eden hata: İkinci oluşumda kök nedeni ve kalıcı çözümü kanıtla.
7. Rapor: Türkçe, bir ekran. Tek satır BAŞARILI/KISMİ/BAŞARISIZ; kanıtlı yapılanlar; doğrulanmayanlar ve riskler; dokunulmayan V1 SHA, 667 sembol ve canlı defter; sonraki tek adım.
8. Yetki: Gerçek emir, ücretli API, kaldıraç veya opsiyon yok. Anahtar yalnız GitHub secrets’ta kalır. Teyitsiz AL yok, doğrulanmamış şirket sayılmaz; 5.000 kota veya zorunlu hedef değildir.
