# MediSense AI — Türkçe sağlık sohbeti

Sohbete göre güncellenen öneriler: [sağlık tavsiyeleri kapsam ve test raporu](HEALTH_RECOMMENDATIONS_REPORT.md).
Mevcut NHS kuralları korunur; `health_recommendations.py` birikmiş olumlu, olumsuz
ve belirsiz gözlemlere göre uygun önerileri her belirti yanıtında yeniden seçer.
`health_recommendations.json` ek kaynaklı kuralları içerir. Acil/güvenlik netleştirme
akışı normal bakım önerilerinden önce gelir; öneriler ilaç veya doz üretmez.
102 hastalık için bakım protokolü bulunduğu iddia edilmez; kayıt bazındaki eksikler
`health_recommendations_coverage.json` ve raporda ayrı gösterilir.

Proje kökünde, mevcut modelin Python ortamında:

```powershell
python -B health_web/app.py
```

**http://127.0.0.1:5000** adresini açın. Eski Flask süreci çalışıyorsa önce
terminalinde `Ctrl+C` ile kapatıp yeniden başlatın. Tarayıcı eski dosyaları
gösterirse `Ctrl+F5` ile yenileyin. Yeni ana etkileşim serbest metin sohbetidir.

### Sohbet geçmişi (yerel PostgreSQL)

Sohbetler bu bilgisayardaki yerel PostgreSQL veritabanında saklanır; hiçbir uzak
sunucuya gönderilmez. Kurulum:

1. `medisense` veritabanını oluşturun: `CREATE DATABASE medisense;`
2. Proje kökündeki `.env.example` dosyasını `.env` olarak kopyalayıp
   `DATABASE_URL` içindeki şifreyi doldurun. `.env` Git'e eklenmez; şifre koda yazılmaz.
3. Bağlantıyı test edip tabloları oluşturun:

   ```powershell
   python -B health_web/db.py
   ```

- **Hesaplar:** Uygulama açıldığında giriş ekranı gelir; ad, e-posta ve şifreyle
  kayıt olunur. `users` tablosunda yalnız ad, e-posta ve Argon2id şifre özeti
  tutulur; düz metin şifre saklanmaz. Oturum imzası için `.env` içinde
  `SECRET_KEY` gerekir (bkz. `.env.example`).
- **Saklanan veriler:** `chat_sessions` (oturum başlığı, durum, kaydedilen
  belirtiler, devam etmek için konuşma bağlamı, sahibi olan hesap) ve
  `chat_messages` (kullanıcı ve asistan mesajları). Her kullanıcı yalnız kendi
  sohbetlerini görür, devam ettirir ve silebilir.
- **Saklama süresi:** Otomatik silme yoktur. Kullanıcı sohbetleri kullanıcı
  silene kadar saklanır; silme onay penceresinden sonra sohbet ve mesajları tek
  işlemde silinir. Hesaplardan önce kaydedilmiş eski sohbetler hiçbir kullanıcıya
  gösterilmez, atanmaz ve otomatik silinmez.
- **Kişisel bilgi:** Hesap için ad ve e-posta dışında kişisel bilgi istenmez.
  Mesajlar olduğu gibi saklandığı için T.C. kimlik numarası, telefon veya adres
  gibi bilgileri sohbete yazmayın.
- Veritabanına ulaşılamazsa giriş devre dışı bırakılmaz; sayfa ve API güvenli
  bir hata döndürür. Testler veritabanına hiç bağlanmaz.

Örnek: “Üç gündür başım ağrıyor, öksürüyorum ve halsizim.” Ardından soruya
“Var”, “Yok”, “Bilmiyorum” veya açıklayıcı bir cümleyle yanıt verilebilir.
“Yanlış söyledim, baş ağrım yok” önceki kaydı düzeltir. “Başka ne olabilir?”
mevcut belirtileri koruyarak aynı modelle yeniden değerlendirme yapar. Her belirti
değerlendirmesinde en fazla üç aday tekrar gösterilir. “Ne yapmalıyım?” kaynaklı
bakım önerilerini, “Bu hastalık nedir?” konuşulan duruma ilişkin açıklamayı getirir.
Birden fazla durum konuşulmuşsa asistan hangisini kastettiğinizi sorar.

## Nasıl çalışır?

Son kapsam güncellemesi: [102 hastalık kaynak ve test raporu](EXPANSION_102_REPORT.md).
Modelin 102 adayının tamamı incelenir. Kaynaklı belirti desteği ile LR sırası
ayrı tutulur; aynı destek düzeyinde model sırası korunur. 102 hastalık için
kaynak içeriği incelenmiş eşleştirme vardır. Bu klinik doğrulama değildir.
Bilgi eksikliği hastalığı dışlamaz;
desteksiz adaylarla liste üçe tamamlanmaz. Her belirti değerlendirmesinde
en fazla üç aday ve bildirilen, kaynakla ilişkili belirtiler gösterilir.

- Etkin model `models_102/logistic_regression.joblib`: 102 sınıf, 263 özellik.
  CSV, metadata ve özellik sırası kontrol edilir; model süreçte bir kez yüklenir.
  İstek sırasında eğitim yapılmaz. Ayrıntılar: [geçiş raporu](MIGRATION_102_REPORT.md).
- `mapping_102.py`: 215 özelliğin açık Türkçe eşleştirmesi; belirsiz terimler
  tahmin edilmez. `model_support_102.json` eski soru seçimi için çıkarılan sentetik
  sıklıkları ve dosya özetlerini içerir. Artık yalnız bütünlük/sıra doğrulamasında
  kullanılır; sıklıklar yeni uyumlulukta veya soru seçiminde kullanılmaz.
- `turkish_nlp.py`: açık Türkçe ifadeler, belirli çekimler ve olumsuzluk kapsamı.
- `conversation.py`: biriken var/yok/belirsiz kaydı, tek bekleyen soru,
  sorulmuş sorular, düzeltmeler ve Türkçe yanıtların oluşturulması.
- `app.py`: geçici sunucu oturumu, CSRF ve mevcut `suggest()` bağlantısı.
- `templates/index.html`, `static/style.css`, `static/app.js`: sohbet ekranı.
- `test_app.py`, `test_chat.py`: eski API ve yeni sohbet regresyon testleri.
- `validate_migration_102.py`: testler, gerçek yerel HTTP ve dosya bütünlüğü denetimi.
- `chat_change_report.txt`, [`reports/test_results.txt`](reports/test_results.txt), `example_conversations.json`:
  hata analizi ve test kanıtları.

Sohbet API’si: `POST /api/chat`, JSON gövdesi `{ "message": "Ateşim yok" }`.
`GET /api/bootstrap` yanıtından alınan `X-CSRF-Token` başlığı ve oturum cookie’si
gerekir. Belirti değerlendirmesine yönlendirilen mesajlarda yalnız birikmiş belirti
kodları şu fonksiyona gider; ilaç ve doğrudan bilgi soruları modeli çağırmaz:

```python
suggest(positive, negative=negative, uncertain=uncertain,
        model_name="logistic_regression")
```

Sohbet geçmişi, süre ifadeleri ve ham cümleler modele gönderilmez. Süreler yalnız
sohbet bağlamıdır. Açık düzeltme önceki belirti durumunu değiştirir. Bir seferde
tek soru sorulur. Sorulmuş tokenlar otomatik tekrar sorulmaz. Yanıtı belirsiz
kalan güvenlik soruları sonucu engeller; kullanıcı adını belirterek yanıtını
düzeltebilir veya sağlık değerlendirmesi alabilir. Acil durumda hastalık
listesi yerine 112 yönlendirmesi gelir. En fazla beş normal ek soru sorulur;
güvenlik soruları bu sınırın dışındadır. “Bitir” değerlendirmeyi bitirir,
“Devam” sürdürür; beş soru sınırı sıfırlanmaz. Yeni sohbet temiz başlangıçtır.

Güvenle eşleşen ilk olumlu belirtilerde en fazla üç model adayı gösterilir.
Her yanıtla birikmiş belirtiler yeniden değerlendirilir ve en fazla üç aday gösterilir.
Ayırt edici sorunun hangi adaylarla kaynak ilişkisi bulunduğu açıklanır.
Evet/Hayır/Emin değilim ayrı tutulur. Sabit ikili modelde yalnız bildirilen
olumlu özellikler 1 olur; diğer girişlerdeki 0, kesin klinik yokluk anlamına
gelmez. Açık “hayır” ile belirsizlik modele farklı sayısal değerler vermez;
soru seçimi ve sohbet kaydında ayrı tutulur. Skorlar klinik yüzde olarak sunulmaz.

Eski `/api/evaluate` API’si geriye uyumluluk için korunur; sohbet ekranı bunu
kullanmaz. `selected` gönderilmeyen eski API istekleri artık önceki seçimleri
silmez. Boş listeyi açıkça göndermek seçimleri temizler.

## Dil anlama ve tıbbi sınırlar

### Kaynakları kayıtlı bilgilendirme katmanı

`medical_information.json`, 17 Ekim 2026 tarihinde herkese açık NHS ve MedlinePlus
sayfalarından kontrol edilerek Türkçe özetlenmiş 15 durum açıklaması, genel bakım
kuralları ve doktora başvuru bilgilerini içerir. Her içerik kaynak kimliğiyle
eşleştirilir; URL, kaynak başlığı, kontrol edilen bölümler ve erişim tarihi
kayıtlıdır. `medical_information.py` bu kayıtları yalnız uygun olumlu belirtiler
ve modelin döndürdüğü durumlarla ilişkilendirir. Bağlantılar sohbet mesajında
gösterilir. Tıbbi ilaç veya doz önerisi üretilmez.

Bu, hekim onayı veya klinik doğrulama değildir. Mevcut 15 kaynaklı açıklama
korunur. Yeni modelin dokuz sınıfı mevcut açıklamalarla açıkça eşleştirilmiştir;
diğer adaylarda kayıtlı açıklama olmadığı belirtilir. Eğitim verileri veya
eski profillerin önlem metinleri tıbbi tavsiye kaynağı olarak kullanılmaz.

“Başım da ağrıyor”, “boğazım ağrıyor”, “yutkunmakta zorlanıyorum” desteklenir.
Yutma güçlüğü, tamamen yutamama ile eşitlenmez. Yutma güçlüğünde önce tek bir
güvenlik sorusu sorulur. Tamamen yutamama bildirilirse 112 yönlendirmesi yapılır;
bu ek güvenlik bağlamı eğitilmiş modelin sözlüğüne gönderilmez. Yutma güçlüğü veya
belirsizliği varken ağızdan yiyecek/sıvı önerileri gösterilmez. Kişiye özel sıvı
kısıtlamaları genel önerilerin önündedir.

Baş ağrısı ve öksürük gibi bazı belirtilerde hastalık sıralamak için bilgi az
olsa da kaynaklı genel bakım bilgisi sunulabilir; bu, hastalık tahmini değildir.
Bilgi sorularındaki hastalık adları yeni pozitif belirti olarak kaydedilmez.

Bu sürüm **haricî bir büyük dil modeli kullanmaz**. Mevcut makine öğrenmesi
sıralayıcısı, yerel Türkçe ifade eşleyicisi ve durum tutan diyalog katmanı vardır.
Serbest metin girişi desteklenir, fakat her Türkçe ifade, yazım hatası veya
karmaşık olumsuzluk anlaşılmaz. Desteklenmeyen ifadelerden belirti veya tanı
uydurulmaz; açıklama istenir. Sözlük ve çekim kapsamı testlerle genişletilebilir.
“Başka ne olabilir?” talebi, modele ait olmayan bir hastalık üretmez.

Olumsuzluk var/yok/belirsiz olarak ayrılır. Genel ateş ile yüksek ateş veya
baş dönmesi ile vertigo otomatik birleştirilmez. Anlamı belirsiz iki kaynak
terimi (`scurring`, `spotting_urination`) konuşma sorularına açılmaz.

Kaynak profillerinde klinik doğrulaması kanıtlanmış hastalık açıklaması yoktur;
yeni katmanda kaynağı kontrol edilmiş kısa bilgiler, doğrulanmış kişisel tanı
gibi sunulmaz. Olası durum adları yalnız `suggest()` çıktısından alınır; skorlar
olasılık yüzdesi olarak gösterilmez. `low_compatibility` konuşmayı bitirmez veya
yakınmaların önemsiz olduğu anlamına gelmez. Güvenlik kuralları tüm acilleri
kapsayan klinik triyaj yerine geçmez.

`prototype_ml/`, `data/`, model ve eğitim dosyalarına yazılmaz. Bytecode da bu
korunan klasörlerde oluşturulmaz. Etkin sohbet tek Flask sürecinin belleğinde
tutulur; bir saat hareketsizlikte, sunucu yeniden başlatılınca veya Yeni sohbet
ile bellekten temizlenir. Sohbet geçmişi ve bağlamı ayrıca yerel PostgreSQL
veritabanına kaydedilir; bellekten silinen etkin sohbet giriş yapan kullanıcı için
veritabanından geri yüklenir (bkz. "Sohbet geçmişi"). Kalıcı
tarayıcı deposu kullanılmaz.
Bu, çok süreçli üretim yayını veya klinik kullanım için doğrulanmış bir sistem değildir.

## Testler

```powershell
python -B -m unittest discover -s health_web -p "test_*.py" -v
python -B health_web/validate_migration_102.py
node --check health_web/static/app.js
```

Yeni doğrulama betiği geçici bir yerel portta sunucuyu başlatır, altı örnek
sohbeti çalıştırır ve sunucuyu kapatır. Test ve bütünlük çıktıları
`health_web/migration_reports/` altına yazılır. Örnekler sentetik test verisidir.
Eksik bağımlılıklar için `requirements.txt` kullanılabilir; çalışan model
ortamını ve scikit-learn sürümünü değiştirmeden kullanmak tercih edilir.
# Sağlık alanı yönlendirmesi

Sohbet, model çağrısından önce `health_scope.py` ile yönlendirilir. Sağlık dışı
mesajlar sabit kapsam yanıtı alır ve belirti geçmişini değiştirmez. Doğrudan
hastalık soruları `medical_information.json` içindeki kaynaklı açıklamalardan
yanıtlanır; kişisel belirti veya model tahmini olarak kaydedilmez. Kayıtlı bilgi
bulunmayan sağlık sorularında açıklama veya tedavi önerisi üretilmez.

Belirtiler mevcut Logistic Regression modeline aktarılır; en fazla üç olasılık
gösterilir. Bilinen acil bulgular bu yönlendirmelerden önce değerlendirilir ve
model kullanılamadığında da 112 yanıtı verilir. Kapsam kontrolü yerel Türkçe
kurallara dayanır; serbest dilin tüm ifade biçimlerini kapsayan bir sınıflandırıcı
değildir. Bilgi tabanı da tüm hastalıkları kapsamaz.

Migren, grip ve sinüzit için genel bakım metinleri NHS sayfalarından kontrol
edilmiştir; ilgili kaynak kayıtlarında kontrol tarihi tutulur. Model, eğitim
verileri ve web tasarım dosyaları bu değişiklik için düzenlenmemiştir.

Testleri proje kökünden çalıştırın:

```powershell
python -B -m unittest discover -s health_web -p "test_*.py" -q
```

## İlaç bilgisi ve sağlanan CSV

`data/medicines.csv`, kullanıcının sağladığı dosyanın değiştirilmeden alınmış yerel
kopyasıdır. 35 marka satırının tamamı `TASLAK_URUN_KT_DOGRULANMADI` durumundadır;
ürün formu, ürüne özel kaynak, yan etki ve doğrulama tarihi alanları boştur.
`medicine_catalog.py` bu dosyayı yalnız marka adlarını tanımak için kullanır.
CSV'deki kullanım, etken madde, uyarı ve not metinleri tıbbi kanıt veya uygulama
talimatı olarak işlenmez. CSV'ye `VERIFIED` yazılması da bir ürünü doğrulanmış yapmaz.

CSV'deki 18 marka, TİTCK belgelerinden kontrol edilmiş ürünlerle eşleşir; kalan
17 marka tanınır fakat doğrulanmış ürün bilgisi olmadan açıklama veya öneri verilmez.
Satır bazında eşleştirmeler ve dosyanın SHA-256 özeti `medicine_catalog_audit.json`
içindedir. Okuyucu yalnız `health_web/data/medicines.csv` yolunu kullanır;
eski `health_web/medicines.csv` kopyası korunmuştur ve okunmaz. Dosya güncellendiğinde
uygulamayı yeniden başlatın.

Gerçek CSV sütunları: `brand_name`, `product_variant`, `active_ingredient`, `usage`,
`side_effects`, `warnings`, `source_url`, `general_safety_source`, `verified_date`,
`verification_status`, `notes`. Eksik sütunlar veya bozuk satırlar kabul edilmez.
CSV'deki marka satırlarının durum ve eksik alan bilgileri API yanıtında `csv_records`
alanında yer alır. Doğrulanmış ürün yanıtı sunulursa bunun ayrıca kontrol edilmiş
TİTCK belgelerine dayandığı belirtilir; taslak CSV satırı doğrulanmış sayılmaz.

`drug_knowledge.json` toplam **24 marka ailesinden 28 ürün** içerir. Her üründe
etken maddeler, ürün gücü, farmasötik form, kullanım alanı, yan etki sıklığına uygun
özet, önemli uyarılar ve TİTCK belge kaynakları bulunur. Resmi arama tablosu ve
**56 KT/KÜB PDF belgesi 18 Ekim 2026'da** kontrol edilmiştir. Belgelerin URL'leri,
resmi tablodaki onay tarihleri, kontrol tarihleri ve SHA-256 özetleri
`drug_sources/manifest.json` dosyasında; özgün belgeler ve çıkarılmış metinler
`drug_sources/` altında saklanır. Onay tarihi ile erişim/kontrol tarihi farklıdır.
Bu bir editoryal kaynak kontrolüdür; klinisyen onayı değildir. Bilgiler her istekte
internetten yenilenmez ve tüm ilaçları kapsamaz.

Örnekler:

- `Parol nedir?` → farklı içerik/form olabileceğinden kutudaki ürün bilgisi sorulur.
- `Parol 500 mg tablet nedir?` → yalnız bu ürünün kaynaklı bilgisi gösterilir.
- `Parol Plus 250/150/50 mg tablet nedir?` → standart Parol'den farklı içerik açıklanır.
- `Parasetamol nedir?` → genel etken madde bilgisi; ürün ayrıntısı için kutu bilgisi istenir.
- `Calpol nedir?` → CSV markası tanınır; doğrulanmış ürün kaydı olmadığı belirtilir.
- `Bu ilacı kullanmalı mıyım?` → reçete, doz veya kişisel uygunluk kararı verilmez.
- `Parol 500 mg tablet ile Minoset 500 mg tablet birlikte alınır mı?` → kaynaklı parasetamol tekrarı uyarısı.

`Parol nedir?` ardından `Yan etkileri nelerdir?` sorulursa Parol bağlamı korunur;
ürün henüz net değilse tekrar form/güç istenir. `500 mg tablet` ile netleştikten
sonra aynı takip sorusu yalnız bu ürüne ait doğrulanmış bilgileri getirir.
Yeni bir marka sorulduğunda sonraki takip soruları o markaya bağlanır.

Etkileşimler yalnız `drug_interactions.json` içindeki altı belgeye dayalı kuralla
değerlendirilir. Bu kapsamlı bir etkileşim taraması değildir. Bilinen bir eşleşme
olmadığında güvenli olduğu söylenmez; doktor/eczacıya doğrulatılması istenir.
Belirsiz marka, güç veya form sessizce başka bir ürüne eşlenmez. İlaç soruları
belirti geçmişine eklenmez ve hastalık modelini çağırmaz. Ciddi reaksiyon veya
olası doz aşımı bildirimleri önce değerlendirilir ve gerektiğinde 112 yönlendirmesi
yapılır; güvenlik kuralları tüm acilleri kapsayan klinik triyaj yerine geçmez.

İlaç testleri:

```powershell
python -B -m unittest health_web.test_medicines -v
python -B -m unittest health_web.test_medicine_csv_flow -v
python -B -m unittest health_web.test_drug_conditions -v
```

[`reports/drug_test_results.txt`](reports/drug_test_results.txt) tüm web testlerinin son çalıştırma kaydını içerir. Koruma
testi model, veri ve tasarım dosyalarının başlangıç özetlerini karşılaştırır.
IDE'de kullanıcı tarafından düzenlenebilen `prototype_ml/benim_testim.py` bu
karşılaştırmada hariçtir; bu dosya servis tarafından içe aktarılmaz veya değiştirilmez.

Kaynak bakımı (web uygulamasını çalıştırmak için gerekli değildir):

```powershell
python -m pip install --target health_web/.source_tools -r health_web/requirements-sources.txt
python -B health_web/medicine_catalog.py
```

`fetch_drug_sources.py` resmi ürün arama tablosunu ve belgeleri indirir. İndirme
tek başına tıbbi doğrulama değildir. `SELECTED` kayıt konumları mevcut kaydedilmiş
tablo yanıtlarına aittir; canlı tablo yenilenirse ürün adları, form ve bileşimler
yeniden karşılaştırılmalıdır. `drug_profiles.json` özetleri ve etkileşim kuralları
yeni KT/KÜB ile incelendikten sonra `build_drug_knowledge.py` çalıştırılır ve
testler tekrarlanır. Yeni CSV satırları otomatik biçimde doğrulanmış ürüne çevrilmez.

## İlaç–hastalık soruları ve temkinli değerlendirme

`drug_conditions.py`, `Arveles panik atağa iyi gelir mi?` gibi soruları ayrı
`drug_for_condition` türüne yönlendirir. `Arveles içsem işe yarar mı?` ardından
`Panik atak için?` sorulursa ilaç adı korunur. Yalnız açıkça sorulmuş ilaç–hastalık
ilişkisi hatırlanır; model adayı kullanıcının tanısı olarak kaydedilmez. Yeni ilaç
adı eski ilaç bağlamını değiştirir, belirti ve güvenlik kayıtlarını değiştirmez.

`drug_indications.json` kayıtları, önceden kontrol edilmiş ürünlerin TİTCK
KT/KÜB bağlantılarını ve 18 Ekim 2026'da kontrol edilen NHS grip/soğuk algınlığı
sayfalarını kullanır. Arveles–panik, standart parasetamollü Parol–grip/soğuk
algınlığı ve Augmentin–grip/soğuk algınlığı ilişkileri kayıtlıdır. KÜB'de endikasyon
bulunmaması, başka bütün hastalıklarda etkisizlik sonucu çıkarmak için kullanılmaz;
kayıtlı olmayan ilişkilerde veri eksikliği belirtilir.

Arveles ve Augmentin'in genel kullanım amacı, form veya güç seçmeden kaynaklı
olarak açıklanabilir. İçeriği farklı ürün ailelerinde, belirtilen varyant kaynakta
doğrulanmamışsa ve yan etki gibi ürüne özgü sorularda açıklama istenir. Genel bilgi
kişisel reçete, uygulama yolu veya doz seçimi değildir.

`assessment_policy.py`, modelin eğitimini değiştirmeden sunumunu sınırlar.
102 modelinde kaynaklı uyumluluk katmanı kullanılır; özgül olmayan fiziksel
belirtilerden psikiyatrik tanı çıkarılmaz. Psikiyatrik adaylar da kendi kaynaklı
ayırt edici bilgileriyle değerlendirilir. En fazla üç aday, klinik tanı olmadığı
belirtilerek sunulur. Güvenle eşleşen olumlu belirti yoksa açıklama istenir.
Eski modelle yapılan regresyon testlerinde temkinli erteleme politikası korunur.
Bu politika sohbet ve eski `/api/evaluate` uç noktasında aynıdır. Bu bir klinik
tanı kuralı veya tüm belirti birleşimlerini kapsayan triyaj sistemi değildir.

İlaç konuşması sırasında bekleyen güvenlik sorusunun kimliği ve metni korunur,
`safety_pending` işareti ile yeniden gösterilir. `Bilmiyorum` yanıtı negatif
sayılmaz. Sonraki `Var`/`Yok` yanıtı ilgili güvenlik sorusuna bağlanır. Gerçek acil
bulgular ilaç ilişkisinden önce değerlendirilir.

