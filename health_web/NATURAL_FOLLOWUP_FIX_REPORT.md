# Doğal takip yanıtı ve kaynak gösterimi düzeltmesi

Kontrol tarihi: 19 Ekim 2026.

## Gerçek neden

İki turlu konuşma değişiklik öncesinde gerçek Flask sohbet uç noktasında tekrarlandı. İlk mesajdan boğaz ağrısı, ateş ve yorgunluk doğru çıkarılıyor, `muscle_pain` sorusu bekliyordu. İkinci mesajdan yalnız `fatigue=var` çıkarılıyordu.

Türkçe algılayıcının `kaslarim agriyor` ifadesi aradaki “da” sözcüğünü kapsamıyordu. Ayrıca başka bir açık belirti varken baştaki “Evet” otomatik olarak bekleyen farklı bir soruya bağlanmıyor. Bu ikinci koruma, önceki göz sohbetindeki yanlış olumlamayı önlemek için gerekli: “Evet, gözlerim sulanıyor” cümlesi bir gözden diğerine geçiş sorusunu doğrulamamalı.

Kas ağrısı çıkarılmayınca `conversation.py` bekleyen soruyu temizleyemiyor; modele aynı belirtiler gidiyor, ilişkili belirtiler değişmiyor ve son soruyu yanıtlama hatırlatması gösteriliyordu. Hastalık modeli ve tavsiye katmanında yeniden eğitim veya yeni tıbbi kural gerektiren bir sorun bulunmadı.

## Düzeltmeler

- “Kaslarım da ağrıyor” olumlu çekimi ve “kaslarım (da) ağrımıyor” olumsuz çekimi açıkça eklendi. Belirsizlik işleme korunuyor. Doğrudan çıkarılmış kas ağrısı hem gözleme yazılıyor hem bekleyen aynı soruyu yanıtlıyor; başka bir soruya rastgele “Evet” bağlanmıyor.
- Belirtiler mevcut sözlükte tutulduğu için kas ağrısı ve yorgunluk yinelenen kayıt oluşturmuyor. Önceki gözlemler korunuyor. Model ve kaynaklı uyumluluk güncel belirtilerle yeniden çalışıyor; sıralamayı zorlayan puan veya kural eklenmedi.
- Tavsiye seçimi yeniden çağrılıyor. Yeni belirti her zaman yeni öneri gerektirmediğinden kas ağrısı için sırf yanıt değişsin diye öneri eklenmedi. Mevcut kaynaklı bakım kuralları korunuyor.
- Kas ağrısı, öksürük, burun akıntısı, baş/boğaz ağrısı, ateş, yorgunluk ve göz belirtileri için daha doğal soru metinleri eklendi. Kaynak gerekçesi `questions[].reason` alanında korunuyor; soru cümlesine ve düz yanıt metnine eklenmiyor. Arayüzde ayrı “Bu soruyu neden soruyorum?” açılır açıklamasında gösteriliyor.
- Yeni `source_links.py`, kaynakları belge URL’sine göre tekilleştiriyor; farklı kimlikler, son `/` ve bölüm işaretleri aynı belge için tekrar oluşturmuyor. Belgeyi ayıran sorgu parametreleri korunuyor. Kaynakların mevcut başlıkları, bağlantıları ve tarihleri korunuyor.
- Arayüz kaynakları ayrı numaralı liste öğeleri olarak gösteriyor ve eski mesajlar için de URL tekrarlarını süzüyor. CSS ve sayfa şablonu değiştirilmedi.

## Regresyon testleri

`test_natural_followup.py` sekiz yeni test içerir:

1. Olumlu, olumsuz, belirsiz ve ek belirti içeren doğal cevapların çıkarımı.
2. İstenen iki turlu konuşmada dört gözlem, güncel ilişkili belirtiler, tavsiye seçiminin çağrılması ve sıradaki soruya geçiş.
3. Olumsuz/belirsiz yanıtta önceki belirtilerin korunması ve cevaplanan sorunun tekrarlanmaması.
4. İlgisiz sorunun başka bir belirtiyle yanlış olumlanmaması; göz sohbeti koruması.
5. Aynı belirtiyi bir yanıtta farklı biçimlerde söylemenin tek kayıt oluşturması.
6. Soru gerekçesinin soru cümlesinden ve düz yanıt metninden ayrılması.
7. URL tekilleştirmesi ve farklı sorgu parametreli belgelerin korunması.
8. Sohbetin üst kaynak listesi ve tavsiye kaynaklarında belge URL’lerinin tekilliği.

Mevcut DOM oluşturma testi güncellendi: iki ayrı liste öğesi, yinelenen bağlantının kaldırılması ve ayrı soru gerekçesi denetleniyor. Bu bir gerçek tarayıcı görsel karşılaştırması değildir.

## Sonuçlar

- Tam test koşusu: **411 test, 0 başarısızlık, 0 hata**.
- Gerçek yerel HTTP doğrulaması: **6 senaryo / 21 tur**, başarılı.
- Ek HTTP smoke kontrolü: **6 sohbet / 21 tur**, başarılı.
- Hastalık grupları sohbet kontrolü: **11 senaryo / 33 tur**, başarılı.
- JavaScript sözdizimi kontrolü: başarılı.
- Model/veri/arşiv ve korunan içerik denetimi: **79 dosya** doğrulandı. Önceki onaylı statik değişikliklerin özet zinciri korundu; bu işte yalnız statik JS için yeni sunum değişikliği kaydedildi.

[İki turlu konuşmanın tam çıktısı](migration_reports/natural_followup_conversation.json) · [Test özeti](migration_reports/expansion_102/natural_followup_regression.json) · [Test günlüğü](migration_reports/expansion_102/natural_followup_regression_tests.txt) · [Son HTTP/bütünlük doğrulaması](migration_reports/validation_102.json).

Testler yazılım davranışını doğrular; klinik doğruluk kanıtı değildir.

## Değiştirilen dosyalar

- `turkish_nlp.py`: kas ağrısı çekimleri.
- `conversation.py`: gerekçeyi soru metninden ayırma ve URL tekilleştirme kullanımı.
- `followup_prompts.py`: doğal Türkçe soru metinleri.
- Yeni `source_links.py`; `health_scope.py` ve `health_recommendations.py` içinde bu gösterim yardımcısının kullanılması. Tavsiye seçim kuralları değiştirilmedi.
- `static/app.js`: kaynak listesi ve ayrı açılır soru gerekçesi.
- Yeni `test_natural_followup.py`; güncellenen `test_recommendation_render.py`.
- `asset_integrity.py`, `migration_reports/followup_ui_changes.json`: önceki özetlere bağlı açık sunum değişikliği kaydı; özgün manifestler değiştirilmedi.
- Bu rapor ve otomatik doğrulama çıktıları.

102 hastalık kataloğu, Logistic Regression ve diğer model dosyaları, veri setleri, NHS bilgi/bakım içerikleri, tavsiye bilgi tabanı, acil güvenlik kuralları, Flask API uç noktaları, CSS, HTML şablonu ve eski arşivler korundu.

Yeni kodun yüklenmesi için Flask sürecini yeniden başlatın ve tarayıcıda Ctrl+F5 kullanın.
