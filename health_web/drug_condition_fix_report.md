# İlaç–hastalık ilişkisi ve değerlendirme düzeltmesi

Kontrol tarihi: 18 Ekim 2026.

Verilen konuşma hem mevcut gerçek Logistic Regression modeliyle hem de bilerek
panik adayları döndüren bir model taklidiyle otomatik olarak doğrulandı:

1. `midem bulanıyor başım dönüyor`: hastalık listesi gösterilmez; daha fazla bilgi istenir.
2. `arveles içsem işe yarar mı`: kaynaklı genel kullanım bilgisi verilir; hangi durum için sorulduğu sorulur. Gereksiz form/güç sorulmaz.
3. `panik atak için?`: Arveles bağlamı korunur ve `drug_for_condition` yanıtı verilir. Kontrol edilen KÜB kullanım alanlarına dayanılır; kişisel reçete veya doz önerilmez.

Parol–grip/soğuk algınlığı yanıtı belirti giderilmesi ile hastalığın tedavisini
ayırır. Augmentin–grip/soğuk algınlığı yanıtı antibiyotiğin viral hastalığı tedavi
etmediğini açıklar. Kayıtlı olmayan ilişkilerden olumlu veya olumsuz etkinlik
sonucu çıkarılmaz. Kaynak ve kontrol tarihleri `drug_indications.json` ile
mevcut ürün kaynaklarında kayıtlıdır. Tıbbi doğrulama kapsamı sınırlıdır; sistem
klinik tanı veya kişisel ilaç uygunluğu belirlemez.

Bekleyen güvenlik soruları ilaç yanıtında soru kimliği ve metniyle görünür kalır.
`Bilmiyorum` yanıtları korunur; sonraki kısa yanıt aynı soruya bağlanır. Gerçek
acil bulgular ilaç sorusundan önce değerlendirilir.

## Değiştirilen ve eklenen dosyalar

Tüm yollar `health_web/` altındadır.

| Dosya | Değişiklik |
|---|---|
| `assessment_policy.py` | Yeni: özgül olmayan belirtilerde aday sunumunu erteler; açık ruhsal belirti olmadan panik adaylarını göstermez. |
| `drug_conditions.py` | Yeni: genel kullanım ve `drug_for_condition` yönlendirmesi; ilaç ve açıkça sorulmuş ilişki bağlamı. |
| `drug_indications.json` | Yeni: kaynakları kayıtlı sınırlı kullanım alanı ve ilaç–hastalık ilişki kayıtları. |
| `medicines.py` | Yeni yönlendirmeyi mevcut CSV/ürün akışına bağlar; marka değişiminde eski ilaç bağlamını temizler. |
| `conversation.py` | Sunum politikasını uygular; ertelenmiş adayları bağlamdan çıkarır; bekleyen güvenlik sorularını ilaç yanıtlarında korur. |
| `app.py` | Aynı sunum kontrolünü eski `/api/evaluate` uç noktasına uygular. |
| `health_scope.py` | Mevcut belirtilere verilen süre yanıtını sağlık dışı saymaz. |
| `test_drug_conditions.py` | Yeni: 21 test; bildirilen konuşma, gerçek model, takip soruları, veri eksikliği, kaynaklar, doz ve acil önceliği. |
| `test_medicines.py` | Genel Augmentin kullanım sorusunu artık form gerektiren örneklerden ayırır. |
| `test_medicine_csv_flow.py` | Genel Arveles/Augmentin sorularında yeni, kaynaklı bilgi davranışını bekler. |
| `README.md` | Yönlendirme, kaynak kapsamı, sunum politikası ve güvenlik bağlamını belgeler. |
| `drug_test_results.txt` | Tüm testlerin ayrıntılı son çalışma kaydı. |
| `drug_condition_fix_report.md` | Bu değişiklik ve doğrulama raporu. |

## Test sonuçları

```powershell
python -B -m unittest discover -s health_web -p "test_*.py" -q
```

Son çalıştırma: **128 test başarılı**, hata veya başarısızlık yok. Bu toplam
21 yeni regresyon testini içerir. Testler yerel kaynak kayıtlarıyla çalışır;
çalıştırma sırasında ağa veya model eğitimine ihtiyaç duymaz.

Başlangıç ve bitiş SHA-256 karşılaştırmasında `prototype_ml/`, `data/`,
`health_web/data/`, `static/` ve `templates/` altındaki **54 dosya aynı kaldı**.
Bu kontrol IDE'de açık `prototype_ml/benim_testim.py` dosyasını da içerir.
Eğitilmiş model, mevcut veri setleri ve web tasarımı değiştirilmedi.
