# MediSense AI

Türkçe sağlık bilgilendirme sohbeti. Kullanıcı belirtilerini serbest metinle yazar;
uygulama takip soruları sorar, acil durum işaretlerinde 112'ye yönlendirir ve 102
hastalıklı bir Logistic Regression modeliyle olası durumları kaynaklarıyla birlikte
gösterir. **Tanı koymaz ve hekim muayenesinin yerini tutmaz.**

## Belgeler

- [Gereksinim analizi (GAD)](docs/GAD.md): amaç, roller, gereksinimler ve izlenebilirlik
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

Bu komut ve uygulamanın açılışı eksik tablo/sütunları ekler (`CREATE … IF NOT EXISTS`,
`ADD COLUMN IF NOT EXISTS`); var olan kullanıcılar ve sohbetler silinmez.

### Veritabanı yedeği

Şema değişikliği olan bir sürümü gerçek veritabanında ilk kez çalıştırmadan önce yedek alın
(kullanıcı adı ve veritabanı adı `.env` içindeki `DATABASE_URL`'dekilerdir; şifre sorulur):

```powershell
pg_dump -h localhost -U KULLANICI -d medisense -F c -f medisense_yedek.dump
# geri yükleme (gerekirse):
pg_restore -h localhost -U KULLANICI -d medisense --clean --if-exists medisense_yedek.dump
```

## Yönetici

Uygulamada iki rol vardır: `user` (her yeni hesap) ve `admin`. Kayıt formundan veya
API'den kimse kendini yönetici yapamaz. İlk yönetici, **önce web'den normal kayıt olunan**
ve aktif olan bir hesabın terminalden yetkilendirilmesiyle atanır (şifre sorulmaz, kodda
şifre yoktur):

```powershell
python -B health_web/db.py --make-admin yonetici@ornek.com
```

Devre dışı bir hesap yönetici yapılamaz. Yönetici, kenar menüdeki **Yönetim paneli**
bağlantısından (`/admin`) toplam/aktif kullanıcı ve toplam sohbet sayısını, son 50 hesabı
(maskeli e-posta, rol, durum, kayıt tarihi) görür ve onay penceresiyle bir hesabı devre dışı
bırakıp yeniden açabilir. Sohbet içeriklerini ve sağlık bilgilerini göremez. Kendi hesabını
ve son aktif yöneticiyi devre dışı bırakamaz; son aktif yönetici hesabını silemez.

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
| `docs/` | Gereksinim analizi, API dokümantasyonu ve tasarım notları |
| `prototype_ml/` | İlk model prototipi |
