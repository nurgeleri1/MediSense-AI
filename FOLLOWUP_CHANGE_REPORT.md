# MediSense takip sorusu düzeltmesi

## Dosyalar

- `health_web/conversation.py`: İki sorudan sonra yalnız liderin zorunlu eksiklerine bakarak bitiren koşul kaldırıldı. Kaynak temelli lider varsa veya yararlı soru kalmamışsa erken tamamlanabilir; mevcut beş soru sınırı korunur.
- `health_web/response_presentation.py`: Daha düşük model sırasındaki kapsam dışı kayıtlar artık belgelenmiş lideri otomatik engellemiyor. Daha üst sıradaki kapsam dışı kayıtlar, eşit veya farklı kanıt taşıyan rakipler ve liderin eksik/çelişkili kanıtları engel olmaya devam ediyor. Model puanları ve sıralaması değiştirilmedi. Bakım maddeleri dört satıra gruplanırken artık fazladan maddeler atılmıyor. Tam aynı cümleler bölümler arasında tekilleştiriliyor; farklı süre eşikleri birleştirilmiyor.
- `health_web/final_assessment.py`: Belirsizlik metni kısaltıldı, tamamlanma ifadesi görünür yapıldı. Var/Yok/Bilmiyorum kayıtları korundu. Önceki yanıtın ve ham sonucun kaynakları finalde korunuyor.
- `health_web/test_followup_completion.py`: Altı yeni regresyon testi.
- `compare_regressions.py`: Yedek Python kaynaklarını belleğe yükleyerek aynı değişmemiş testlerle karşılaştırma yapan yardımcı komut dosyası. Proje kaynaklarını diskte geri almaz.

Yedek: `backups/followup_20261031_004640/`. Frontend, CSS, JavaScript, model ve ilaç modülü değiştirilmedi.

## İstenen senaryo ve candidate_audit

Başlangıç: boğaz ağrısı + bulantı. Öksürüğe Var, burun tıkanıklığına Var.

Bu dört belirtide audit başında soğuk algınlığı yer alıyor: `blocked_nose`, `cough`, `sore_throat` eşleşiyor; kaynak desteği var, zorunlu eksik ve açık çelişki yok. Ham model sırası 14. Grip ham sırası 3 ve `cough`, `sore_throat` eşleşiyor. Mevsimsel alerji `blocked_nose`, `cough` ile destekleniyor. Audit, modelin sayısal sıralamasıyla aynı şey değildir.

Tek lider seçimini asıl engelleyen örnek: reflü `cough`, `nausea` eşleşmeleriyle `needs_clarification`; `heartburn` ve `regurgitation` eksik. Reflünün eşleşmeleri soğuk algınlığının eşleşmelerinin alt kümesi değil. Bütün rakipleri yalnız eşleşme sayısıyla elemek bulantıyı göz ardı eder. Bu senaryoda `not_covered` kayıt sayısı sıfır; kapsam kontrolü burada asıl neden değil.

Eski akış iki yanıtta `sufficient_information` ile bitiyordu; oysa yararlı sorular listesinde hapşırma, ses kısıklığı ve kas ağrısı vardı. Yeni akış hapşırmayı ve ses kısıklığını soruyor. Bunlara da Var yanıtı verilince dört soruda yararlı soru kalmadığı için tamamlanıyor ve belirsizliği koruyor. Beşe ulaşmak için dolgu sorusu sorulmuyor. Akış, son audit ve metin: `scenario_audit.json`.

## Doğrulama

`python -B -m unittest health_web.test_followup_completion health_web.test_stable_regressions health_web.test_response_compaction -v`

26 test geçti. Gerçek modelde istenen akış, belirsiz yanıtın korunması, tekrarların engellenmesi, Var/Yok ayrımı, düzeltmeler, acil durumların modelden önce ele alınması, değerlendirme sonrası acil durum, kaynaklı öneriler ve farklı süre eşiklerinin korunması kontrol edildi. Altı kullanılabilir soruluk kontrollü testte beş soru soruldu, beş yanıt kaydedildi, altıncı soru sorulmadı. Bu bir klinik doğrulama değildir.

`python -B compare_regressions.py`

Karşılaştırma sırasında 477 test çalıştı (472 mevcut + o sırada eklenmiş beş test). Yedek sürüm: 46 başarısızlık, 3 hata. Düzeltilmiş sürüm: 44 başarısızlık, 3 hata. Yeni başarısız test kimliği yok. Yeni testlerden iki soruda bitirmeme ve alt sıradaki kapsam dışı kaydın lideri engellememesi eski sürümde başarısız, yeni sürümde başarılı. Sonradan eklenen altıncı test yukarıdaki 26 testlik komutla ayrıca geçti.

Mevcut testler değiştirilmedi veya kaldırılmadı. Geniş kümenin tamamı başarılı değildir. Bazı eski sunum testleri `Olası Hastalıklar` başlığını ve aday açıklamalarını bekliyor; yedek sürümün mevcut sunumu da bunları göstermediğinden başarısızlar. Bazı eski akış testleri tam beş soru veya beş kısa yanıttan sonra final bekliyor; yararlı soru kalmadığında daha erken tamamlanabilen mevcut akışla bu beklenti uyuşmuyor. `assessment_complete` anahtarı bekleyen test bu nedenle ara yanıtta KeyError alıyor. Diğer mevcut başarısızlıklar ilaç/ürün çözümleme, sağlık kapsamı, veri bütünlüğü beklentileri ve tarayıcı/HTTP akışıyla ilgili; bunların tümünün bireysel izleri karşılaştırma dosyasında bulunuyor. Bu çalışma kapsamında bu ayrı sorunlar düzeltilmedi.

Tam test kimlikleri ve hata gerekçeleri: `regression_comparison.json`. Ayrıntılı test günlükleri: `before_regressions.txt`, `after_regressions.txt`, `verified_tests.txt`. İlk `baseline_tests.txt` denemesi güvenilir karşılaştırma için kullanılmadı; yedek kaynaklarla yapılan karşılaştırma esas alındı.
