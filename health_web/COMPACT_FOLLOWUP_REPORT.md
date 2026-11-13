# Takip turlarında kısa hastalık gösterimi

Tarih: 19 Ekim 2026.

## Değişiklik

İlk değerlendirmede mevcut en fazla üç aday, açıklamaları ve kaynakları gösteriliyor. Sonraki belirti/takip turlarında uzun hastalık paragrafları kaldırılıyor; kısa yanıt kabulü, uygun tek aday veya belirsizlik ifadesi ve sonraki soru kullanılıyor.

Örnek: boğaz ağrısı, ateş ve yorgunluk sonrasında kas ağrısına olumlu yanıt geldiğinde:

> Kas ağrısı yaşadığınızı anladım.
>
> Şu ana kadar verdiğiniz bilgilere göre belirtileriniz en çok Grip ile örtüşüyor. Ancak bu kesin tanı değildir.

İlişkili bildirilen belirtiler kısa olarak ekleniyor. Önceki öneriler değişmediyse uzun metinleri tekrarlamak yerine bunun kısa hatırlatması yapılıyor. Değişen öneri kategorisi güncel içeriğiyle gösteriliyor; geri çekilen öneriler olduğunda önceki önerilerin bazılarının artık uygun olmadığı belirtiliyor. Acil uyarılar bu kısaltmayla gizlenmiyor.

## Tek aday gösterme sınırı

Bu yalnız sunum politikasıdır; hastalık sıralaması veya model değiştirilmedi. Kaynaklı uyumluluk denetiminin tüm aday kayıtları incelenir. İlk adayın en az iki kaynaklı olumlu bildirilen belirtisi olmalı; eksik ayırt edici bilgisi veya açık uyumsuzluğu olmamalı. İlgili bütün rakiplerin kaynaklı olumlu belirti kümeleri, ilk adayın kümesinin **gerçek alt kümesi** olmalı. Eşit veya farklı belirtilerle desteklenen rakip varsa tek adaya zorlanmaz. Kaynak kapsamı olmayan aday kaydı varsa da tek aday gösterilmez.

Bu sınır klinik güven eşiği, olasılık veya tıbbi ağırlık değildir. Model skoru ve skor farkı kullanılmaz. Kaynak kapsamlarının farklı olması bir hastalığı klinik olarak dışlamaz. Destek ayrışmıyorsa şu metin kullanılır:

> Belirtileriniz birkaç farklı durumla ilişkili olabilir, biraz daha bilgiye ihtiyacım var.

Yeni yanıtlarla bu gösterim kararı her turda yeniden hesaplanır. Artık desteklenmeyen tek aday ifadesi sürdürülmez. Açık hastalık açıklaması veya bakım soruları mevcut bilgi akışını korur; kullanıcı açıklama isterse içerik saklanmaz.

## Korunan değerlendirme ve API

Mevcut model, kaynaklı sıralama, tavsiye seçimi, biriken evet/hayır/belirsiz cevaplar ve soru seçimi değişmedi. API'nin `candidates` alanında mevcut en fazla üç aday ve açıklamaları korunur; yalnız `message.text` ve tekrar eden öneri bölümleri kısaltılır. Yeni `presentation` alanı gösterim biçimini ve varsa önde gelen adayın kimliğini belirtir. Arayüzün mevcut `narrative_candidates` davranışı nedeniyle arka plandaki tam API adayları ekranda tekrar karta dönüştürülmez.

## Testler

- **419 test geçti; 0 başarısızlık, 0 hata.** Gerçek Chrome/oturum regresyonu da tam koşuya dahil.
- İlk mesaj + beş takip turu: ilk uzun gösterim, sonraki kısa metinler, belirtilerin korunması, cevaplanan soruların tekrarlanmaması ve beş soru sınırı doğrulandı.
- Her takip turunun API adayları, aynı güncel belirtilerle doğrudan model değerlendirmesinin adaylarıyla karşılaştırıldı; sıralama değişikliği yapılmadığı denetlendi.
- Eşit kaynak desteğinde tek aday seçmeme; büyük model skoru farkına rağmen ayırt edilemeyen rakiplerde tek aday seçmeme; yeni kanıtla gösterilen liderin değişebilmesi; kapsam eksikliğinde belirsizlik test edildi.
- Değişmeyen tavsiyelerin API'de korunup kısa metinde yeniden basılmaması ve yeni acil bulguların kısa gösterimi geçersiz kılması sınandı.
- Önceki göz sohbeti testi açıklamaların ilk turda metinde, takip turlarında API'de korunmasını denetleyecek şekilde güncellendi. Önceki tavsiye testleri tam tekrar yerine güncel öneri verisini ve kısa hatırlatmayı kontrol ediyor.
- Gerçek HTTP: **6 senaryo / 21 tur** başarılı. Ek HTTP smoke: **6 sohbet / 21 tur** başarılı. Hastalık grubu denemeleri: **11 senaryo / 33 tur** başarılı.
- Dosya bütünlüğü: **79 korunan dosya** mevcut özet zincirine uygun.

[Tam test günlüğü](migration_reports/test_results_102.txt) · [Son doğrulama ve bütünlük özeti](migration_reports/validation_102.json)

Testler yazılım davranışını denetler; klinik doğruluk kanıtı değildir.

## Dosyalar

- Yeni `response_presentation.py`: kaynak desteğine göre ihtiyatlı tek-aday sunumu ve tekrarların azaltılması.
- `conversation.py`: ilk gösterimin ve önceki önerilerin sunum durumunu tutma, yanıt metnini yeni sunum katmanından geçirme.
- Yeni `test_compact_followups.py`: dört yeni regresyon testi.
- `test_eye_conversation.py`, `test_health_recommendations.py`: kullanıcı tarafından istenen yeni sunum beklentilerine uyarlanan kontroller.
- Bu rapor ve otomatik test çıktıları.

102 hastalık kataloğu, eğitilmiş Logistic Regression/model dosyaları, veri setleri, NHS içerikleri, uyumluluk değerlendirmesi, tavsiye kuralları, acil kontroller, Flask uç noktaları, JavaScript, CSS, HTML şablonu ve eski arşivlere değişiklik yapılmadı.

Yeni kodun yüklenmesi için Flask sürecini yeniden başlatın.
