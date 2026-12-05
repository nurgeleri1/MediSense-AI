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

## Klasör yapısı

| Yol | İçerik |
|---|---|
| `health_web/` | Flask uygulaması, model kodu, testler |
| `health_web/templates/`, `health_web/static/` | Sayfalar, CSS ve JavaScript |
| `health_web/models_102/` | Etkin Logistic Regression modeli ve metadata |
| `health_web/data/` | Model veri seti ve ilaç verisi |
| `docs/` | API dokümantasyonu ve tasarım notları |
| `prototype_ml/` | İlk model prototipi |
