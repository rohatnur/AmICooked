# AmICooked – Doğrulama ve teslim kontrolü

## Bu paket hakkında

Gönderilen Git arşivindeki Accounts ve Courses kaynak kodları ve eski migration dosyaları temel alınmıştır. Yeni modüller ayrı Django uygulamalarında geliştirilmiştir. Önceki 7 Accounts ve 14 Courses testi korunmuştur. Yeni migration dosyaları eklenmiştir. `.env.example` içeriği doldurulmuş, UTF-16 kodlamalı requirements.txt UTF-8 olarak düzeltilmiştir. Yerel kullanıcılar, gizli anahtarlar ve `.git` bu ZIP içinde yoktur.

## Gerçek test durumu

- Kaynak Python dosyalarının sözdizimi `compileall` ile kontrol edilmiştir.
- İki JavaScript dosyası `node --check` ile kontrol edilmiştir.
- Saf Python algoritma testleri çalıştırılmıştır. Güncel terminal çıktısı `engine-test-results.txt` dosyasındadır.
- Bu ortamda Django ve ilgili bağımlılıklar kurulu değildir. Paket indirme işlemi ağ/DNS hatası nedeniyle yapılamamıştır. Django check, migration, ORM, şablon render ve entegrasyon testleri bu ortamda çalıştırılmamıştır. Kullanıcının yerel ortamında doğrulanacaktır. Eski 21 testin kullanıcı tarafından ilk geliştirme aşamasında başarılı çalıştırıldığı biliniyor; değişikliklerden sonraki sonuç henüz doğrulanmamıştır.
- Render, Neon, gerçek e-posta, mobil tarayıcı ve HTTPS testleri yapılmamıştır. Uygulama bu paketle kendiliğinden canlıya alınmaz.

## Tasarım kararları / sınırlamalar

- İlk arayüz koyu lacivert-mor, lavanta ve şeftali vurgulu seçilmiştir. Renk değişkenleri CSS'de merkezi tutulur.
- Plan ekranı 7 gün, What If? uygulaması 14 gün, tahmin ufku en fazla 366 gündür. Sınav günü o sınavın hazırlık süresine dahil değildir. Aynı not bir kez planlanır. Yeterli günlük kapasite varsa normal derslere de yer ayrılır. Tercih edilen ders senaryosu önceliği değiştirebilir.
- Risk formülü tasarım raporundaki 0.50 hazırlık eksiği + 0.35 zaman baskısı + 0.15 rekabet şeklinde uygulanır. Hiç not yoksa puan verilmez.
- Notların gerçek zorluğu bilinmediğinden ilk kapasite modeli eşit lecture birimleri kullanır. Dakika sınırı ve süre tahmini isteğe bağlıdır; eksik zaman verisi için uyarı gösterilir.
- Tekrar/pratik için ayrı görev tipi ve zaman çizelgesi bu sürümde yoktur. Görevleri tamamlamak veya not ilerlemesini düzenlemek mümkündür; geçmiş tamamlanmış görevi geri alma ayrı bir özellik olarak uygulanmamıştır.
- Mizah, iki dilli hazır parçalar ve kararlı kombinasyonlarla üretilir; API yoktur. 400 bağımsız parça hedefinin tamamına ulaşılmamıştır. Risk yorumları için kayıtlı bağlam ve yakın geçmiş karşılaştırması kullanılır; günlük yorumlar çalışma hedefine dayanır.
- Mevcut raporlardaki tasarım ve gerçek uygulama arasındaki farklar son raporlara işlenmelidir. İngilizce/Türkçe ana arayüz çevirileri eklenmiştir; yerel tarayıcıda bütün hata ve form akışları kontrol edilmelidir.

## Kullanıcının alacağı SS'ler (başarılı testten sonra)

| Dosya | Gerçek işlem / beklenen sonuç |
|---|---|
| 23_final_migrations.png | python manage.py migrate tamamlandı |
| 24_full_test_results.png | python manage.py test çıktısında OK |
| 25_dashboard.png | teststudent ile dolu dashboard |
| 26_exam_creation.png | sınav adı, tarih ve not kapsamı |
| 27_weekly_capacity.png | yedi gün farklı kapasite |
| 28_special_off_day.png | tek tarihe 0 kapasite, diğer hafta aynı |
| 29_study_plan.png | günlük görevler, tarih ve tamamlanma |
| 30_cooked_analysis.png | risk, nedenler, geri sayım ve mizah |
| 31_what_if.png | mevcut ve alternatif risk karşılaştırması |
| 32_reality_check.png | gerçekleşen ilerleme ve gerçek süre kaydı |
| 33_badges.png | gerçek eylemle kazanılan rozet |
| 34_language_tr.png | Türkçe arayüz |
| 35_mobile_layout.png | tarayıcı mobil genişlikte taşmayan arayüz |
| 36_github_commit.png | gerçek yeni commit |
| 37_neon_tables.png | Neon tabloları, bağlantı parolası görünmeden |
| 38_render_live_site.png | canlı HTTPS adresi ve çalışan site |

Testler başarısız olursa önce hata çıktısını sakla ve düzelt; raporda başarısız testi başarılı göstermeyin. Reset URL'si, parola, .env, DATABASE_URL veya API/SMTP anahtarlarının ekran görüntüsünü alma.

## Manuel kabul senaryoları

1. İki ayrı hesap aç ve birinin ders/sınav/plan URL'sini diğer hesapta dene. Diğer kullanıcının kayıtları görünmemeli.
2. Bir lecture için 45 sayfa/20 tamamlanan sayfa gir. %44 olmalı. 50/45 reddedilmeli. Sayfasız notta yüzdelik ilerleme çalışmalı.
3. Aynı derste iki sınav ve ortak lecture oluştur. Plan aynı notu iki kere saymamalı. Başka derse ait notun sınav kapsamına eklenmesi reddedilmeli.
4. Haftalık 2/1/3/0/2/4/0 kapasitesi oluştur. Özel tarihe 0 gir, sonraki haftanın varsayılanı değişmemeli. Silince normal değer geri gelmeli.
5. Notları ve sınavı ekledikten sonra plan üret. Bir bugünkü görevi tamamla; ikinci gönderim ilerlemeyi iki kere artırmamalı. İlerleme değiştiğinde gelecekteki plan yeniden hesaplanmalı.
6. Kapasite yetmediğinde risk dökümü ve yetişmeyen notları kontrol et. Not olmayan sınav için skor olmamalı. Tüm notları bitirince risk 0 olmalı.
7. What If? önizlemesinden sonra sayfayı terk et; gerçek kapasite/plan değişmemeli. Önizleme sonrası Apply ile yalnızca gelecek 14 günün özel değerleri değişmeli. Geçmiş plan karşılaştırması gerçek veriyi değiştirmemeli.
8. Gerçek çalışma süresi kaydet. Reality Check karşılaştırmasını, rozet kazanımını, iki dil geçişini ve sayfa yenilemesinde aynı mizah bağlamını kontrol et.
9. Yeni öğrenci hesabı boş başlamalı. Sınav ve ders ekleme/silme, çıkış, giriş, parola sıfırlama ve mobil görünüm yeniden kontrol edilmeli.
10. GitHub ve canlı yayın işlemleri ancak testler başarılı olduğunda yapılmalı. Son raporlar gerçek uygulama ve test sonuçlarına göre güncellenmeli.
