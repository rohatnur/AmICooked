# AmICooked savunma provası

Yalnızca örnek hesap kullan. Bağlantı dizelerini, gerçek e-postaları, doğrulama linklerini ve anahtarları ekrana getirme. Kayda başlamadan siteyi aç ve terminali hazırla.

## 0–10 dakika · Mimari, kod ve katkı

- 0–2 dk. Bir öğrencinin beş sınava sınırlı zamanda hazırlanma sorununu anlat. Bir notun 1, yarısının 0,5 birim olduğunu göster.
- 2–6 dk. docs/ARCHITECTURE.md diyagramını aç. Bir ders ekleme işlemini courses/forms.py, courses/views.py, courses/models.py ve templates/courses/course_list.html üzerinden izle.
- 6–8 dk. planner/engine.py ile planner/services.py görevlerini açıkla. Son tarihi yakın sınavın neden öncelikli dersin önüne geçtiğini örnekle.
- 8–10 dk. Gerçek Git geçmişini ve iki değişikliği göster. Kendi katkını ve kullandığın yardımı doğru anlat.

```powershell
git --no-pager log --reverse --format="%h %ad %an %s" --date=short
git --no-pager show --stat 57798bf
git --no-pager show --stat a5abf6f
```

**Why separate the planner from the view?** The view handles the request. The planner calculates the schedule. I can test the calculation separately.

**How did you measure performance?** I compared query counts on the same test data. Local timings vary. See docs/PERFORMANCE_VERIFICATION.md and tests/test_query_efficiency.py.

## 10–16 dakika · Çalışan uygulama

- 10–12 dk. Hazır örnek derslere bir ders ve sınav ekle. Kapsam ve tarih seçimini açıkla.
- 12–14 dk. Bir görevde kısmi ilerleme kaydet. Sayfayı yenile. %20 tamamlandıysa kalan %80'i göster. İki satır aynı notun farklı bölümleri olabilir.
- 14–16 dk. What If ile günlük kapasiteyi değiştir. Önizleme ve iptali göster. Ana plandaki değerin korunduğunu göster. Süre kalırsa ayrı örnek hesapta uygulamayı da göster.

**Why is my priority course missing?** The planner can move an earlier exam ahead when the deadline is at risk. Priority is a preference.

**Why can the two tables differ?** One table covers the next 14 days. The other estimates work until each exam. For example, a January 14 exam falls after a December 27 to January 9 preview. Check the remaining days before claiming all work fits.

**How do you show persistence?** I save progress and reload the page. The view reads the saved state. Model constraints also check the allowed range.

**Does the risk score predict my grade?** No. It estimates planning risk from workload and available time. Incorrect estimates can change the result.

## 16–19.40 dakika · Güvenlik, güvenilirlik ve etik

**16–17 dk.** Ders adı olarak `<b>Demo</b>` gir. Formun reddettiğini göster. Ardından normal bir ad gir. config/validation.py, courses/forms.py ve config/settings.py dosyalarında yalnızca ilgili kodu göster.

**How do you handle input?** The form checks the name. The ORM passes values as parameters. Django templates escape normal text output. These controls have different jobs.

**Where are secrets stored?** The application reads environment variables. The example file shows configuration names. I keep real credentials out of the submission.

**17–18.40 dk.** Aşağıdaki test geçici bellekte çalışır. Videoda yedi değişikliğin geri alındığını, ERROR kaydını, OK sonucunu ve kaydedilmiş HTML yanıtını göster. Canlı servisi durdurma.

```powershell
$env:AMICOOKED_SAVE_DEMO = "1"
python manage.py test tests.test_trustworthy_engineering.TrustworthyEngineeringTests.test_weekly_capacity_rolls_back_after_failure --settings=config.settings_test -v 1
Remove-Item Env:AMICOOKED_SAVE_DEMO
if ($LASTEXITCODE -eq 0) { Invoke-Item .\demo-output\safety-failure.html }
```

**Why does a 503 pass the test?** We trigger a controlled database error after seven updates. The transaction rolls back. The test checks the original values, the safe log and the error page.

**What does the test leave unverified?** It uses SQLite. PostgreSQL locking and real email delivery need separate checks.

**18.40–19.40 dk.** Örnek hesabın maskelenmiş e-postasını ve gizlilik sayfasını aç. accounts/templatetags/privacy.py ile kullanıcıya göre filtrelenen sorguyu göster.

**Is the email encrypted?** The interface masks the email. The application still needs the address for delivery. Django hashes passwords.

**What if a student has less free time?** The estimate depends on available time. It can overstate risk if the input is incomplete. Students can change capacity and preview alternatives before applying them.

Son 20 saniyeyi kapanışa bırak. 20 dakikayı aşma.
