# MediSense AI — API dokümantasyonu

Bu belge `health_web/app.py` içindeki bütün route'ları anlatır: 5 HTML sayfası ve
17 JSON API endpoint'i. Status kodları ve örnek yanıtlar, uygulamanın gerçek
çalıştırılmasıyla (`auth=True`, test veritabanı yerine bellek içi depo) doğrulanmıştır.
Uzun yanıtlar `…` ile kısaltılmıştır. Örneklerdeki kimlikler, token'lar ve tarihler
temsilî değerlerdir.

Uygulama `python -B health_web/app.py` ile `http://127.0.0.1:5000` adresinde,
hesap sistemi açık (`create_app(store=..., auth=True)`, [app.py](../health_web/app.py)
dosyasının sonu) olarak çalışır.

## Genel kurallar

### Kimlik doğrulama (cookie oturumu)

- Giriş veya kayıt başarılı olunca sunucu imzalı bir oturum cookie'si verir:
  `medisense_session` (HttpOnly, SameSite=Strict; `MEDISENSE_SECURE_COOKIES=1` ise Secure).
- Oturum en çok 12 saat sürer. Ayrıca 15 dakika hareketsiz kalan oturum kapanır
  (tek ayar: `health_web/auth.py` içindeki `IDLE_TIMEOUT`). Son hareket zamanı imzalı
  cookie'de (`last_active`) tutulur ve her istekte sunucuda denetlenir; cookie saklanıp
  sonradan yeniden gönderilse bile süresi dolan oturum kabul edilmez. Sayfa, tıklama, yazma,
  kaydırma ve fare hareketini `POST /api/auth/activity` ile en çok dakikada bir bildirir;
  bu gecikme için sunucu sayfadan 75 saniye fazla bekler.
- Hareketsizlik nedeniyle kapanan oturumda API `401` yanıtına `"reason": "idle"` eklenir;
  sonraki `/login` sayfası bir kez "Oturumunuz hareketsizlik nedeniyle kapatıldı." notunu gösterir.
- Aşağıdakiler dışındaki bütün sayfa ve API'ler giriş ister:
  `/login`, `/register`, `/forgot-password`, `/reset-password`, `/api/auth/login`,
  `/api/auth/register`, `/api/auth/logout`, `/api/auth/forgot-password`,
  `/api/auth/reset-password` ve `/static/…`.
- Giriş yoksa API `401` döner, sayfalar `/login` adresine yönlendirir (`302`):

  ```json
  { "error": "Bu işlem için giriş yapmanız gerekiyor.", "login_required": true }
  ```

- Giriş kontrolü CSRF kontrolünden önce çalışır: giriş yapılmamış bir istek CSRF
  token'ı olmasa da `403` değil `401` alır.

### CSRF token

- `/api/` altındaki her **POST, PUT, PATCH ve DELETE** isteği `X-CSRF-Token` başlığı ister.
- Token'ı almanın yolları:
  - Giriş ve kayıt sayfası: HTML içindeki `<meta name="csrf-token" content="…">`.
  - `POST /api/auth/register` ve `POST /api/auth/login` yanıtındaki `csrf_token`.
  - `GET /api/bootstrap` yanıtındaki `csrf_token`.
- Token oturuma bağlıdır. Giriş, çıkış ve `DELETE /api/session` sonrasında yenilenir;
  yenisi `GET /api/bootstrap` ile alınır (arayüz yeni sohbette sayfayı yeniden yükler).
- Token eksik veya yanlışsa:

  ```json
  { "error": "Oturum süresi dolmuş olabilir. Sayfayı yenileyin.", "code": "csrf" }
  ```

  Status `403`. `code: "csrf"` alanı, arayüzün token'ı yenilemesi için konmuştur.
- İstekte `Origin` başlığı varsa sunucu adresiyle aynı olmalıdır; değilse `403`
  ve `{"error": "İstek kaynağı doğrulanamadı."}` döner.

### İstek ve yanıt biçimi

- İstek gövdeleri JSON'dır (`Content-Type: application/json`). Bir isteğin gövdesi en fazla
  24 KB olabilir; aşılırsa `413`.
- `/api/` altındaki bütün yanıtlar JSON'dır; hata mesajları Türkçedir.
- Hata yanıtı biçimi:

  ```json
  { "error": "Türkçe açıklama", "field": "hatalı alan (yalnız form hatalarında)" }
  ```

  CSRF hatasında `code`, giriş gerektiğinde `login_required` alanı eklenir.
  Sunucu tarafındaki hata ayrıntıları yanıtta gösterilmez.

### Ortak status kodları

| Kod | Anlamı |
|---|---|
| 200 | Başarılı |
| 201 | Kayıt oluşturuldu (yalnız kayıt) |
| 400 | Gövde veya alan geçersiz (`error`, çoğu durumda `field`) |
| 401 | Giriş gerekli (`login_required: true`) ya da e-posta/şifre hatalı |
| 403 | CSRF token eksik/yanlış (`code: "csrf"`), `Origin` farklı, yönetici olmayan kullanıcı `/api/admin/…` adresinde ya da devre dışı hesapla doğru şifre (`code: "account_disabled"`) |
| 404 | Kayıt veya endpoint yok; başka kullanıcının kaydı da `404` döner |
| 405 | Bu adreste bu metot yok (`Allow` başlığında izinli metotlar) |
| 409 | Mevcut durumla çakışma (aynı e-posta, devam ettirilemeyen sohbet, yöneticinin kendi durumunu değiştirmesi, son aktif yöneticiyi kapatma veya silme) |
| 413 | İstek gövdesi 24 KB'tan büyük |
| 429 | Çok fazla başarısız giriş denemesi |
| 500 | Beklenmeyen sunucu hatası |
| 503 | Veritabanına veya modele şu anda ulaşılamıyor |

Giriş gerektiren bir API'de veritabanına ulaşılamazsa giriş kontrolü `503` ve
`{"error": "Veritabanına şu anda ulaşılamıyor. Lütfen biraz sonra tekrar deneyin."}` döner.

## Endpoint listesi

| Metot | Yol | Giriş | CSRF | Kısaca |
|---|---|---|---|---|
| GET | `/` | Evet (yoksa `/login`'e yönlendirir) | Hayır | Sohbet sayfası |
| GET | `/login` | Hayır | Hayır | Giriş sayfası |
| GET | `/register` | Hayır | Hayır | Kayıt sayfası |
| GET | `/forgot-password` | Hayır | Hayır | "Şifremi unuttum" formu |
| GET | `/reset-password?token=…` | Hayır | Hayır | E-postadaki bağlantı: yeni şifre formu |
| POST | `/api/auth/register` | Hayır | Evet | Hesap oluşturur ve giriş yapar |
| POST | `/api/auth/login` | Hayır | Evet | Giriş yapar |
| POST | `/api/auth/logout` | Hayır | Evet | Çıkış yapar |
| POST | `/api/auth/forgot-password` | Hayır | Evet | Sıfırlama bağlantısı ister (hesap varlığını açığa vurmaz) |
| POST | `/api/auth/reset-password` | Hayır | Evet | Bağlantıdaki token ile yeni şifreyi kaydeder |
| POST | `/api/auth/activity` | Evet | Evet | Hareketsizlik zamanlayıcısı için hareket bildirir |
| GET | `/api/auth/me` | Evet | Hayır | Giriş yapan kullanıcı |
| DELETE | `/api/auth/me` | Evet | Evet | Şifre onayıyla hesabı, tüm sohbetleri ve mesajları siler |
| GET | `/api/bootstrap` | Evet | Hayır | Belirti sözlüğü, CSRF token, oturum durumu |
| POST | `/api/chat` | Evet | Evet | Serbest metin mesajı gönderir |
| POST | `/api/evaluate` | Evet | Evet | Seçilen belirtilerle değerlendirme |
| DELETE | `/api/session` | Evet | Evet | Yeni sohbet (güncel sohbeti kapatır) |
| GET | `/api/history` | Evet | Hayır | Kayıtlı sohbetlerin listesi |
| GET | `/api/history/<id>` | Evet | Hayır | Bir sohbetin tüm mesajları |
| PATCH | `/api/history/<id>` | Evet | Evet | Sohbet başlığını değiştirir |
| DELETE | `/api/history/<id>` | Evet | Evet | Sohbeti ve mesajlarını siler |
| POST | `/api/history/<id>/resume` | Evet | Evet | Kayıtlı sohbeti devam ettirir |
| GET | `/admin` | Yönetici | Hayır | Yönetim paneli sayfası |
| GET | `/api/admin/stats` | Yönetici | Hayır | Toplam kullanıcı, aktif kullanıcı, toplam sohbet |
| GET | `/api/admin/users` | Yönetici | Hayır | Son 50 hesap (maskeli e-posta, rol, durum, kayıt tarihi) |
| PATCH | `/api/admin/users/<id>` | Yönetici | Evet | Hesabı devre dışı bırakır / yeniden açar |

`<id>` bir UUID'dir. UUID biçiminde olmayan bir değer `404` döner.

---

## Sayfalar

### GET /

Sohbet arayüzü (`templates/index.html`). Giriş yoksa `302` ile `/login`'e yönlendirir.
Veritabanına ulaşılamazsa giriş sayfasını uyarıyla birlikte `503` ile gösterir.

### GET /login · GET /register · GET /forgot-password · GET /reset-password

Giriş, kayıt, "Şifremi unuttum" ve yeni şifre sayfaları (`templates/auth.html`). Sayfa,
CSRF token'ını `<meta name="csrf-token">` içinde taşır. Zaten giriş yapılmışsa `302`
ile `/`'e yönlendirir. Giriş formunda şifre alanının altında "Şifremi unuttum" bağlantısı
vardır. `/reset-password?token=…` e-postadaki bağlantıdır; token formda gizli alan olarak
taşınır ve kayıttaki şifre kuralları gösterilir. Hesap silindikten sonra `/login` bir kez
"Hesabınız, tüm sohbetleriniz ve mesajlarınız kalıcı olarak silindi." notunu gösterir.

---

## Hesap

### POST /api/auth/register

Hesap oluşturur, şifreyi Argon2id ile özetleyerek saklar ve oturumu açar.

İstek:

```json
{
  "name": "Ayşe Yılmaz",
  "email": "ayse@example.com",
  "password": "GuvenliSifre42",
  "password_confirm": "GuvenliSifre42",
  "consent": true,
  "consent_version": "kvkk-v0-draft"
}
```

Kurallar ([auth.py](../health_web/auth.py) `validate_registration`):
- Ad 1–100 karakter olmalı.
- E-posta geçerli olmalı, en fazla 254 karakter; büyük/küçük harf farkı gözetilmeden tekil.
- Şifre 10–128 karakter olmalı, en az bir harf ve bir rakam içermeli, `password_confirm` ile aynı olmalı.
- `consent` alanı `true` olmalı; `consent_version` güncel metnin sürümüyle aynı olmalı.
- Gövdedeki başka alanlar (ör. `role`, `is_active`) yok sayılır: her yeni hesap aktif bir `user` olur.

Yanıt `201`:

```json
{
  "user": { "id": "126a3292-…", "name": "Ayşe Yılmaz", "email": "ayse@example.com",
            "role": "user", "is_active": true },
  "csrf_token": "BhDju9vY…"
}
```

| Kod | Ne zaman |
|---|---|
| 201 | Hesap oluşturuldu, oturum açıldı |
| 400 | Alan hatası, ör. `{"field": "email", "error": "E-posta adresinizi yazın."}` |
| 403 | CSRF token eksik veya yanlış |
| 409 | `{"field": "email", "error": "Bu e-posta adresiyle kayıtlı bir hesap var. Giriş yapabilirsiniz."}` |
| 503 | Veritabanına ulaşılamıyor |

### POST /api/auth/login

İstek:

```json
{ "email": "ayse@example.com", "password": "GuvenliSifre42", "remember": true }
```

`remember` ("E-postamı hatırla") yalnızca JSON `true` ise e-posta adresi 30 gün boyunca ayrı
bir cookie'de (`medisense_email`, HttpOnly, SameSite=Strict) saklanır ve giriş formuna
doldurulur; `true` değilse bu cookie silinir. Oturum süresini değiştirmez.
Başarılı girişte oturum kimliği yenilenir.

Yanıt `200`:

```json
{
  "user": { "id": "126a3292-…", "name": "Ayşe Yılmaz", "email": "ayse@example.com",
            "role": "user", "is_active": true },
  "csrf_token": "tsm98vcs…"
}
```

| Kod | Ne zaman |
|---|---|
| 200 | Giriş yapıldı |
| 400 | E-posta veya şifre boş (`field` ile) |
| 401 | `{"error": "E-posta veya şifre hatalı."}`. Bilinmeyen e-posta ile yanlış şifre aynı yanıtı alır; devre dışı hesapta yanlış şifre de bu yanıtı alır. |
| 403 | CSRF token eksik veya yanlış; ya da hesap devre dışı ve şifre doğru: `{"error": "Hesabınız devre dışı bırakılmış.", "code": "account_disabled"}` |
| 429 | 15 dakika içinde aynı IP'den aynı e-postaya 5 veya aynı IP'den toplam 20 başarısız deneme: `{"error": "Çok fazla başarısız deneme yapıldı. Lütfen 15 dakika sonra tekrar deneyin."}` |
| 503 | Veritabanına ulaşılamıyor |

### POST /api/auth/logout

Oturumu sonlandırır ve açık sohbeti kapatır. Gövde gerekmez; sayfanın hareketsizlik
zamanlayıcısı `{"reason": "idle"}` gönderir, giriş sayfası da bu durumda hareketsizlik notunu
gösterir. Veritabanı çalışmasa da çalışır, ancak CSRF token'ı yine gereklidir.

Yanıt `200`: `{"message": "Çıkış yapıldı."}` · Hata: `403` (CSRF).

### POST /api/auth/forgot-password

Şifre sıfırlama bağlantısı ister. Hesap olsa da olmasa da **aynı yanıt** döner; böylece
hangi e-postanın kayıtlı olduğu anlaşılmaz. Hesap arama ve e-posta gönderimi yanıttan
sonra arka planda yapılır (yanıt süresi de hesabın varlığını göstermez).

İstek: `{ "email": "ayse@example.com" }`

- Hesap varsa 32 baytlık rastgele bir token üretilir. Veritabanına yalnızca SHA-256 özeti
  yazılır (`password_reset_tokens.token_hash`). Token 30 dakika geçerlidir ve bir kez
  kullanılabilir; yeni istek, aynı hesabın önceki kullanılmamış bağlantılarını geçersiz kılar.
- Bağlantı: `APP_BASE_URL/reset-password?token=…`. `APP_BASE_URL` boşsa isteğin geldiği
  adres kullanılır; yayında doldurulmalıdır.
- E-posta `.env` içindeki SMTP ayarlarıyla gönderilir (`SMTP_HOST`, `SMTP_PORT`,
  `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_SECURITY`; bkz. `.env.example`).
  **`SMTP_HOST` boşsa (geliştirme modu)** e-posta gönderilmez; bağlantı yalnızca sunucu
  terminaline yazdırılır. Bağlantı hiçbir zaman yanıtta dönmez.

Yanıt `200`:

```json
{ "message": "Bu e-posta adresiyle kayıtlı bir hesap varsa şifre sıfırlama bağlantısı gönderildi. Bağlantı 30 dakika geçerlidir ve bir kez kullanılabilir." }
```

| Kod | Ne zaman |
|---|---|
| 200 | İstek alındı (hesap olsun olmasın) |
| 400 | E-posta boş veya geçersiz biçimde (`field: "email"`) |
| 403 | CSRF token eksik veya yanlış |
| 429 | 15 dakika içinde aynı IP'den aynı e-postaya 3 veya aynı IP'den toplam 10 istek: `{"error": "Çok fazla sıfırlama isteği gönderildi. Lütfen 15 dakika sonra tekrar deneyin."}` |
| 503 | Veritabanına ulaşılamıyor |

### POST /api/auth/reset-password

E-postadaki token ile yeni şifreyi kaydeder. Şifre kayıttaki kurallara uymalıdır
(10–128 karakter, en az bir harf ve bir rakam, `password_confirm` ile aynı) ve Argon2id ile
özetlenir. Token'ın kontrolü ve "kullanıldı" işareti tek SQL güncellemesinde yapılır; aynı
bağlantı ikinci kez kullanılamaz.

İstek:

```json
{ "token": "Vb0x…(43 karakter)", "password": "YeniSifre2026", "password_confirm": "YeniSifre2026" }
```

Yanıt `200`: `{"message": "Şifreniz değiştirildi. Yeni şifrenizle giriş yapabilirsiniz."}`

| Kod | Ne zaman |
|---|---|
| 200 | Şifre değişti, token kullanılmış olarak işaretlendi |
| 400 | Şifre kurala uymuyor (`field` ile) veya `{"error": "Bu sıfırlama bağlantısı geçersiz, kullanılmış veya süresi dolmuş. Yeni bir bağlantı isteyin."}` |
| 403 | CSRF token eksik veya yanlış |
| 429 | Aynı IP'den 15 dakikada 20 geçersiz token denemesi |
| 503 | Veritabanına ulaşılamıyor |

### POST /api/auth/activity

Sayfadaki kullanıcı hareketini bildirir; oturumun son hareket zamanını yeniler. Gövde
gerekmez, CSRF token'ı gereklidir.

Yanıt `200`: `{"ok": true}` · Hata: `401` (giriş yok veya oturum hareketsizlikten kapandı), `403` (CSRF).

### GET /api/auth/me

Yanıt `200`:

```json
{ "user": { "id": "126a3292-…", "name": "Ayşe Yılmaz", "email": "ayse@example.com", "role": "user", "is_active": true } }
```

Hata: `401` (giriş yok). Hesap bu arada devre dışı bırakıldıysa oturum silinir ve
`401` yanıtına `"reason": "disabled"` eklenir (giriş gerektiren her API'de aynı).

### DELETE /api/auth/me

Hesabı siler. Şifre yeniden istenir. `users` satırı silinince sohbetler (`chat_sessions`),
mesajlar (`chat_messages`) ve sıfırlama token'ları `ON DELETE CASCADE` ile birlikte silinir.
Ardından oturum kapatılır ve "E-postamı hatırla" cookie'si silinir; arayüz giriş sayfasına döner.
CSRF token'ı gereklidir. Arayüzde: kullanıcı kutusundaki "Hesabımı sil" düğmesi; onay
penceresi neyin silineceğini yazar ve şifre ister.

İstek: `{ "password": "GuvenliSifre42" }`

Yanıt `200`:

```json
{ "message": "Hesabınız, tüm sohbetleriniz ve mesajlarınız kalıcı olarak silindi.", "redirect": "/login" }
```

| Kod | Ne zaman |
|---|---|
| 200 | Hesap ve bağlı bütün kayıtlar silindi, oturum kapandı |
| 400 | Şifre boş (`field: "password"`) |
| 401 | Giriş yok (`login_required: true`) ya da `{"field": "password", "error": "Şifre hatalı. Hesabınız silinmedi."}` (bu durumda `login_required` yoktur) |
| 403 | CSRF token eksik veya yanlış |
| 409 | `{"error": "Son aktif yönetici hesabı devre dışı bırakılamaz veya silinemez."}`; hiçbir şey silinmedi |
| 429 | Çok fazla yanlış şifre (girişle aynı sınır) |
| 503 | Veritabanına ulaşılamıyor; hesap silinmedi |

---

## Sohbet ve değerlendirme

### GET /api/bootstrap

Arayüzün açılışta istediği veriler: belirti sözlüğü, CSRF token'ı ve güncel oturum durumu.

Yanıt `200`:

```json
{
  "symptoms": [ { "id": "abdominal_cramps", "label": "Karında kramp", "category": "Diğer belirtiler" }, "… (435 öğe)" ],
  "csrf_token": "BhDju9vY…",
  "state": { "selected": [], "answers": {}, "result": null, "chat": { "messages": ["…"], "status": "…", "…": "…" } },
  "user": { "id": "…", "name": "Ayşe Yılmaz", "email": "ayse@example.com" },
  "model": "logistic_regression",
  "model_backend": "models_102",
  "model_feature_count": 263,
  "disease_profile_count": 102,
  "max_followup_questions": 5,
  "prototype": true
}
```

`state.chat` alanları: `messages`, `status`, `observations`, `assessment_complete`,
`assessment_finished`, `followup_count`, `max_followup_questions`, `active_question`,
`active_question_details`, `active_question_type`.

| Kod | Ne zaman |
|---|---|
| 200 | Başarılı |
| 401 | Giriş yok |
| 503 | Belirti sözlüğü/model dosyaları yüklenemedi |

### POST /api/chat

Serbest metin mesajı gönderir. Sunucu metni çözümler, gerekirse acil durum uyarısı verir
ya da takip sorusu sorar; konuşma hesabın geçmişine kaydedilir.

İstek:

```json
{ "message": "Üç gündür başım ağrıyor ve ateşim var" }
```

Mesaj kırpıldıktan sonra 1–2000 karakter olmalıdır.

Yanıt `200`:

```json
{
  "message": {
    "role": "assistant",
    "text": "…",
    "status": "…",
    "questions": ["…"],
    "candidates": ["…"],
    "recommendations": {"…": "…"},
    "departments": ["…"],
    "is_diagnosis": false,
    "clinical_probability": false,
    "…": "…"
  },
  "chat": { "messages": ["…"], "status": "…", "…": "…" },
  "saved": true
}
```

`message` diğer alanları: `assessment_complete`, `candidate_context_audit`,
`completion_reason`, `followup_count`, `max_followup_questions`, `model_backend`,
`narrative_candidates`, `presentation`, `result_updated`, `safety_pending`, `sections`,
`sources`.

`saved`: Mesajlar veritabanına yazıldıysa `true` olur. Yazılamadıysa `false` olur; sohbet
bozulmaz ve kayıt bir sonraki mesajda yeniden denenir.

| Kod | Ne zaman |
|---|---|
| 200 | Yanıt üretildi |
| 400 | `{"error": "Mesajınız 1–2000 karakter arasında olmalı."}` veya `{"error": "Lütfen bir mesaj yazın."}` |
| 401 / 403 | Giriş yok / CSRF |
| 413 | Gövde 24 KB'tan büyük |
| 503 | Mesaj değerlendirilemedi; önceki sohbet korunur |

### POST /api/evaluate

Belirti seçimi ve takip sorularının yanıtlarıyla Logistic Regression modelini çalıştırır.

İstek:

```json
{
  "selected": ["headache", "cough"],
  "answers": { "fever": "var" }
}
```

Kurallar:
- `selected`: en fazla 240 öğelik, belirti sözlüğündeki kimliklerden oluşan bir liste.
  Gönderilmezse oturumdaki seçim kullanılır.
- `answers`: değerleri `var`, `yok` veya `bilmiyorum` olabilir. Yalnızca sunucunun daha önce
  sorduğu belirtiler yanıtlanabilir.

Yanıt `200`:

```json
{
  "status": "possible_conditions",
  "candidates": [
    {
      "disease": "…",
      "display_name": "…",
      "matched_symptoms": [{ "id": "headache", "label": "…" }],
      "explanation": "… Bu aday kesin tanı veya klinik olasılık değildir.",
      "compatibility_status": "…",
      "sources": ["…"],
      "explicit_conflicts": []
    },
    "… (en fazla 3)"
  ],
  "questions": [
    { "id": "…", "symptom": "…", "text": "… var mı?", "label": "…", "reason": "…",
      "related_conditions": [], "answers": ["var", "yok", "bilmiyorum"] }
  ],
  "message": "…",
  "guidance": [],
  "complete": false,
  "safety_pending": false,
  "safety_unresolved": [],
  "answers": [{ "id": "fever", "label": "…", "value": "var" }],
  "clinical_probability": false,
  "unanswered_are_absent": false,
  "state": { "selected": ["…"], "answers": {}, "result": {"…": "…"}, "chat": {"…": "…"} }
}
```

| Kod | Ne zaman |
|---|---|
| 200 | Değerlendirme yapıldı |
| 400 | `{"error": "Geçerli bir JSON nesnesi gönderin."}`, `"Belirtiler geçerli bir liste olmalı."`, `"Yanıtlar var, yok veya bilmiyorum olmalı."`, `"Sözlükte bulunmayan belirti seçildi."` veya `"Yalnızca size sorulan soruları yanıtlayabilirsiniz."` |
| 401 / 403 | Giriş yok / CSRF |
| 503 | Değerlendirme şu anda kullanılamıyor |

### DELETE /api/session

Yeni sohbet başlatır: güncel sohbet kapatılır (geçmişte kalır), seçim ve yanıtlar
temizlenir. Hesap girişi korunur, ancak **CSRF token'ı yenilenir**; sonraki istekler
için `GET /api/bootstrap` ile yeni token alınmalıdır.

Yanıt `200`: `{"message": "Seçimleriniz ve yanıtlarınız temizlendi."}`

Hatalar: `401` (giriş yok), `403` (CSRF).

---

## Sohbet geçmişi

Her kullanıcı yalnızca kendi sohbetlerini görür. Sahiplik kontrolü veritabanı
sorgusunda yapılır (`WHERE id = %s AND user_id = %s`). Başka bir kullanıcının sohbeti,
var olmayan bir sohbet gibi `404` döner.

### GET /api/history

Yanıt `200`:

```json
{
  "enabled": true,
  "current_id": "784ad549-…",
  "sessions": [
    {
      "id": "784ad549-…",
      "title": "Baş ağrısı takibi",
      "status": "possible_conditions",
      "assessment_complete": true,
      "created_at": "2026-12-05T10:12:03.120000+03:00",
      "updated_at": "2026-12-05T10:14:41.877000+03:00",
      "ended_at": null,
      "user_message_count": 3
    }
  ]
}
```

`current_id`, şu an açık olan sohbetin kimliğidir. Başlığı olmayan bir sohbet için
`title` alanı `"Adsız sohbet"` döner. Otomatik başlık, ilk kullanıcı mesajının ilk 120
karakteridir.

| Kod | Ne zaman |
|---|---|
| 200 | Liste döndü |
| 401 | Giriş yok |
| 503 | `{"error": "Geçmiş sohbetler şu anda yüklenemedi."}` veya veritabanı yok |

### GET /api/history/&lt;id&gt;

Yanıt `200`:

```json
{
  "session": {
    "id": "784ad549-…",
    "title": "Baş ağrısı takibi",
    "status": "possible_conditions",
    "assessment_complete": true,
    "observations": ["…"],
    "created_at": "…",
    "updated_at": "…",
    "ended_at": null,
    "messages": [ { "role": "user", "text": "…", "status": null }, "…" ],
    "resumable": true
  }
}
```

`resumable`: Sohbet `POST …/resume` ile devam ettirilebiliyorsa `true` olur.

| Kod | Ne zaman |
|---|---|
| 200 | Sohbet döndü |
| 401 | Giriş yok |
| 404 | `{"error": "Sohbet bulunamadı."}`: kimlik yok, UUID değil veya başka kullanıcıya ait |
| 503 | Sohbet şu anda yüklenemedi |

### PATCH /api/history/&lt;id&gt;

Sohbetin başlığını değiştirir. Yalnızca başlık değişir; `updated_at` değişmez, bu yüzden
listedeki sıra korunur. Yeni başlık sonraki mesajlarda da korunur.

İstek:

```json
{ "title": "Baş ağrısı takibi" }
```

Kurallar: `title` metin olmalı, baştaki ve sondaki boşluklar kırpıldıktan sonra 1–100
karakter olmalı.

Yanıt `200` (güncellenmiş liste kaydı):

```json
{
  "session": {
    "id": "784ad549-…",
    "title": "Baş ağrısı takibi",
    "status": "possible_conditions",
    "assessment_complete": true,
    "created_at": "…",
    "updated_at": "…",
    "ended_at": null,
    "user_message_count": 3
  }
}
```

| Kod | Ne zaman |
|---|---|
| 200 | Başlık değişti |
| 400 | `{"field": "title", "error": "Geçerli bir JSON nesnesi ve \"title\" alanı gönderin."}` (gövde JSON nesnesi değil ya da `title` yok), `"Sohbet başlığı metin olmalı."` veya `"Sohbet başlığı 1–100 karakter arasında olmalı."` |
| 401 | Giriş yok |
| 403 | CSRF token eksik veya yanlış |
| 404 | `{"error": "Sohbet bulunamadı."}`: kimlik yok, UUID değil veya başka kullanıcıya ait |
| 503 | `{"error": "Sohbet adı şu anda değiştirilemedi. Lütfen tekrar deneyin."}` |

### DELETE /api/history/&lt;id&gt;

Sohbeti ve bütün mesajlarını tek bir işlemde siler (`ON DELETE CASCADE`). Silinen sohbet
açık sohbet ise arayüz boş bir sohbete döner.

Yanıt `200`:

```json
{ "deleted": true, "active_reset": true, "state": { "selected": [], "answers": {}, "result": null, "chat": {"…": "…"} } }
```

`active_reset`: Silinen sohbet o anda açık olan sohbetse `true` olur.

| Kod | Ne zaman |
|---|---|
| 200 | Silindi |
| 401 / 403 | Giriş yok / CSRF |
| 404 | `{"error": "Sohbet bulunamadı."}` (ikinci silme denemesi de `404` alır) |
| 503 | `{"error": "Sohbet şu anda silinemedi. Lütfen tekrar deneyin."}` |

### POST /api/history/&lt;id&gt;/resume

Kayıtlı bir sohbeti, konuşma bağlamıyla birlikte açık sohbet yapar. Gövde gerekmez.

Yanıt `200`: `{"state": { "selected": [], "answers": {}, "result": null, "chat": {"…": "…"} }}`

| Kod | Ne zaman |
|---|---|
| 200 | Sohbet devam ettirildi |
| 401 / 403 | Giriş yok / CSRF |
| 404 | `{"error": "Sohbet bulunamadı."}` |
| 409 | `{"error": "Bu sohbet devam ettirilemiyor; yalnızca görüntülenebilir."}` (kayıtlı bağlam eksik) |
| 503 | Sohbet şu anda yüklenemedi |

---

## Yönetim

Yalnız `role = 'admin'` olan ve aktif hesaplar içindir. Yetki her istekte sunucuda, rol
veritabanından yeniden okunarak kontrol edilir (`app.py` `require_admin()`); menü
bağlantısının gizlenmesi yalnız görünüm içindir. Kontrol `/admin`, `/admin/…` ve
`/api/admin/…` altındaki **her** adresi kapsar (tanımsız olanlar dahil):

| Durum | API (`/api/admin/…`) | Sayfa (`/admin`, `/admin/…`) |
|---|---|---|
| Giriş yok | `401` `{"error": "Bu işlem için giriş yapmanız gerekiyor.", "login_required": true}` | `302` → `/login` |
| Giriş var, yönetici değil | `403` `{"error": "Bu işlem için yönetici yetkisi gerekiyor."}` | `403` "Bu sayfaya erişim yetkiniz yok" |
| Yönetici | endpoint'in kendi yanıtı (tanımsız adres `404`) | `200` |

Hiçbir yönetim yanıtında ad, tam e-posta, sohbet başlığı, mesaj veya sağlık bilgisi yoktur.
Rol web'den değiştirilemez; ilk yönetici terminalden atanır (README, "Yönetici atama").

### GET /api/admin/stats

Yanıt `200`:

```json
{ "stats": { "total_users": 12, "active_users": 11, "total_chats": 40 } }
```

| Kod | Ne zaman |
|---|---|
| 200 | Sayılar |
| 401 / 403 | Giriş yok / yönetici değil |
| 503 | Veritabanına ulaşılamıyor |

### GET /api/admin/users

Kayıt tarihine göre en yeni 50 hesap. Arama ve sayfalama yoktur.

Yanıt `200`:

```json
{ "users": [
  { "id": "5f0c…", "email": "a***@example.com", "role": "user", "is_active": true,
    "created_at": "2026-12-10T14:02:11.120000+00:00" }
] }
```

`email` sunucuda maskelenir: ad kısmının ilk harfi + `***` + `@alan-adı`.

| Kod | Ne zaman |
|---|---|
| 200 | Liste |
| 401 / 403 | Giriş yok / yönetici değil |
| 503 | Veritabanına ulaşılamıyor |

### PATCH /api/admin/users/&lt;id&gt;

Hesabı devre dışı bırakır (`false`) veya yeniden açar (`true`). Gövdede yalnız bu alan
bulunabilir. Devre dışı hesabın sohbetleri silinmez; açık oturumu bir sonraki isteğinde
`401` (`"reason": "disabled"`) ile kapanır. Şifre sıfırlama hesabı yeniden açmaz.

İstek: `{ "is_active": false }`

Yanıt `200`:

```json
{ "user": { "id": "5f0c…", "email": "a***@example.com", "role": "user", "is_active": false,
            "created_at": "2026-12-10T14:02:11.120000+00:00" } }
```

| Kod | Ne zaman |
|---|---|
| 200 | Durum değişti |
| 400 | Gövde `{"is_active": true/false}` değil (ör. `"false"` metni, `role` gibi başka alan) |
| 401 | Giriş yok |
| 403 | Yönetici değil; ya da CSRF token eksik/yanlış (`code: "csrf"`) |
| 404 | `{"error": "Kullanıcı bulunamadı."}` (UUID değil veya hesap yok) |
| 405 | `PUT` gibi başka bir metot (geçerli CSRF ile) |
| 409 | `{"error": "Kendi hesabınızın durumunu değiştiremezsiniz."}` ya da `{"error": "Son aktif yönetici hesabı devre dışı bırakılamaz veya silinemez."}` |
| 503 | Veritabanına ulaşılamıyor |

---

## Hesapsız (test/gömülü) yapılandırma

`create_app()` fonksiyonu `auth=False` ile çağrılırsa (yalnızca testlerde kullanılır)
giriş sayfaları ve `/api/auth/*` tanımlanmaz. Geçmiş bu durumda tarayıcı cookie'sine
bağlıdır; yalnızca `GET /api/history` ve `GET /api/history/<id>` vardır. Silme, yeniden
adlandırma ve devam ettirme yalnızca hesap modunda vardır. Gerçek uygulama her zaman
hesap modunda çalışır.

## Örnek: başlığı değiştirme (curl)

Tarayıcı dışından denemek için oturum cookie'si ve CSRF token birlikte gönderilmelidir:

```bash
# 1) Giriş sayfasından oturum cookie'si ve CSRF token'ı al
curl -c jar.txt -s http://127.0.0.1:5000/login | grep -o 'name="csrf-token" content="[^"]*"'
# 2) Giriş yap (TOKEN yerine 1. adımdaki değeri yaz); yanıttaki yeni csrf_token'ı kullan
curl -b jar.txt -c jar.txt -H "Content-Type: application/json" -H "X-CSRF-Token: TOKEN" \
     -d '{"email":"ayse@example.com","password":"GuvenliSifre42"}' http://127.0.0.1:5000/api/auth/login
# 3) Başlığı değiştir
curl -b jar.txt -X PATCH -H "Content-Type: application/json" -H "X-CSRF-Token: YENI_TOKEN" \
     -d '{"title":"Baş ağrısı takibi"}' http://127.0.0.1:5000/api/history/<id>
```
