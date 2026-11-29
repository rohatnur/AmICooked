# V12 — sınav tarihine duyarlı risk
Planlama motorunun 1.5 sürümü ve kesin günlük lecture sınırı değişmedi.
Risk 2.0: P=tamamlanmamış kapsam yüzdesi; T=sınav tek başına planlansa bile yetişmeyen kalan iş yüzdesi; C=ortak planın ek açığı (kalan iş yüzdesi). Temel puan round(0.50P+0.35T+0.15C). Açık varsa alt sınır min(100,50+ceil(açık birimleri/not sayısı)); yoksa 0. Nihai puan temel puan ile alt sınırın en büyüğü. Bu bir sezgisel hazırlık riskidir. Eski analiz kayıtları korunur; yeni kayıtlar 2.0 olarak etiketlenir, rozet hesabı farklı sürümleri karşılaştırmaz.
Örnek: 5 not, 336 birim kalan, 236 birim sınavdan önce planlanmış: 70; açık kapanınca 34. Takvimde sınav tarihinden sonraya kalan konular için ayrı uyarı vardır. V11 None hedef mizah düzeltmesi dahil.
62 bağımsız test çalıştırıldı. Django kurulu olmadığı için tam Django testleri çalıştırılmadı. 141 toplam test beklenir. Migration yok.
