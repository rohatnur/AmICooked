# V5 — final sürüm adayı

V4 kaynak arşivi temel alınmıştır. Yerel V4 sınav oluşturma düzeltmesi tekrar uygulanmıştır. Modeller, migration dosyaları, saf planlama algoritması ve mevcut 68 test korunmuştur. Yeni 6 Django testi eklenmiştir (beklenen toplam 74).

## Değişiklikler
- Menü masaüstü ve mobilde varsayılan olarak kapalıdır; açıldığında içeriği daraltmaz. Escape ve dış alana tıklama ile kapanır.
- Açık/koyu tema seçimi tarayıcı localStorage alanında saklanır; hesaba veya diğer cihazlara senkronize edilmez.
- Tek ortak takvim korunur. Normal çalışma / sınav hazırlığı görsel olarak ayrılır ve filtrelenebilir. Ders önceliği takvimden değiştirilebilir veya kaldırılabilir.
- Genel Cooked Score yaklaşan ve puanı hesaplanabilen sınavların maksimum riskidir; not tahmini değildir. Geri sayım en yakın sınava aittir. Sınav yoksa skor üretilmez.
- Sınav detayında kapsam, ilerleme, ortak planın ilgili görevleri ve risk analizi bulunur.
- Recovery Plan, mevcut dinlenme günlerini ve süre sınırlarını koruyarak en küçük günlük not kapasitesi artışını arar. Öneri diğer sınavların kalan iş miktarını artırmamalıdır. Bu basit yöntem çözüm bulamazsa What If? manuel seçenekleri kullanılabilir. Öneri önizlenir, gerçek plan yalnızca mevcut imzalı onay akışıyla değiştirilir; kapasite değişiklikleri 14 günle sınırlıdır.
- İlerlemem sayfasında yedi günlük planlanan/gerçekleşen çalışma grafiği ve rozet bağlantısı; başlangıçta kontrol panelinde kurulum rehberi.
- Türkçe metinler ve iki tema için CSS güncellenmiştir.

## Bu ortamda doğrulananlar
- 16 bağımsız algoritma testi geçti.
- Python derleme ve JavaScript sözdizimi kontrolleri geçti.
- Türkçe MO kataloğu açıldı ve örnek çeviriler doğrulandı.
- Chromium'da örnek HTML üzerinde gerçek CSS/JS ile 1440, 390 ve 320 pikselde menü, kapanma, filtre ve yatay taşma kontrolleri geçti. Tema geçişi ve saklama mantığı taklit localStorage ile geçti. Bu, Django tarafından oluşturulan sayfaların uçtan uca testi değildir.
- Django bu ortamda kurulu değildir; paket kurulumu başarısız olmuştur. 74 Django testinin sonucu henüz doğrulanmamıştır. Neon ve Render canlı yayın da henüz yapılmamıştır.

## Yerel kabul adımları
1. V4 klasörünü yedekle; V5 dosyalarını mevcut proje üzerine kopyala. .git, .venv, .env ve db.sqlite3 korunmalı.
2. python manage.py check
3. python manage.py makemigrations --check --dry-run
4. python manage.py test (74 beklenir)
5. python manage.py collectstatic --noinput
6. python manage.py runserver
7. Tüm sayfalarda açık/koyu tema ve mobil menüyü kontrol et. Sınavsız plan, sınavlı ortak plan ve filtreler, öncelik, görev tamamlama, farklı riskli iki sınav, kurtarma önerisi ve What If önizleme/onayı, çalışma geçmişi, rozetler, iki dil, kullanıcı izolasyonu ve eski veriler kontrol edilmeli.
8. Yalnızca kabul testlerinden sonra GitHub push, Neon/Render ve nihai rapor ekran görüntüleri.
