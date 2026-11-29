"""Original, independent Turkish and English message banks; no API required."""

def bank(tr, en):
    return {'tr': tuple(tr.strip().splitlines()), 'en': tuple(en.strip().splitlines())}

LOW = bank('''
Hoca ters köşe yapmazsa bu iş tamam.
Sınıf grubunda özet isteyen değil, özet atan taraftasın.
Final haftasında insan gibi uyuma ihtimalin var.
Büt grubuna katılma isteğini şimdilik geri çek.
Notları sınav gecesinden önce açmak mı? Vay be.
Bu dönem başrol sensin galiba.
Kütüphaneye sadece priz için gitmediğin belli.
Sınav gecesi PDF şifresi arayanlardan olmayacağız gibi.
Comeback falan değil, bildiğin düzenli çalışıyorsun.
Son gece bütün dönemi öğrenme geleneğini bozuyoruz.
Hoca ters köşe yapmazsa kahveyi keyiften içeceğiz.
Bu kadar hazırlık sınıf grubunda şüphe uyandırır.
Gece üçte kahveyle hayatta kalma ihtimalin azaldı.
Şimdilik büt takvimiyle göz göze gelmiyoruz.
PDF'yi indirip gerçekten okumak. Nadir bir yetenek.
Bu gidişle ders videosunu 2x izlemek zorunda kalmayacaksın.
Akademik kariyerin bugün 1080p.
Gelecekteki sen şu an sana dua ediyor.
''','''
Your finals week might actually include sleep.
You're the person the group chat asks for notes.
Look at you opening PDFs before the emergency.
The academic comeback has a functioning budget.
Office hours are optional panic, not mandatory panic.
Your study plan has more evidence than vibes.
The final boss is looking surprisingly manageable.
You're beating the syllabus at its own game.
No overnight lecture speedrun required just yet.
You might get to watch a movie without guilt.
This is suspiciously responsible student behavior.
Your caffeine budget may survive finals.
The group chat is typing. You're already revising.
A rare sight: preparation before the crisis.
The deadline isn't living rent-free in your head yet.
Your GPA fan club is cautiously optimistic.
Study arc looking less like a disaster documentary.
A small W for future you.
''')
MID = bank('''
Arkadaşlar, durumumuz yaş mı? Henüz o kadar değil.
Büt ihtimali kadroya yedekten girdi.
Akademik geleceğin biraz yükleniyor ekranında kaldı.
Geçeriz de son geceye bırakmasak iyi olur.
Sınıf grubuna özet var mı yazmaya yakınız.
Hocanın buradan sormam demesine güvenme planı iptal.
PDF'yi indirmekle bilgi beyne inmiyor maalesef.
Final haftasının fragmanı biraz gerilimli.
Şimdilik akademik kariyer orta ayarlarda çalışıyor.
Kahve siparişinden önce bir lecture bitirelim.
Biraz daha çalışırsan son gece 2x video maratonu yapmazsın.
Henüz geçmiş olsun demiyoruz.
Bu gidişle sınavdan çıkınca soruları tartışmayıp kaçabiliriz.
Sınavda arkadaşının yüz ifadesinden cevap çıkarmaya çalışma.
Notlarla aranızdaki ilişkiyi ciddiye alma vakti.
Telefonu bırakınca akademik hayat şaşırtıcı biçimde kolaylaşıyor.
Comeback duyuruldu, icraat bekleniyor.
Durum ne felaket ne de aile grubuna atmalık.
''','''
Chat, are we cooked? The jury is still out.
The comeback trailer is ready. Where is the movie?
Downloading the slides is not a study technique.
Your semester is buffering at a crucial scene.
The group chat cannot carry this entire degree.
A little revision now beats a midnight speedrun later.
You're one distraction away from a plot twist.
The deadline has stopped being a fun fact.
Your confidence needs a few more citations.
The study playlist is not the assignment.
This is the part where the protagonist starts training.
A passable plan needs fewer side quests.
Your brain has requested fewer open tabs.
The final boss music is getting louder.
The professor's hints are not a rescue helicopter.
The syllabus is longer than your attention span today.
You're not doomed, but the vibes need backup.
Time to turn the academic lore into actual notes.
''')
HIGH = bank('''
Akademik kariyerin şu an 144p.
Mezuniyet bir sonraki sezona kalmasın.
Bütün dönemi tek gecede speedrun yapma planı mı?
Hoca çan yaparsa çiçek gönderiyoruz.
Büt takvimiyle aranızda ciddi bir şeyler var galiba.
Final haftası korku oyununa döndü.
Geçmek için artık senaryo değil, icraat lazım.
Kahveye öğrenci numarası versek belki o da sınava girer.
PDF sayısı ile kalan günler birbirine küsmüş.
Akademik comeback için senarist değil, çalışma saati lazım.
Son gece bütün konuları öğrenme hayalini rafa kaldıralım.
Hocanın merhameti çalışma kapasitesi olarak girilemiyor.
Bu kadar açık sekmeyle bilgisayar bile büt istiyor.
Motivasyon videosu izleyerek motive olma dönemi kapandı.
Notları görünce içimizden Windows hata sesi geldi.
Sınav haftasının zorluk ayarı yanlışlıkla en sona çekilmiş.
Konu listesini görünce insan bölüm değiştirmeyi düşünüyor.
İşleri toparlıyorum sanıyorsun ama işler seni bitiriyor.
Bu gidişle sınavda bildiğin tek şey öğrenci numaran olabilir.
Çan eğrisine bel bağlamadan önce bir lecture açalım.
''','''
You're not cooking. You're being cooked.
Your finals week has unlocked survival horror mode.
The academic comeback needs more than a trailer.
A semester speedrun is not an accredited strategy.
The syllabus has more episodes than your free evenings.
The professor's mercy is not a unit of capacity.
Your study plan is running on airplane Wi-Fi.
Caffeine cannot carry that many credit hours alone.
The resit schedule is looking a little too relevant.
Your deadline just entered the boss arena.
Your academic career is streaming in 144p.
The notes have become a group project without you.
The lecture backlog is approaching cinematic universe size.
Your revision arc needs a budget increase, not another trailer.
This is not the time for optional side quests.
The final boss has skipped the tutorial.
Your calendar and syllabus need couples counseling.
A motivational reel cannot clear a backlog.
Your free time just received a very long invoice.
The panic button is not a study method.
''')
DONE = bank('''
Şaka maka bugün gerçekten çalıştın.
Son dakika: Yapılan plan gerçekten uygulandı.
Bugün vicdan azabı çekmeden dizi izleyebilirsin.
Akademik comeback resmen başladı.
Bugün bahane değil, lecture bitirdin.
Plan yapıp uygulayan öğrenci. Nesli tükenmekte.
Bugün sınıf grubunda özet isteyen değil, özet atan tarafız.
Telefon bugün seni yenemedi.
Çalışma planı bu sefer masaüstü süsü olarak kalmadı.
Gelecekteki sen sana bir kahve ısmarlamak zorunda.
Bugün akademik olarak yüzümüz güldü.
Hedef tamam, artık mola gerçekten mola.
Ekran süresi raporuna rağmen başardık.
Ders çalışmışsın, üstelik PDF'yi sadece açıp kapatmamışsın.
Bugün indirilen dosyalar gerçekten okundu.
Tarihe not düşelim: Bugün verilen söz tutuldu.
Final haftasındaki sen bugünkü seni alkışlıyor.
Bugünün boss fight'ını kazandın.
''','''
Bro actually studied.
Breaking news: the plan was not decorative.
You have earned guilt-free scrolling.
Academic comeback footage acquired.
The notes were opened AND read. Incredible.
Future you owes you a coffee.
Today's boss fight is done.
The group chat has a new source of notes.
Your to-do list did not survive the encounter.
You beat the algorithm and the distractions.
A real study session, not just a study playlist.
Productivity without the three-hour setup ritual.
The plan has successfully left the spreadsheet.
A rare screenshot-worthy academic W.
Your break is now legally a break.
Actual work happened. The witnesses are impressed.
You have unlocked peaceful evening mode.
The final boss lost a little HP today.
''')
PART = bank('''
Yarı yolda bırakmak yok, şef.
Comeback'in ilk bölümü yayınlandı.
Biraz çalıştık, şimdi devamı gelsin.
Bugünkü planın en azından fragmanı gerçek.
İlerleme çubuğu hareket etti, kanıtımız var.
Sıradaki lecture hâlâ orada, kaçmadı.
Telefon bir yarım saat daha bekleyebilir.
Bugün boş geçmedi, şimdi ikinci yarıya çıkıyoruz.
Az kaldı demeden kalan hedefe bir bak.
Ders çalışma kası ısındı, hemen soğutmayalım.
İlk bölüm tamam, sezon finali henüz değil.
Bir tik daha atınca yüzümüz gülecek.
Bir tur daha, sonra rahatça mola.
Başladık diye kapanış jeneriğini açmayalım.
Çalışma playlist'i sonunda işe yaradı galiba.
Bir kahve molası, sonra kaldığımız yerden.
Bugün teori pratiğe dönüştü, şaşırtıcı.
Az biraz daha çalışırsak planla aramız düzelecek.
''','''
The comeback has footage now. Keep filming.
Halfway is not the credits scene.
Your progress bar has entered the chat.
One more small round before the victory screen.
Actual studying has occurred. More of that, please.
The first checkpoint is saved.
The plan is no longer purely theoretical.
A little momentum beats another perfect schedule.
The study playlist finally has a purpose.
A decent opening act. Keep going.
Your phone can wait through another task.
The next checkbox is looking nervous.
Progress is progress, even without a dramatic montage.
The final boss has taken some damage.
A small break, then back to the quest.
You've started the engine. No need to park yet.
Not done, but definitely not zero.
Your future self appreciates this episode.
''')
ZERO = bank('''
Bugünkü akademik katkın şimdilik siteyi açmak.
Çalışma planına bakmak çalışmak sayılmıyor maalesef.
Plan hazır, öğrenci ortalarda yok.
Bugün teorik olarak çok çalıştık.
PDF açıldıysa sırada okumak var. Büyük sürpriz.
Ders notlarının WhatsApp'ı olsa sana nerdesin yazardı.
Bir lecture ile başlayalım, bütün dönemle değil.
Motivasyon videosunu kapatıp gerçek derse geçelim.
Plan yapmakla çalışmak arasındaki farkı bugün keşfedelim.
İlk görevin tamamlanmayı bekliyor, sabrı da bir yere kadar.
Comeback ilan edildi ama henüz sahaya çıkmadık.
Masa hazır, kahve hazır, öğrenci nerede?
Telefonun ekran süresiyle yarışmıyoruz, değil mi?
PDF'nin ilk sayfası ısırmıyor, dene istersen.
Bugün daha bitmedi, bir görevle başlayabilirsin.
Bir görev bitirmek, on plan yapmaktan iyi.
Sıradaki notu açmak şu an en iyi hamle.
Daha günü kurtarabiliriz, panik yok.
''','''
Opening the planner is not quite a study session.
The cast is ready. The main character is missing.
The study montage has not started filming.
PDF downloaded. Reading DLC pending.
Your first checkbox is still accepting applications.
The perfect playlist is ready for its first task.
One lecture, not the entire semester, is the next move.
The plan is currently a very organized wish.
There is still time for a small W today.
Your notes are not going to read themselves.
The tutorial objective is literally just start.
Time to replace the motivational reel with a real task.
The desk setup deserves a study session.
Your first page is the easiest plot twist.
The productivity app cannot do the studying part.
No progress logged yet. One small step changes that.
The comeback is waiting for its opening scene.
Today's score is still on the loading screen.
''')
OFF = bank('''
Bugün beynin bakımda.
Dinlenme günü, akademik suçluluk yasak.
Bugün PDF açmamak da plana uymak sayılıyor.
Beyin güncellemesi yükleniyor, kapatmayın.
Bugün mola, yarın yine mücadele.
Kahveyi bu sefer hayatta kalmak için değil, keyiften iç.
Bugünün görevi: öğrenci dışında bir insan olmak.
Ders notlarına bugün izin verdik.
Dinlenmek de planın parçası, kaytarmak değil.
Bugün akademik ekran süresi sıfır olabilir.
Bir bölüm dizi, bir bölüm ders değil.
Bugün alarmı erteleyince vicdan azabı yok.
Mola günü için Excel tablosu hazırlamaya gerek yok.
Beynin de hafta sonu hak ediyor.
Bugün takvimle ateşkes var.
Şarj olmadan final boss'a girilmez.
Bugünlük sınıf grubunu sessize alabilirsin.
Bugün dinlen, yarın PDF'lerle hesaplaşırız.
''','''
Brain maintenance day.
Rest is on the syllabus today.
Your coffee can be recreational for once.
No target, no guilt.
The brain is installing updates.
Today's assignment: be a human.
The notes have been granted a day off.
Recovery is part of the training arc.
The calendar has declared a ceasefire.
A break is not a failed study session.
Your charger needs a charger too.
No study montage required today.
Sleep DLC is available without extra credits.
Take the side quest called having a life.
Even final bosses have cooldown periods.
The academic notifications can take a nap.
A quiet day is allowed in the plot.
Recharge mode enabled.
''')
EXTRA = bank('''
Bugün plan bile sana yetişemedi.
Akademik fazla mesai, üstelik kendi isteğinle.
Hedefi geçtin, şimdi mola da hak edildi.
Ekstra görevler bitti ama uyku iptal değil.
Çalışma planı seni hafife almış.
Beklenenden fazla çalışmak? Bu bölümde ne oldu?
Planı solladın, şimdi kendini yorma.
Bugün akademik olarak çifte galibiyet.
Final haftasındaki sen bugün sana teşekkür ediyor.
Ders notları bugün teslim bayrağını çekti.
Günlük görevler yetmedi, bir de bonus yaptın.
İstatistikler bile bu kadarını beklemiyordu.
Hedefin üstüne çıktın, molanı da unutma.
Bugün kendini bile şaşırttın.
Bahaneler bugün ilk turda elendi.
Sıradaki görev: hak edilmiş bir mola.
Comeback diye başladık, olay başka yere gitti.
Bu kadar çalışmayı plan bile öngöremedi.
''','''
The plan couldn't keep up with you today.
Bonus quest completed. Sleep is still mandatory.
You have earned the extended victory screen.
Future you is sending a thank-you note.
The daily goal has been left in the rearview mirror.
A W with a side of extra W.
The study arc just got a bonus episode.
You exceeded the quest requirements.
The progress bar needs an extension pack.
The notes have surrendered for today.
Unexpected productivity event detected.
Your plan was apparently a minimum estimate.
Extra credit in the game of personal organization.
Even the calendar looks impressed.
You can stop now without losing the streak of effort.
The boss fight had an optional phase. You did it.
The to-do list is asking for a rematch tomorrow.
Bonus work done. Take the victory lap offline.
''')
BETTER = bank('''
Alternatif evrende mezun oluyoruz.
Matematik onayladı, şimdi sıra sende.
Büt evreninden çıkış yolu belirdi.
Bu senaryoda aileye daha rahat hesap veririz.
Comeback için sonunda gerçekçi bir plan bulundu.
Yeni planla son gece panik ihtimali azaldı.
Kahveye değil kapasiteye yatırım işe yaradı.
Bu sefer hesap kitap birbirini tutuyor.
Risk düştü, sonunda iyi bir sürpriz.
Alternatif evrende işler daha yolunda.
Final haftası biraz daha insancıl görünüyor.
Bu planı gerçekten uygularsan güzel şeyler olabilir.
Biraz daha az panik, biraz daha çok hazırlık.
Matematik bu sefer yüzümüze güldü.
Bu versiyonda sınıf grubuna daha az iş düşüyor.
Akademik hasar kontrolü işe yaradı.
Bittik demek için biraz daha erken artık.
Plan iyi, icraat kısmını da unutmayalım.
''','''
A less cooked timeline has been discovered.
The math approves. Now comes the studying.
The comeback has a more believable script.
This alternate universe has fewer academic fires.
A rare simulation W.
The risk meter is moving in the right direction.
The new plan has better odds, not magic powers.
Damage control is doing its job.
The final boss looks a little less intimidating.
A better route through the semester maze.
This timeline has a more realistic training arc.
Your plan just received a useful patch.
More preparation, less emergency soundtrack.
The alternate schedule is making a good case.
This plot twist actually helps.
The calculator is cautiously cheering.
One step closer to not being cooked.
Nice scenario. The execution DLC is yours.
''')
WORSE = bank('''
Bu alternatif evrende işimiz daha yaş.
Plan değişti, risk de fırsatı kaçırmadı.
Bu senaryo büt takvimine fazla yakın duruyor.
Akademik kariyerin geri al tuşunu arıyor.
Final haftasını zorlaştırmayı başardık, tebrikler.
Bu planı kaydetmeden önce bir daha düşünelim.
Sürpriz var ama güzel olanından değil.
Risk barı yukarı çıktı, biz öyle istememiştik.
Bu senaryonun fragmanı gerilim filmi gibi.
Matematik bu değişikliğe pek ikna olmadı.
Bir sınavı kurtarırken diğerini batırmayalım.
Bu yeni planla eski planı özleyebiliriz.
Alternatif rota biraz fazla engebeli.
Çalışılacak konu aynı, işler daha karışık.
Bu senaryoya akademik geri alma tuşu lazım.
Panik moduna geçmeden başka seçenek deneyelim.
Bir yerde işler daha da zorlaştı.
Neyse ki bu evrende yaşamak zorunda değiliz.
''','''
This alternate timeline has some extra boss fights.
The risk meter did not enjoy that patch.
The new plan deserves another look before saving.
A plot twist, but not the helpful kind.
At least one part of the plan got tougher.
The calculator is politely raising an objection.
This scenario is flirting with a harder finals week.
The alternative route has more potholes.
Let's not rescue one exam by roasting another.
The new schedule has entered hard mode.
This patch may need a rollback.
The comeback script just gained a complication.
The math is asking for a revised proposal.
A different scenario might have fewer trade-offs.
This timeline is not mandatory. Try another.
The new plan is a little more spicy than intended.
Risk went up somewhere. Worth a second look.
The undo button is still your friend.
''')
SAME = bank('''
Plan değişti, sonuç aynı kaldı. Büyük olay.
Alternatif evrende de aynı sınavlarla uğraşıyoruz.
Matematik bu sefer omuz silkti.
Aynı sıkıntı, farklı takvim.
Bu güncelleme FPS artırmadı.
Takvim değişti ama risk barı yerinden kalkmadı.
Beraberlik, rövanşta başka bir senaryo deneyelim.
Sürpriz bekliyorduk, tekrar bölümü geldi.
Akademik durum aynı, sadece sunum farklı.
Yeni planın eskisine karşı bir üstünlüğü yok gibi.
Bu değişiklik skora dokunmadı.
İki yol da aynı sınav kapısına çıkıyor.
Risk barı bugün sabit fikirli.
Alternatif evrende de manzara aynı.
Bu sefer matematik taraf tutmadı.
Plan fikrini değiştirdi, risk değiştirmedi.
Yeni senaryoda da aynı sonuçla karşılaştık.
Beraberliği bozan başka bir seçenek deneyelim.
''','''
Different timeline, same boss fight.
The calculator has declared a draw.
New recipe, same academic temperature.
The risk meter is staying put.
A plot twist with no score change.
Different route, familiar destination.
This patch has no visible score difference.
The math has no favorite here.
A tie in the academic multiverse.
The schedule changed costumes, not its score.
The alternate timeline looks familiar.
No victory lap or panic button needed yet.
The risk bar is practicing stillness.
Same result, new packaging.
The scoreboard remains unimpressed.
No measurable risk shift in this scenario.
A different experiment might break the tie.
The final boss has the same health bar.
''')
