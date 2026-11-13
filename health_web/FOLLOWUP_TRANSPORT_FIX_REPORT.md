# Takip yanıtı, gerçek HTTP ve tarayıcı oturumu doğrulaması

Tarih: 19 Ekim 2026.

## Yeniden üretim ve gerçek neden

Özgün iki turlu konuşma değişiklik öncesinde Flask API üzerinde tekrarlandı:

1. “Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.” → üç olumlu gözlem, `active_question=muscle_pain`.
2. “evet kaslarımda ağrı var” → `health_information`; kas ağrısı eklenmiyor, `active_question` yine `muscle_pain`.

Algılayıcı ikinci mesaj için boş `facts` üretiyordu. Önceki düzeltme “kaslarım (da) ağrıyor” çekimini kapsıyordu; “kaslarımda ağrı var” yer bildiren isimli biçimi kapsamıyordu. Genişletilmiş kısa yanıt eşleştirmesi ise “evet” sonrasında virgül bekliyordu. Bu yüzden mesaja ne açık belirti ne kısa yanıt olarak anlam verilebiliyordu.

`health_scope.route()` boş algılama sonucuyla genel sağlık sözcüklerini buluyor ve `health_information` dalına gidiyordu. `conversation.py` bu daldan erken döndüğünden gözlem birleştirme, model değerlendirmesi ve tavsiye güncellemesi çalışmıyordu. Bekleyen soru ve önceki belirtiler kaybolmamıştı; sorun oturum taşınması değildi.

## En küçük genel düzeltme

- `turkish_nlp.py`: yer bildiren ağrı ifadeleri tek bir ortak desen üzerinden işleniyor. Açık vücut bölgesi → belirti eşleştirmesi kas, baş, boğaz, karın, göğüs, sırt, bel, kulak, diş ve bacak için tanımlı. Böylece yalnız örnek cümleye özel koşul eklenmedi; “boğazımda da ağrı var”, “kulağımda ağrı hissetmiyorum” gibi biçimler de aynı mekanizmayı kullanıyor.
- “Başım da dönüyor” çekimi tamamlandı; aynı yanıttaki ek belirti ayrı kaydediliyor.
- “Emin değilim” içindeki “değilim”, negatif belirti işareti sayılmıyor. Bu ifadenin içindeki olumsuzluk parçası genel olumsuzluk eşleştirmesinden çıkarılıp belirsizlik korunuyor.
- `health_scope.py`: bekleyen soruya ait olup güvenle çözümlenemeyen açık yanıt başlangıçları genel sağlık bilgisi dalına gönderilmiyor. Gerçek hastalık bilgi soruları ve açık sağlık dışı mesajlar kendi yönlendirmelerini koruyor.
- Ek sınır testinde “Evet, migren nedir?” gibi gerçek bir bilgi sorusunun başındaki “Evet”in kısa yanıt sayılabildiği görüldü. Kısa yanıt geri dönüşü bilgi sorusu kalıplarında çalıştırılmayacak şekilde sınırlandı; son tam koşu bu kontrolü de içeriyor.
- `conversation.py`: bu çözümlenemeyen takip yanıtları için, gözlem uydurmadan ve bekleyen soruyu silmeden netleştirme yanıtı ekleniyor. Başarıyla algılanan yanıtlar mevcut gözlem birleştirme → model → tavsiye → sonraki soru akışını kullanıyor.

Bir yanıtta başka bir belirti bildirilmiş olması, bekleyen farklı bir sorunun otomatik olumlanması için kullanılmıyor. Önceki göz sohbeti koruması ve bütün mevcut regresyonlar sürüyor. Yeni belirti sıralamayı veya tavsiyeyi değiştirmeye zorlanmıyor.

## Oturumun gerçekte nasıl taşındığı

Tarayıcı ayrıca bir konuşma kimliği veya tüm geçmişi JSON gövdesinde göndermiyor; API mevcut tasarımında buna ihtiyaç duymuyor. Flask imzalı `medisense_session` çerezinde oturum kimliği, sunucu belleğinde o kimliğe ait sohbet durumu tutuyor. JavaScript aynı kaynağa `fetch` yapıyor; tarayıcı aynı kaynak çerezini otomatik gönderiyor ve istek başlığına mevcut CSRF belirteci ekleniyor.

Bu davranış gerçek tarayıcıyla doğrulandı. Oturum/JavaScript tarafında bir düzeltme gerekmedi; üretim API'si veya JavaScript değiştirilmedi.

## Gerçek HTTP testi

`test_followup_transport.py`, localhost üzerinde gerçek Werkzeug/Flask sunucusu açar. Yedi ayrı yanıt türünün her biri, kendi sabit çerez oturumunda üçer POST turuyla sınanır:

- Evet
- Hayır
- Emin değilim
- Evet, kaslarım ağrıyor
- Hayır, kas ağrım yok
- Kaslarım ağrıyor ve başım da dönüyor
- evet kaslarımda ağrı var

Toplam **7 senaryo / 21 POST turu** geçti. Sunucu tarafında gözlenen oturum kimliklerinin yalnız SHA-256 özetleri kaydedildi; her senaryoda üç tur aynı kimliği kullandı. İsteklerde CSRF başlığı ve başarılı HTTP durumu kontrol edildi. Önceki belirtiler, kas ağrısının doğru üç durumlu değeri, sonraki soruya geçiş, hastalık değerlendirmesi ve tavsiyeler doğrulandı.

[Gerçek HTTP kanıtı](migration_reports/followup_real_http.json)

## Gerçek tarayıcı testi

Kurulu **Google Chrome**, başsız modda geçici profil ile çalıştırıldı. Test sayfası üretimdeki gerçek HTML şablonunu ve `static/app.js` dosyasını kullanır. Yalnız test sunucusunda sunulan harici bir sürücü betiği, mesaj kutusuna yazıp gerçek formu gönderir; üretim uygulamasına test uç noktası eklenmez.

**Üç tur:** ilk belirtiler → “evet kaslarımda ağrı var” → “Hayır”. Form olayı, gerçek `fetch`, CSRF, çerez, sohbet durumunun okunması ve DOM oluşturma akışı birlikte çalıştı. Yan panelde “Kas ağrısı”, bellekte önceki üç belirti, yeni kas ağrısı, sonraki soru, kaynaklı tavsiyeler ve üç POST isteğinde tek oturum kimliği doğrulandı. Bu bir DOM taklidi değil, gerçek Chrome/HTTP testidir; ekran görüntüsü karşılaştırması yapılmadı.

Sandbox içindeki ilk Chrome çalıştırması GPU/erişim hatasıyla durdu. Aynı test izinli sandbox dışı çalıştırmada geçti; tarayıcı kontrolü atlanmadı.

[Tarayıcı ve oturum kanıtı](migration_reports/followup_browser.json)

## Son tam doğrulama

- **415 otomatik test; 0 başarısızlık, 0 hata.** Gerçek HTTP ve gerçek Chrome testleri bu koşuya dahil.
- Mevcut gerçek HTTP doğrulaması: **6 senaryo / 21 kullanıcı turu**, başarılı.
- Korunan dosya denetimi: **79 dosya**, mevcut özet zincirine uygun.
- Algılama testleri olumlu, olumsuz, belirsiz, yer bildiren ve ek belirti içeren yanıtları kapsıyor; açık bir genel bilgi sorusunun takip yanıtı sanılmaması da kontrol ediliyor.

[Tam test günlüğü](migration_reports/test_results_102.txt) · [HTTP ve bütünlük özeti](migration_reports/validation_102.json)

Bu testler yazılım davranışını doğrular; klinik doğruluk kanıtı değildir.

## Değişen dosyalar ve korunanlar

İşlevsel değişiklikler yalnız `turkish_nlp.py`, `health_scope.py`, `conversation.py` içinde. Yeni `test_followup_transport.py`, bu rapor ve doğrulama çıktıları eklendi.

102 hastalık kataloğu, Logistic Regression/model dosyaları, veri setleri, NHS içerikleri, kaynaklı tavsiye kuralları, ilaç akışı, acil güvenlik kuralları, API uç noktaları, JavaScript, CSS, şablon ve eski arşivler değiştirilmedi. API ve tarayıcı oturum taşınması zaten doğru çalıştığından yeniden tasarlanmadı.

Flask sürecini yeniden başlatarak yeni algılama ve yönlendirme kodunu yükleyin.
