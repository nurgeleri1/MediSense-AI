# Üniversite sağlık asistanı prototipi

80 kaynak hastalık profiliyle, açıkça sentetik pozitif gözlem altkümeleri üzerinden
Random Forest ve Logistic Regression karşılaştırmasıdır. Gerçek hasta verisi ve
klinik tanı doğruluğu iddiası içermez. Mevcut CSV'ler, eski eğitim kodları ve web
arayüzü korunur. Yeni dosyaların tamamı bu klasördedir.

Proje kökünden:

```powershell
python prototype_ml/build_and_evaluate.py
python -m unittest discover -s prototype_ml -p test_assistant.py -v
python prototype_ml/assistant.py --positive headache neck_tension --uncertain scalp_tenderness
```

İlk komut bu klasördeki üretilmiş çıktıları yeniden oluşturur; kök proje dosyalarına
yazmaz. Python bağımlılıklarının çalıştırmada kullanılan sürümleri
`artifacts/metadata.json` içinde kayıtlıdır. Gerekli paketler numpy, scikit-learn
ve joblib; bu görevde paket kurulumu yapılmadı.

`assistant.suggest(positive, negative=None, uncertain=None)` yapılandırılmış
belirti listeleri alır. Serbest metin çözümleyicisi değildir. `negative` yalnız
kullanıcının açıkça **yok** dediği belirtilerdir; eksik ve `uncertain` değerler
negatife çevrilmez. Bir Python uygulamasından `prototype_ml` dizini import yoluna
eklenerek `assistant` modülü kullanılabilir. Web entegrasyonu henüz yapılmadı.

Sıralama pozitif belirti uyumunu ve model skorunu birleştirir; kullanıcıya model
olasılığı göstermez. Tek belirtide, düşük uyumda veya çok sayıda yakın adayda ek
bilgi ister. En fazla üç olası durum ve eşleşme gerekçesi döner. Açıklamalar tanı
iddiası içermez. Açıklama metninin İngilizce kaynak orijinali profillerde korunur;
öneri çıktısında Türkçe ad ve Türkçe eşleşme gerekçesi kullanılır. İncelenmemiş
Türkçe çevirisi olan belirtiler uydurulmaz; kaynak terimi etiketiyle gösterilir.

Acil kontrol modeli yüklemeden çalışır. Acil yönlendirme tokenları sınıf
profillerine/eğitim verisine eklenmez. Bazı Türkçe girdi çevirileri açık alias
tablosunda bulunur; tıbbi eşanlamlılıklar otomatik birleştirilmez. Bu sınırlı
kurallar bütün acil durumları yakalayan bir triyaj sistemi değildir.

`artifacts/experiment_report.txt` ana rapordur. `model_comparison.json` profil
problarının sonuçlarını, `scenario_results.json` elle hazırlanmış davranış
senaryolarını, `*_mixed_stress_results.json` etiketsiz karışık belirti stres
girdilerini içerir. `synthetic_train.csv` ve `profile_pair_probes.csv` açıkça
sentetik etiketlidir. `disease_profiles.json` her belirtinin kaynak dosyasını,
ham yazımını ve CSV satır/sütunlarını korur. `normalization_review.json`
eşitlenmemiş belirsizlikleri ve model dışındaki öykü/risk terimlerini listeler.
`ambiguous_training_queries.json` aynı sentetik girdiyle uyumlu farklı profil
etiketlerini gösterir; bu belirsizlikler keyfî etiket silerek giderilmez.

Eğitimde en az üç, profil problarında tam iki pozitif belirti vardır; sorgu
kesişimi yoktur. **Her iki bölüm aynı kaynak profilleri kullanır.** Bu nedenle
yüksek skor bağımsız genelleme veya gerçek tanı doğruluğu değildir. Davranış
testlerinde ek soru isteme/çekimserlik, doğru hastalık tahminiyle aynı metrikte
sayılmaz. Bağımsız danışman senaryoları sonraki değerlendirme adımıdır.
