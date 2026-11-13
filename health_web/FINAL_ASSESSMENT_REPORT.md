# Beş takip yanıtından sonra final değerlendirmesi

Tarih: 19 Ekim 2026.

## Önceki akış neden yetersizdi?

`followup_count`, tamamlanmış değerlendirmeyi değil sorulmuş normal soru sayısını tutuyordu. Beşinci sorunun cevabı işlendiğinde yeni soru engelleniyor ve yalnız sınır mesajı ekleniyordu. Ayrı bir final yanıtı oluşturulmuyordu. Kısa sunum katmanı da takip turu saydığı bu yanıttan uzun açıklamaları ve değişmeyen bakım/başvuru metinlerini çıkarıyordu. Böylece son yanıtta toplanan bilgilerin özeti ve güncel öneriler eksik kalıyordu.

## Yeni davranış

- İlk mesajda mevcut en fazla üç aday, açıklamaları ve kaynakları korunur. Ara takip turlarında üç uzun açıklama tekrar edilmez.
- Beşinci normal sorunun cevabı işlendiğinde ve bekleyen normal soru kalmadığında ayrı final sunumu oluşturulur. Beşinci soru sorulur sorulmaz değerlendirme bitirilmez.
- Final “Değerlendirme tamamlandı” ifadesini, bildirilen olumlu belirtileri, açıkça olumsuzlananları ve belirsiz yanıtları ayrı ayrı içerir. Bildirilmemiş belirtiler negatif kabul edilmez.
- Mevcut kaynaklı ayrım kuralı tek aday için yeterliyse o aday kesin tanı olmadığı belirtilerek gösterilir. Ayrım yoksa güncel en fazla üç adayın adları kısa bir cümlede açıklanır; soru sınırı doldu diye hastalık seçilmez. Finalde artık “biraz daha bilgiye ihtiyacım var” şeklinde cevapsız bir kapanış bırakılmaz.
- Güncel bakım, kaçınılacak davranışlar, doktora başvuru bilgileri ve varsa acil uyarılar finalde tekrar gösterilir. Tavsiye bilgi tabanı veya seçimi değiştirilmez; yalnız finaldeki görünürlük düzeltilir.
- Hangi önerinin neden değiştiğini açıklamayan genel geri çekme mesajı kaldırıldı. Değişmeyen önerilerin geçerli olduğunu söyleyen genel mesaj her ara turda tekrarlanmıyor.
- Otomatik finalden sonra kullanıcı yeni belirti veya yanıt düzeltmesi yazabilir; bütün bilgilerle özet yeniden hesaplanır, altıncı normal soru sorulmaz.
- `bitir`, eldeki verilerden erken final özeti üretir. Önceki açık durdurma davranışı korunur: yeniden belirti eklemek için `devam` kullanılabilir. Bekleyen güvenlik sorusu varsa tamamlandı izlenimi verilmeden mevcut güvenlik uyarısı korunur.
- Acil bulgu, soru sınırından ve erken bitirmeden önce değerlendirilir. Acil mesaj final özeti veya evde bakım ile geciktirilmez.
- Boş veya yalnız boşluk içeren soru gerekçesinde “Bu soruyu neden soruyorum?” başlığı oluşturulmaz.

## Değerlendirme mantığı ve API

Model sıralaması, kaynaklı uyumluluk, olumsuz/belirsiz gözlemlerin işlenmesi ve klinik olasılık göstermeme politikası değişmedi. Final, aynı güncel değerlendirme sonucunu kullanır. Erken bitirmede son güncel değerlendirme yeniden sunulur; önbellekteki eski bir hastalık adı kesinleştirilmez. İç model skorları final API adaylarına aktarılmaz.

Mevcut API alanları korunur; `assessment_complete`, `completion_reason` ve `presentation.mode=final` sunum bilgileri eklenir. Otomatik tamamlanma ile kullanıcının açıkça durdurması ayrı tutulur; böylece otomatik finalden sonra yeni belirtiler kabul edilebilir. Yeni bir değerlendirme motoru veya model eğitimi yoktur.

## Gerçek konuşma regresyonu

İlk mesaj: “Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.”

Takip yanıtları sırasıyla kas ağrısı, öksürük, burun tıkanıklığı, hapşırma ve ses kısıklığını olumlar. Son yanıtta sekiz olumlu belirti korunur; soru sayısı beşte, bekleyen soru boş ve `assessment_complete=true` olur. Kaynaklı desteğin ayrışmadığı bu örnekte tek hastalık seçilmez. Güncel bakım ve başvuru metinleri finalde yer alır.

[Altı turlu gerçek API konuşmasının tam çıktısı](migration_reports/final_assessment_conversation.json)

## Test sonuçları

- **424 test geçti; 0 başarısızlık, 0 hata.** Gerçek Chrome/oturum testi de tam koşuya dahil.
- Yeni beş regresyon: beşinci cevaptan sonra final; negatif/belirsiz yanıtlarla son özet; erken bitirme ve ardından acil bildirim; otomatik finalden sonra yeni belirti/tavsiye güncelleme; gereksiz genel mesajların kaldırılması.
- Mevcut kısa sunum testleri final turunu da kabul edecek şekilde güncellendi. Tavsiye testleri tam öneri verisinin korunmasını ve tekrar cümlesinin kaldırılmasını kontrol ediyor.
- DOM testi boşluklardan oluşan soru gerekçesinde açılır başlığın gizlenmesini doğruluyor.
- Gerçek yerel HTTP: 6 senaryo / 21 tur başarılı.
- Ek HTTP smoke: 6 sohbet / 21 tur başarılı.
- Hastalık grubu sohbet kontrolü: 11 senaryo / 33 tur başarılı.
- JavaScript sözdizimi kontrolü başarılı.
- 79 korunan dosya mevcut SHA-256 özet zincirine uygun; yeni sunum düzeltmesi yalnız statik JS için ayrı kaydedildi.

[Tam test günlüğü](migration_reports/test_results_102.txt) · [HTTP ve bütünlük doğrulaması](migration_reports/validation_102.json)

Testler yazılım davranışını doğrular; klinik doğruluk kanıtı değildir.

## Dosyalar

- Yeni `final_assessment.py`: finalin kısa, güvenli sunumu.
- `conversation.py`: soru sınırında/erken bitirmede final üretimi ve son değerlendirme durumunun tutulması.
- `response_presentation.py`: gereksiz genel tekrar mesajlarının kaldırılması.
- `static/app.js`: boş gerekçe başlığının gizlenmesi; CSS ve şablon değişmedi.
- Yeni `test_final_assessment.py`; `test_compact_followups.py`, `test_health_recommendations.py`, `test_recommendation_render.py`: yeni sunum beklentileri ve regresyonlar.
- `asset_integrity.py`, `migration_reports/final_ui_changes.json`: önceki değişikliklere bağlı açık statik dosya özet zinciri; eski manifestler korunur.
- Bu rapor ve doğrulama çıktıları.

102 hastalık bilgi tabanı, Logistic Regression/model dosyaları, veri setleri, kaynaklı uyumluluk sistemi, NHS bakım içerikleri, tavsiye kuralları, acil kurallar, Flask uç noktaları, CSS/şablon ve eski arşivler değiştirilmedi.

Flask sürecini yeniden başlatın; tarayıcıda Ctrl+F5 kullanın.
