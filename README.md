# MediSense AI

Türkçe sağlık bilgilendirme sohbeti. Kullanıcı belirtilerini serbest metinle yazar;
uygulama takip soruları sorar, acil durum işaretlerinde 112'ye yönlendirir ve 102
hastalıklı bir Logistic Regression modeliyle olası durumları kaynaklarıyla birlikte
gösterir. **Tanı koymaz ve hekim muayenesinin yerini tutmaz.**

## Belgeler

- [API dokümantasyonu](docs/API.md): bütün endpoint'ler, kimlik doğrulama, CSRF,
  hata biçimi ve status kodları
- [Uygulama ayrıntıları](health_web/README.md): sohbet akışı, sohbet geçmişi, ilaç
  bilgisi ve testler

## Kullanılan teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python, Flask |
| Veritabanı | PostgreSQL (`psycopg2`) |
| Model | scikit-learn Logistic Regression (`health_web/models_102/`) |
| Kimlik doğrulama | Cookie oturumu, Argon2id şifre özeti (`argon2-cffi`), CSRF token |
| Frontend | HTML, CSS ve JavaScript; hazır şablon veya framework yok |

## Kurulum

Geliştirme Python 3.13 ile yapıldı.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r health_web/requirements.txt
```

PostgreSQL'de veritabanını oluşturun (`CREATE DATABASE medisense;`), ardından
`.env.example` dosyasını `.env` olarak kopyalayıp `DATABASE_URL` ve `SECRET_KEY`
değerlerini doldurun. Tabloları oluşturmak ve bağlantıyı denemek için:

```powershell
python -B health_web/db.py
```

## Çalıştırma

```powershell
python -B health_web/app.py
```

Tarayıcıda **http://127.0.0.1:5000** adresini açın, kayıt olun ve sohbete başlayın.

## Testler

```powershell
python -B -m unittest discover -s health_web -p "test_*.py" -v
```

Testler gerçek veritabanına bağlanmaz; bellek içi bir depo kullanır.

## Model değerlendirmesi

```powershell
python -m health_web.model_eval          # yaklaşık 2-3 dakika
python -m health_web.model_eval --no-cv  # 5 katlı çapraz doğrulama olmadan, daha hızlı
```

Betik uygulamanın kullandığı modeli (`health_web/models_102/logistic_regression.joblib`)
değiştirmeden ölçer. Test seti, eğitim betiği `train_medisense_102.py` ile aynı fonksiyon
ve aynı seed (42) kullanılarak yeniden kurulur; yani eğitimde ayrılan test setinin aynısıdır.
Sonuçlar `reports/model_eval_YYYY-MM-DD.md` dosyasına, karışıklık matrisleri aynı klasöre
PNG olarak yazılır.

Raporu okurken:

- **Doğruluk / makro F1 / ağırlıklı F1:** ayrılmış test setinde. Makro F1 her hastalığa
  eşit ağırlık verir; küçük sınıflardaki zayıflığı daha iyi gösterir.
- **İlk 3 doğruluğu:** doğru hastalık modelin ilk üç adayı arasında mı? Uygulama en fazla
  üç aday gösterdiği için bu ölçüt arayüze en yakın olanıdır.
- **Taban çizgisi:** her zaman en sık sınıfı söyleyen model. Model bunu ne kadar aşıyorsa
  o kadar şey öğrenmiştir.
- **5 katlı çapraz doğrulama:** aynı ayarlarla 5 yeni model eğitilir; düşük standart sapma
  sonucun tek bir bölmeye bağlı olmadığını gösterir.
- **Az belirtiyle test:** her test örneğinde yalnız 2, 3 veya 4 belirti bırakılır.
  Kullanıcılar sohbette genelde az belirti yazdığı için bu satırlar gerçek kullanıma daha yakındır.
- **En kötü 15 hastalık ve karıştırılan çiftler:** modelin hangi hastalıkları ayıramadığını
  gösterir (örneğin böbrek taşı ve böbrek enfeksiyonu).
- **Sınırlamalar:** veri sentetiktir. Yüksek test doğruluğu gerçek hastalardaki başarıyı
  göstermez; bu bir klinik doğrulama değildir.

## Klasör yapısı

| Yol | İçerik |
|---|---|
| `health_web/` | Flask uygulaması, model kodu, testler |
| `health_web/templates/`, `health_web/static/` | Sayfalar, CSS ve JavaScript |
| `health_web/models_102/` | Etkin Logistic Regression modeli ve metadata |
| `health_web/data/` | Model veri seti ve ilaç verisi |
| `docs/` | API dokümantasyonu ve tasarım notları |
| `prototype_ml/` | İlk model prototipi |
