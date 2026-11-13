# Sağlık alanı filtresi: “hissediyorum” regresyonu

Tarih: 19 Ekim 2026.

## Gerçek neden

Kullanıcının mesajı mevcut Flask `/api/chat` uç noktasında değişiklik öncesinde iki kez çalıştırıldı:

> Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.

Türkçe algılama her iki denemede de `sore_throat=var`, `fever=var`, `fatigue=var` üretti. Buna rağmen mesaj `out_of_scope` sonucuyla reddediliyordu.

Neden, `conversation.py` tarafından çağrılan `health_scope.route()` içindeki öncelikli sağlık dışı konu kontrolüydü. Finans terimleri için kullanılan `hisse\w*` deseni “hissediyorum” kelimesini de eşleştiriyordu. Kontrol, doğru çıkarılmış belirtilerin değerlendirilmesine geçilmeden önce reddetme üretiyordu. Tavsiye sistemi bu istekte çağrılmıyordu; `health_recommendations.py` ile belirti algılama arasında bir uyumsuzluk bulunmadı.

## Dar kapsamlı düzeltme

`health_scope.py` içinde yalnız finans teriminin eşleştirmesi daraltıldı. “Hisse”, “hisseler”, “hissesi”, “hisseyi” gibi finans ifadeleri eşleşmeye devam ediyor; “hissediyorum”, “hissedilen”, “hissetmiyorum” gibi duyum fiilleri eşleşmiyor.

Sağlık dışı kontrol kaldırılmadı, her mesaj sağlık konusu sayılmadı ve yönlendirme öncelikleri değiştirilmedi. Türkçe algılayıcı, tavsiye seçimi, model, sohbet hafızası ve arayüzde değişiklik yapılmadı.

## Yeni regresyonlar

`test_scope_sensory_verbs.py` altı test içerir:

1. Günlük boğaz ağrısı, ateş, halsizlik ve birleşik mesajın doğru algılanması/yönlendirilmesi.
2. Duyum fiillerinin finans terimlerinden ayrılması; finans çekimlerinin korunması.
3. Bildirilen mesajın tavsiye katmanına ulaşması; en fazla üç aday, kaynaklı bakım/başvuru bilgisi ve takip sorusu.
4. Aynı mesajın dört kez gönderilmesinde belirtilerin, soru sayacının ve bekleyen sorunun korunması; aynı sorunun yeniden sorulmaması.
5. Finans, programlama, başkent, hava durumu ve film mesajlarının reddedilmesi; modelin çağrılmaması ve önceki belirtilerin bozulmaması.
6. “Hissediyorum” içeren göğüs ağrısı + nefes darlığı mesajında acil öncelik, boş aday/bakım listesi ve 112 yönlendirmesi.

## Sonuçlar

- Yeni altı test: geçti.
- Tam otomatik test koşusu: **403 test; 0 başarısızlık, 0 hata**.
- Gerçek yerel HTTP: **6 senaryo / 21 kullanıcı turu** geçti.
- Hastalık grupları sohbet denemeleri: **11 senaryo / 33 tur** geçti.
- Mevcut bütünlük denetimi: **79 dosya** doğrulandı. Önceki onaylı statik dosya değişiklikleri mevcut özet zincirine uygun; bu düzeltmede statik dosyalara yazılmadı.

Kanıtlar: [test özeti](migration_reports/expansion_102/scope_sensory_regression.json), [tam test günlüğü](migration_reports/expansion_102/scope_sensory_regression_tests.txt), [HTTP ve bütünlük doğrulaması](migration_reports/validation_102.json).

Bu testler yazılım regresyonlarını denetler; klinik doğruluk kanıtı değildir.

## Değiştirilen dosyalar

- `health_scope.py`: daraltılmış finans deseni ve açıklayıcı yorum.
- `test_scope_sensory_verbs.py`: yeni regresyon testleri.
- Bu Markdown raporu ve otomatik doğrulama günlükleri.

`conversation.py`, `turkish_nlp.py`, `health_recommendations.py`, NHS içerikleri, 102 hastalık kataloğu, Logistic Regression dosyaları, veri setleri, Flask API, arayüz ve eski arşivler korundu.

Çalışan Flask sürecini yeniden başlatın:

```powershell
python -B health_web/app.py
```
