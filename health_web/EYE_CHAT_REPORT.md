# Göz sohbeti regresyon düzeltmesi

Kontrol: 18 Ekim 2026.

## Neden ve düzeltme

- Günlük “gözüm/gözlerim kızarıyor” ve “gözüm/gözlerim sulanıyor” çekimleri eksikti. Açık eşleştirmeler ve bunların olumsuz biçimleri eklendi. Belirsiz anatomik yerlerden göz belirtisi üretilmedi.
- “Evet, gözlerim sulanıyor” cümlesindeki “Evet”, bekleyen farklı bir soruyu da olumlu yanıtlıyordu. Açıkça başka bir belirti bildirildiğinde böyle bir bağlama yapılmıyor. “Hayır, iki gözümde de aynı anda başladı” gibi açıklamalı kısa yanıtlar bekleyen soruya bağlanıyor. “Bilmiyorum, ayrıca öksürüyorum” davranışı korunuyor.
- Hastalık açıklaması yanıt metnine yalnız sıralama değiştiğinde ekleniyordu. Açıklama artık her gösterilen adayla birlikte metinde bulunuyor; mevcut NHS ve yeni katalog kaynak önceliği korunuyor.
- Kaynak bağlantılarının bulunduğu alana özel, dikey ve aralıklı yerleşim eklendi. Uzun başlıklar satıra bölünebiliyor. Sayfanın diğer tasarım kuralları korunuyor.

## Üç turlu konuşmanın sonucu

1. “Gözlerim kızarıyor ve kaşınıyor.” → kızarıklık ve kaşıntı ayrı olumlu gözlemler.
2. “Evet, gözlerim sulanıyor.” → sulanma ekleniyor; önceki gözlemler korunuyor. Bir gözden diğerine geçiş, bu cümleden uydurulmuyor.
3. “Hayır, iki gözümde de aynı anda başladı.” → bekleyen bir gözden diğerine geçiş sorusu olumsuz kaydediliyor. Kızarıklık, kaşıntı ve sulanma olumlu kalıyor; tekrar sorulmuyor.

Kaynaklı açıklamalar üç turda ve sıralamayı değiştirmeyen “Başka ne olabilir?” turunda yanıt metninde doğrulandı. Kaynaklı soru seçimi nedeniyle ilk sorunun sırası eski hatalı konuşmadan farklı olabilir; test sırf örneğe benzesin diye soru sırasını zorlamaz.

## Testler

- `test_eye_conversation.py`: dört yeni test; günlük tekil/çoğul ve olumsuz çekimler, kısa yanıt bağlamı, üç turlu göz sohbeti ve değişmeyen sıralamada açıklama, olumlu/olumsuz gözlemleri yeniden sormama.
- Tam otomatik koşu: **385 test geçti; başarısızlık ve hata yok**. [Koşu özeti](migration_reports/expansion_102/eye_regression_fixed.json), [tam test günlüğü](migration_reports/expansion_102/eye_regression_fixed_tests.txt).
- `validate_migration_102.py`: 385 test; gerçek yerel HTTP üzerinden 6 senaryo / 21 tur.
- `smoke_chat.py`: gerçek yerel HTTP üzerinden 6 sohbet / 21 tur geçti.
- `check_expansion_conversations.py`: 11 grup / 33 tur geçti.
- `node --check health_web/static/app.js`: sözdizimi kontrolü geçti. Tarayıcıda görsel ekran karşılaştırması yapılmadı.

## Koruma ve değişen dosyalar

102 hastalık bilgi tabanı, eğitilmiş model, veri setleri, ilaç içerikleri, NHS içerikleri ve eski arşivlere değişiklik yapılmadı. Mevcut güvenlik testleri tam koşuya dahil.

İşlevsel değişiklikler: `turkish_nlp.py`, `conversation.py`, `static/app.js`, `static/style.css`. Yeni regresyon: `test_eye_conversation.py`.

Kaynak bağlantılarının görünümü için istenen iki statik dosya değişikliği, [önce/sonra SHA-256 kaydında](migration_reports/eye_ui_changes.json) açıkça tutuluyor. Özgün koruma manifestleri değiştirilmedi. `test_medicines.py` ve `validate_migration_102.py`, yalnız bu iki dosyanın özgün özetine bağlı yeni özetleri kabul ediyor; diğer korunan dosyalarda eski karşılaştırma sürüyor. Bütünlük denetimi toplam 79 dosyayı doğruladı: 77 dosya özgün haliyle aynı, iki statik dosya kayıtlı görünüm düzeltmesine uygun. [Son doğrulama](migration_reports/validation_102.json).

Yeni kod ve stilin yüklenmesi için Flask sürecini yeniden başlatıp tarayıcıda Ctrl+F5 kullanın.
