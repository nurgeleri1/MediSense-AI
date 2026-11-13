# MediSense AI: 102 hastalıklı modele geçiş

18 Ekim 2026. Kullanıcının inceleme planını onaylamasından sonra uygulanmıştır.

## Çalışan uygulama ve bağımlılıklar

Giriş noktası `health_web/app.py` içindeki `create_app()` ve doğrudan çalıştırma
bloğudur. Modern sohbet `/api/chat` kullanır; `/api/evaluate` korunmuştur.

```powershell
python -B health_web/app.py
```

Tarayıcı: http://127.0.0.1:5000. Açık eski süreci Ctrl+C ile kapatıp yeniden başlatın.

Önceki Flask bağlantısı `prototype_ml/assistant.py` üzerinden 80 sentetik profil
kullanıyordu; 200 hastalıklı modeller etkin Flask bağımlılığı değildi.
`prototype_ml/assistant.py` mevcut güvenlik kuralları ve eski regresyon testleri
için hâlâ gereklidir; dosya ve klasör korunmuştur. Kök `data/` da korunmuştur.

## Model doğrulaması

| Kontrol | Sonuç |
| --- | --- |
| Veri | `data/medisense_secili_hastaliklar.csv`, 66.831 satır |
| Sınıf | 102; CSV, metadata ve model sınıfları aynı |
| Özellik | 263; CSV sütunları ile metadata sırası aynı |
| Etkin model | `models_102/logistic_regression.joblib` |
| LR boyutu | 218.359 bayt; katsayı matrisi 102 × 263 |
| Çalışma | Süreç başına önbellek; sadece çıkarım, eğitim yok |
| Diğer modeller | Random Forest ve Extra Trees korunur, yüklenmez |
| Bütünlük | Veri, LR ve metadata SHA-256 değerleri yüklemede kontrol edilir |

Kayıtlı `models_102/comparison.csv` dosyasında LR tam test doğruluğu 0,9612,
iki belirtili senaryoda 0,531'dir. Bunlar mevcut sentetik veri değerlendirmeleridir;
bu geçişte yeniden eğitim veya klinik doğrulama yapılmamıştır.

## Sohbet davranışı

- İlk güvenle eşleşen olumlu belirti mesajında en fazla üç gerçek model sınıfı
  sunulur. Kesin tanı veya klinik hastalık olasılığı olmadığı açıkça belirtilir.
- Fiziksel, özgül olmayan belirtiler tek başına panik bozukluğu, anksiyete veya
  depresyon adayı üretmek için yeterli sayılmaz; bu adaylar açık ruhsal belirti
  bildirimi yoksa sunumdan çıkarılır.
- Önceki olumlu, olumsuz ve bilinmeyen yanıtlar korunur. Her belirti yanıtında
  model yeniden değerlendirilir; aynı sonuç gereksiz tekrar edilmez.
- Modelin sabit ikili girişi korunur. Bildirilmeyen özelliklerin 0 olması kesin
  negatif klinik bulgu olarak açıklanmaz. Hayır ve bilinmeyen sayısal model
  vektörünü farklı etkilemez; kayıt ve soru seçimi bakımından ayrı tutulur.
  Olumsuz yanıtlar için uydurma puan düzeltmesi uygulanmaz.
- 263 sütunun 215'i açık anlamla Türkçe belirtiye eşlenmiştir. Kalan sütunlar
  otomatik soru olarak sorulmaz. Özellikle `regurgitation.1` ve genel karın
  ağrısından “keskin karın ağrısı” gibi belirsiz çıkarımlar yapılmaz.
- Ek soru, ilk üç sınıfın eğitim verisindeki belirti sıklıkları arasındaki
  farka göre seçilir. İlgili iki adayın adı ve sorunun gerekçesi gösterilir.
  Bu istatistikler klinik kanıt olarak sunulmaz.
- Normal ek sorular en fazla beştir; aynı soru tekrar seçilmez.
  “Bitir” erken bitirir, “Devam” sürdürür. Güvenlik soruları sınırdan muaftır.
- Göğüs ağrısı ve nefes darlığı dahil mevcut acil akış sıralamadan önce gelir;
  112 yönlendirmesinde hastalık listesi gösterilmez. Yeni göğüs ağrısı adları
  ve bitirilmiş değerlendirmedeki aciller de kapsanır.
- İlaç soruları, ilaç–hastalık ilişkisi, takip soruları ve bekleyen güvenlik
  soruları korunur. İlaç ve doğrudan bilgi soruları model değerlendirmesine gitmez.

## NHS ve arayüz

`templates/`, `static/`, `medical_information.py`, `medical_information.json`
ve mevcut ilaç bilgi tabanı değişmemiştir. NHS kaynakları korunur.
Yeni modeldeki dokuz hastalık adı mevcut kaynak anahtarlarıyla açıkça
eşleştirilmiştir. Diğer sınıflara açıklama veya öneri uydurulmaz; bilgi eksikliği
belirtilir. Doğrudan sağlık bilgisi katmanındaki mevcut 15 açıklama korunur.

## Arşiv ve bütünlük

Kod bağımlılık taraması, 200 hastalıklı paketlerin yalnız kendi eğitim, analiz
ve test betiklerince kullanıldığını doğruladı. Testler geçtikten sonra aşağıdaki
dosyalar **silinmeden** `health_web/archive/legacy_200/` içine taşındı:

- `models_200/`, `models_200_experimental/`
- `data/medisense_200_hastalik_egitim.csv`
- `train_medisense_200.py`, `train_medisense_200_experimental.py`
- `analiz_medisense_200.py`, `test_medisense_200.py`

Göreli dizin yapısı korunduğu için betiklerin kendi CSV ve model bağımlılıkları
arşivde çözülmeye devam eder. Eğitim betikleri çalıştırılmadı.
`prototype_ml/`, etkin 102 veri seti ve üç 102 model dosyası yerinde korundu.

Başlangıçta kaydedilen 75 korunan dosyanın ve arşivlenen 16 dosyanın
SHA-256/boyut kontrolleri geçti. Toplam 79 benzersiz dosya doğrulandı;
arşivdeki dosyalar özgün içerikleriyle duruyor. Hiçbir dosya silinmedi.

## Testler ve tekrar çalıştırma

```powershell
python -B health_web/validate_migration_102.py
```

- 146 otomatik test: 0 hata, 0 başarısızlık. Bunların 18'i yeni 102 geçiş testidir.
- Gerçek yerel HTTP: 6 senaryo, 21 kullanıcı mesajı; tüm kontroller geçti.
- Mevcut `smoke_chat.py` de yeni modelin belirsiz belirti akışına uyarlandı:
  ayrıca 6 konuşma, 21 mesaj geçti; `example_conversations.json` yenilendi.
- Kapsam: model/sütun sırası, yalnız LR yükleme ve önbellek, ilk üç aday,
  olumlu yanıtla model girdisinin değişmesi, tri-state kayıt, beş soru sınırı,
  gerekçeli sorular, Türkçe eşleme, belirsizlik, NHS, eski API, ilaç bağlamı,
  değerlendirmeyi bitirme ve acil öncelik.
- Kanıtlar: `migration_reports/test_results_102.txt`, `http_checks_102.json`,
  `validation_102.json`, `before_manifest.json`, `after_manifest.json`,
  `archive_200_manifest.json`.

Geçiş öncesindeki eski modelin belirli sonuçlarını bekleyen iki test beklentisi
yeni gereksinimlere uyarlandı: ilk baş ağrısında üç aday ve bulantı/baş dönmesinde
psikiyatrik olmayan model adayları. Eski güvenlik ve ilaç testleri korunmuştur.

## Değişen dosyalar

Güncellenen kod: `app.py`, `conversation.py`, `assessment_policy.py`,
`turkish_nlp.py`, `labels.py`.

Yeni kod/veri: `model_102.py`, `mapping_102.py`, `prepare_support_102.py`,
`model_support_102.json`, `validate_migration_102.py`.
Destek JSON'u eğitim değil, yalnız soru seçimi istatistiğidir.

Testler: yeni `test_backend_102.py`; güncellenen `test_app.py`,
`test_drug_conditions.py`, `smoke_chat.py`, `example_conversations.json`.
Belgeler: `README.md`, bu rapor ve denetim çıktıları.
Taşınan 200 paketi yukarıda listelenmiştir. `train_medisense_102.py` ve
`test_medisense_102.py` değiştirilmemiştir.

Sınırlar: Türkçe çözümleyici açık sözlük ve kalıplarla çalışır; her ifade veya
yazım hatasını anlayamaz. Tüm 102 sınıf için kaynaklı açıklama mevcut değildir.
Sistem klinik tanı veya klinik triyaj doğrulamasına sahip değildir.
