# V4 — Arayüz ve kullanım akışı

## Korunan yapı
Kullanıcının gönderdiği V3 Git arşivi temel alındı. Eski kaynak dosyaları silinmedi. Tüm modeller ve migration dosyaları, planlama ve risk hesaplama algoritmaları, senaryo karşılaştırma ve uygulama mantığı, hesap yönetimi, çalışma geçmişi ve rozet kuralları değişmedi. 61 eski test fonksiyonunun içeriği AST karşılaştırmasıyla doğrulandı. Yeni işlemler ayrı view/form veya mevcut güvenli işlemlere bağlantı olarak eklendi. Yeni bir veritabanı migration'ı gerekmiyor.

## Değişiklikler
- Sol menü ve mobil açılır navigasyon.
- Dashboard üzerinden görev tamamlama ve isteğe bağlı süre kaydı; işlem sonrası dashboard'a dönüş.
- Ders detayında ilgili sınavlar, hızlı ilerleme düzenleme ve toplu ders notu ekleme. Toplu ekleme her satır için bir not oluşturur, sayfa ve süre alanları daha sonra düzenlenebilir.
- Sınav formunda ilgili dersin notları görünür; backend sahiplik ve ders kontrolü sürer. Ders içinden açılan sınav formu ilgili derse döner.
- Planlayıcıda kompakt yedi günlük kart takvimi, günü doğrudan düzenleme, haftalık düzen ve tarih istisnalarını aynı sayfada yönetme.
- What If? için hazır kapasite seçenekleri, açılır gelişmiş alanlar, kompakt 14 günlük alternatif plan.
- Açıklayıcı etiketler, Reality Check ilerleme çubuğu, iyileştirilmiş Türkçe mizah.
- Renkler mevcut koyu/lavanta/şeftali paletine yakın tutuldu. Büyük modal pencereler yerine erişilebilir açılır alanlar tercih edildi. Tam kapsamlı grafikler eklenmedi.

## Gerçek doğrulama
- 16/16 bağımsız Python algoritma testi başarılı.
- Python derleme ve iki JavaScript sözdizimi kontrolü başarılı.
- Şablonlarda blok dengesi ve blocktrans içindeki blok etiketleri için statik kontrol başarılı. Bu kontrol Django render testi değildir.
- 61 eski test korundu; 7 yeni test eklendi. Beklenen toplam 68. Bu ortamda Django kurulu değil, paket indirme işlemi başarısız; 68 test çalıştırılmadı. Tarayıcı ve canlı yayın doğrulaması da yapılmadı.

## Yerel kabul testi
1. V3 klasörünü yedekle, V4 kaynak dosyalarını aktar. .git, .env, .venv, db.sqlite3 dosyalarını koru.
2. python manage.py check
3. python manage.py makemigrations --check --dry-run
4. python manage.py test (beklenen 68 test, OK)
5. python manage.py collectstatic --noinput
6. python manage.py runserver
7. Mevcut hesap ve derslerin durduğunu, sol menü ve mobil menüyü kontrol et.
8. Ders detayından iki notu topluca ekle; sayfa bazlı ve yüzdelik ilerlemeyi güncelle; düzenleme ve silme bağlantılarını kontrol et.
9. Aynı dersten sınav aç, doğru ders/not kapsamını seç, kaydet ve derse dönüşü kontrol et.
10. Haftalık kapasiteyi düzenle, özel bir günü 0 yap, mevcut dakika sınırının korunmasını kontrol et.
11. Dashboard'da bugünkü görevi süre girerek tamamla; Reality Check geçmişini kontrol et.
12. What If? hazır senaryosunu ve gelişmiş ayarları karşılaştır; uygulamadan gerçek planın değişmediğini kontrol et. Uygulama davranışını ayrı test et.
13. Rozet, geçmiş, dil, giriş/çıkış ve parola sıfırlama akışlarını tekrar doğrula.
14. Tüm kontroller tamamlandıktan sonra GitHub'a push yap. Rapor ekran görüntülerini nihai arayüzden al.
