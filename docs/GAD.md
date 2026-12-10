# MediSense AI – Gereksinim Analizi Dokümanı (GAD)

| | |
|---|---|
| Proje | MediSense AI – Yapay Zeka Destekli Sağlık Asistanı |
| Belge sürümü | 1.1 (taslak) – yönetici rolü eklendi |
| Tarih | 2026-12-10 |
| Not | Bu belge, kodlama büyük ölçüde tamamlandıktan sonra mevcut uygulama incelenerek hazırlanmıştır. Durum sütunları 2026-12-10'daki koda ve aynı gün çalıştırılan test sonuçlarına dayanır (1009 test: 961 geçti, 46 başarısız, 2 hata). Yönetici rolü eklendikten sonra aynı gün: 1038 test, 990 geçti, 46 başarısız, 2 hata; başarısızlar öncekiyle aynı 37 test, yeni kırılan yok. |

---

## 1. Amaç ve çözülen sorun

**Sorun:** Belirtisi olan bir kişi çoğu zaman şunu bilemez: Durumum acil mi? Hangi bölüme
gitmeliyim? İnternette aranan bilgiler dağınıktır, kaynağı belirsizdir ve kişiyi ya gereksiz
yere korkutur ya da acil bir durumu küçümsetir.

**Amaç:** Belirtilerini Türkçe ve günlük dille yazan kişiye:
1. belirtileriyle uyumlu **olası hastalıkları** (en çok 3, kaynaklarıyla) göstermek,
2. **aciliyet düzeyini** söylemek (112 / bugün doktor / randevu / evde izlem),
3. **başvurabileceği bölümü** önermek.

Uygulama **kesin teşhis koymaz, doktorun yerine geçmez.** Bu cümle hem arayüzde hem sonuç
metinlerinde tekrarlanır.

## 2. Hedef kullanıcılar

| Grup | Beklentisi |
|---|---|
| Belirtisi olan, Türkçe konuşan kişiler | "Ne olabilir, ne kadar acil, nereye gitmeliyim?" sorularına hızlı, anlaşılır yanıt |
| Bir yakını adına bilgi arayan kişiler | Aynı akış; ancak uygulama yazılanı yazan kişinin belirtisi olarak değerlendirir |

Kullanıcıdan tıbbi bilgi beklenmez; yazım hataları ve günlük ifadeler ("kafam zonkluyor") desteklenir.

## 3. Kapsam ve kapsam dışı

**Kapsam içi**
- Hesap: kayıt (KVKK açık rıza ile), giriş/çıkış, şifre sıfırlama, hesap silme.
- Sohbet: serbest metinle belirti yazma, takip soruları, acil durum tespiti, olası durumlar, aciliyet, bölüm önerisi, evde bakım önerileri.
- Ek bilgi: kayıtlı ilaçlar için TİTCK prospektüs bilgisi, bilinen hastalıklar için kısa açıklama.
- Sohbet geçmişi: listeleme, arama, görüntüleme, yeniden adlandırma, silme, kaldığı yerden devam.

**Kapsam dışı**
- Teşhis, tedavi, ilaç dozu önerme veya reçete.
- Görüntü, tahlil sonucu, ses girdisi değerlendirme.
- Doktorla görüşme, randevu alma (yalnız MHRS'ye yönlendirme bağlantısı ve bölüm adının kopyalanması var).
- İngilizce arayüz (dil seçici gizli, `auth.py:49`).
- Çocuklara özel değerlendirme (yaş kuralı yok).
- 102 hastalık dışındaki hastalıkları adlandırma.

## 4. Kullanıcı rolleri ve yetki tablosu

| Rol | Tanım | Durum |
|---|---|---|
| Ziyaretçi | Giriş yapmamış kişi. Yalnız `PUBLIC_PATHS` adreslerine erişir (`app.py:42-44`). | Kodda var |
| Kullanıcı | Kayıtlı ve giriş yapmış kişi. Yalnız kendi verisine erişir (her sorguda `user_id` filtresi, `db.py`). | Kodda var |
| Yönetici | Genel sayıları ve son 50 hesabı (maskeli e-posta, rol, durum, kayıt tarihi) görür, hesabı devre dışı bırakır ve yeniden açar, **sohbet içeriklerini ve sağlık bilgilerini göremez.** Yalnız terminal komutuyla atanır (`python -B health_web/db.py --make-admin <e-posta>`). | Kodda var (`users.role`, `app.py` `require_admin()`) |

| İşlem | Ziyaretçi | Kullanıcı | Yönetici |
|---|---|---|---|
| Giriş, kayıt, şifre sıfırlama sayfaları ve API'leri | ✔ | – (girişliyse ana sayfaya yönlenir) | – |
| Sohbet etme, belirti değerlendirme | ✘ (401 / giriş sayfası) | ✔ | ✔ (kullanıcı olarak) |
| Kendi geçmişini görme, adlandırma, silme, devam ettirme | ✘ | ✔ | ✔ (yalnız kendi) |
| Başka kullanıcının sohbetini görme | ✘ | ✘ (404) | ✘ |
| Kendi hesabını silme | ✘ | ✔ (şifre onayıyla) | ✔ |
| Yönetim paneli: sayılar ve maskeli kullanıcı listesi | ✘ (401 / giriş sayfası) | ✘ (403) | ✔ |
| Bir hesabı devre dışı bırakma / yeniden açma | ✘ (401) | ✘ (403) | ✔ (kendi hesabı ve son aktif yönetici hariç: 409) |
| Kendini veya başkasını yönetici yapma | ✘ | ✘ | ✘ (yalnız terminal komutu) |

## 5. Fonksiyonel gereksinimler

**Hesap**
- **FR-01** Ziyaretçi ad, e-posta, şifre ve KVKK açık rızası ile kayıt olabilmelidir. Şifre en az 10 karakter, harf ve rakam içermelidir.
- **FR-02** Kullanıcı e-posta ve şifreyle giriş yapabilmeli, çıkış yapabilmelidir.
- **FR-03** Kullanıcı şifresini e-posta ile gönderilen, 30 dakika geçerli, tek kullanımlık bağlantıyla sıfırlayabilmelidir.
- **FR-04** Oturum en çok 12 saat sürmeli, 15 dakika hareketsizlikte uyarı verip kapanmalıdır.
- **FR-05** Kullanıcı, şifresini yeniden girerek hesabını ve tüm sohbetlerini kalıcı olarak silebilmelidir.

**Değerlendirme**
- **FR-06** Sistem serbest Türkçe metinden belirtileri, olumsuzlukları ("ateşim yok") ve süreyi çıkarabilmelidir.
- **FR-07** Sistem acil belirtileri (inme, göğüs sıkışması, ağır nefes darlığı vb.) modelden önce tanıyıp 112'ye yönlendirmelidir.
- **FR-08** Belirsiz durumlarda sistem önce güvenlik soruları sormalıdır (ör. ateşle birlikte ense sertliği var mı?).
- **FR-09** Sistem en çok 5 takip sorusu sormalı, aynı soruyu tekrarlamamalıdır; cevaplar evet / hayır / bilmiyorum olarak ayrı tutulmalıdır.
- **FR-10** Sistem en çok 3 olası hastalığı, eşleşen belirtiler ve kaynaklarla, yüzde vermeden göstermelidir.
- **FR-11** Bilgi yetersizse sistem hastalık adı vermemeli, bunu açıkça söylemelidir.
- **FR-12** Her sonuçta aciliyet düzeyi gösterilmelidir: 112, bugün doktor, bugün/yarın doktor, doktor randevusu, evde izlem.
- **FR-13** Sistem başvurulabilecek bölümü önermeli; doktor düzeyinde MHRS bağlantısı göstermelidir.
- **FR-14** Sistem kaynaklı evde bakım ve "doktora başvurun" önerileri vermelidir.
- **FR-15** Kendine zarar verme ifadelerinde sistem hastalık sorusu sormadan kriz mesajı ve 112 göstermelidir.
- **FR-16** Sağlık dışı sorulara kapsam dışı yanıt verilmeli; genel sağlık sorularında bilgi uydurulmamalıdır.
- **FR-17** Kayıtlı bir ilaç sorulduğunda prospektüs kaynaklı bilgi verilmeli; ürün belirsizse ürün/form sorulmalıdır.

**Sohbet geçmişi**
- **FR-18** Her sohbet otomatik olarak kullanıcının hesabına kaydedilmelidir; kayıt başarısızsa kullanıcı uyarılmalıdır.
- **FR-19** Kullanıcı sohbetlerini listeleyip başlıkta arayabilmelidir.
- **FR-20** Kullanıcı eski bir sohbetin tüm mesajlarını görebilmelidir.
- **FR-21** Kullanıcı sohbetin adını değiştirebilmelidir (1–100 karakter).
- **FR-22** Kullanıcı bir sohbeti silebilmelidir.
- **FR-23** Kullanıcı eski bir sohbete kaldığı yerden devam edebilmelidir.
- **FR-24** Kullanıcı yeni sohbet başlatabilmelidir.

**Yönetim**
- **FR-25** Yönetici toplam kullanıcı, aktif kullanıcı ve toplam sohbet sayısını; son 50 hesabın maskeli e-postasını (`n***@example.com`), rolünü, durumunu ve kayıt tarihini görebilmelidir. Ad ve tam e-posta gösterilmez.
- **FR-26** Yönetici onay penceresinden sonra bir hesabı devre dışı bırakabilmeli ve yeniden açabilmelidir. Devre dışı hesap giriş yapamaz (doğru şifrede 403), açık oturumu bir sonraki istekte düşer, şifre sıfırlama hesabı açmaz. Yönetici kendi hesabını ve son aktif yöneticiyi devre dışı bırakamaz; son aktif yönetici hesabını da silemez (409).
- **FR-27** Yönetici hiçbir endpoint'ten sohbet içeriğine veya sağlık bilgisine erişememelidir. Kimse kayıt formundan veya API'den kendini yönetici yapamaz; ilk yönetici terminal komutuyla atanır.

## 6. Fonksiyonel olmayan gereksinimler

| No | Alan | Gereksinim |
|---|---|---|
| NFR-01 | Güvenlik | Şifreler Argon2id özetiyle saklanmalı, düz metin hiçbir yere yazılmamalı. |
| NFR-02 | Güvenlik | Değiştiren her API isteğinde CSRF anahtarı istenmeli; çerezler HttpOnly ve SameSite=Strict olmalı; CSP uygulanmalı. |
| NFR-03 | Güvenlik | Tüm SQL sorguları parametreli olmalı. |
| NFR-04 | Güvenlik | Başarısız girişler sınırlanmalı (15 dakikada hesap başına 5, IP başına 20). |
| NFR-05 | Gizlilik | Kullanıcı başka birinin sohbetinin varlığını bile öğrenememeli (404). Giriş hatası, e-postanın kayıtlı olup olmadığını belli etmemeli. |
| NFR-06 | Gizlilik (KVKK) | Kayıtta açık rıza ve metin sürümü saklanmalı; hesap silinince tüm sohbetler silinmeli. |
| NFR-07 | Güvenilirlik | Veritabanı yoksa giriş asla atlanmamalı (503); sohbet sürmeli, kayıt sonra yeniden denenmeli. |
| NFR-08 | Kullanılabilirlik | Tüm mesajlar Türkçe ve sade olmalı; telefon ekranında kullanılabilmeli; koyu tema ve ekran okuyucu etiketleri olmalı. |
| NFR-09 | Şeffaflık | Her olası durum ve öneri kaynak bağlantısıyla gösterilmeli; model yüzdesi gösterilmemeli. |
| NFR-10 | Doğrulama | Girdiler sunucuda doğrulanmalı (mesaj 1–2000 karakter, istek en çok 24 KB). |
| NFR-11 | Dağıtım | Canlı ortamda HTTPS ve Secure çerez kullanılmalı. |

## 7. Kısıtlar, riskler ve önlemler

**Kısıtlar**
- Teknoloji: Python 3.13, Flask, PostgreSQL, scikit-learn; frontend hazır şablonsuz HTML/CSS/JS (ders kuralı).
- Model 102 hastalık ve 263 belirtiyle sınırlı; **sentetik veriyle** eğitilmiştir.
- Tıbbi kaynakların çoğu NHS (Birleşik Krallık); aciliyet düzeyleri Türkiye'ye çevrilmiştir (`docs/aciliyet-duzeyleri.md`).
- Sohbet durumu sunucu belleğinde tutulur; uygulama tek süreçte çalışacak şekilde tasarlanmıştır.
- Sağlık verisi KVKK'ya göre özel nitelikli kişisel veridir.

| Risk | Etkisi | Önlem (kodda) | Kalan durum |
|---|---|---|---|
| Acil bir durumun kaçırılması | Çok yüksek | Model öncesi kural tabanlı kırmızı bayraklar, güvenlik soruları, her sonuçta 112 notu | Kurallar yalnız tanımlı ifadeleri yakalar |
| Kullanıcının sonucu teşhis sanması | Yüksek | Yüzde gösterilmez, "kesin tanı değildir" metni, yetersiz bilgide ad verilmez | – |
| Model başarısının abartılması | Orta | Rapor sentetik veri uyarısı içerir; 2 belirtiyle doğruluk %53 olarak belgelenmiştir | Gerçek hastada doğrulama yok |
| Sağlık verisinin sızması | Yüksek | Argon2id, sahiplik kontrolü, rol kontrolü (yönetici sohbet göremez), CSRF, CSP, parametreli SQL | HTTPS yok, KVKK metni yer tutucu |
| Kaba kuvvetle şifre deneme | Orta | Deneme sınırlama | Sınırlama süreç belleğinde; sunucu yeniden başlarsa sıfırlanır |
| Yanlış ilaç bilgisi | Yüksek | Yalnız TİTCK prospektüsü, belirsiz üründe ürün/form sorusu | İlgili testlerin bir kısmı başarısız (FR-17) |
| Günlük dilin anlaşılamaması | Orta | Günlük ifade katmanları, "anlayamadım" netleştirmesi | Senaryo raporunda 102 günlük ilk mesajın 6'sında hiç belirti tanınmadı |

## 8. Kullanım senaryoları

**S1 – Temel akış**
1. Kullanıcı giriş yapar, "Boğazım ağrıyor, ateşim var, çok halsizim" yazar.
2. Sistem belirtileri çıkarır ve ateş için güvenlik sorusu sorar (ense sertliği, solmayan döküntü…).
3. Kullanıcı "Hayır" der; sistem ayırt edici takip sorularını sorar (en çok 5).
4. Sistem sonucu gösterir: aciliyet satırı, en çok 3 olası durum ve kaynakları, evde bakım ve doktor önerileri, önerilen bölüm, MHRS bağlantısı.
5. Sohbet otomatik kaydedilir; kullanıcı daha sonra sol menüden açabilir, adını değiştirebilir, silebilir.

**S2 – Acil durum**
1. Kullanıcı "Göğsümde sıkışma var, terliyorum" yazar.
2. Kırmızı bayrak kuralı modelden önce çalışır; model çağrılmaz.
3. Sistem "112'yi arayın, sohbetin sonucunu beklemeyin" der; hastalık adı ve takip sorusu verilmez; özet panelinde "Acil değerlendirme" görünür.

**S3 – Yetersiz bilgi**
1. Kullanıcı yalnız "Başım dönüyor" yazar.
2. Sistem önce baş dönmesi güvenlik sorusunu sorar, sonra belirtiyi netleştirmeye çalışır.
3. Tek ve özgül olmayan belirtiyle hastalık adı verilmez; sistem bunu açıkça söyler, güvenli davranış önerileri verir ve ayırt edici sorularla yeni belirti ister.
4. Metin hiç anlaşılmazsa sistem "anlayamadım" der ve örnek ifade önerir.

## 9. İzlenebilirlik tablosu

Test durumu 2026-12-10 çalıştırmasına göredir. "Geçti" = ilgili testler başarılı.

| No | Dosya / fonksiyon | Test | Durum |
|---|---|---|---|
| FR-01 | `app.py` `register()`; `auth.py` `validate_registration()` | `test_auth.py` (doğrulama, rıza, aynı e-posta) – geçti | Kısmen (KVKK metni yer tutucu) |
| FR-02 | `app.py` `login()`, `logout()`, `start_login()` | `test_auth.py` – geçti | Karşılandı |
| FR-03 | `app.py` `forgot_password()`, `reset_password()`; `db.py` `reset_password()`; `mailer.py` | `test_account_recovery.py` – geçti (gerçek SMTP gönderimi elle denenmeli) | Karşılandı |
| FR-04 | `auth.py` `session_expired()`, `idle_expired()`; `app.py` `current_user()` | `test_idle_logout.py`, `test_auth.py` – geçti | Karşılandı |
| FR-05 | `app.py` `delete_account()`; `db.py` `delete_user()` | `test_account_recovery.py` – geçti | Karşılandı |
| FR-06 | `turkish_nlp.py` `extract()`, `colloquial.py`, `site_verbs.py` | `test_colloquial.py`, `test_site_verbs.py`, `test_daily_language.py` – geçti; `test_chat.py` 1 test başarısız | Kısmen |
| FR-07 | `red_flags.py` `scan()`; `web_safety.py` `emergency()`; `model_102.py` `safety()` | `test_red_flags.py` – **test başarısız** (siyah dışkı, 4 alt test) | Kısmen |
| FR-08 | `red_flags.py`, `dizziness_safety.py` | `test_safety_clarification.py`, `test_breathing_safety.py` – geçti | Karşılandı |
| FR-09 | `conversation.py` `respond()`; `followup_answers.py` | `test_backend_102.py`, `test_chat.py` – **test başarısız** (5 soru, tekrar) | Kısmen |
| FR-10 | `model_102.py` `suggest()`; `app.py` `evaluate()` | `test_app.py` (en çok 3 aday, yüzde yok) – geçti | Karşılandı |
| FR-11 | `assessment_policy.py` `insufficient_evidence()`, `cautious_result()` | `test_insufficient_evidence.py`, `test_insufficient_candidates.py` – geçti | Karşılandı |
| FR-12 | `final_assessment.py` `urgency()`; `doctor_assessment.py`; `app.js` `renderTriage()` | `test_result_screen.py` – geçti | Karşılandı |
| FR-13 | `department_guidance.py` `guidance()`; `app.js` `renderMhrs()` | `test_insufficient_evidence.py` – geçti; `test_stable_regressions.py` 1 test **başarısız** | Kısmen |
| FR-14 | `health_recommendations.py`; `medical_information.py` `guidance()` | `test_health_recommendations.py` – **test başarısız** (1 hata, 1 başarısız) | Kısmen |
| FR-15 | `red_flags.py` `CRISIS_TEXT`; `conversation.py` `_respond()` içindeki `crisis_reply` | `test_red_flags.py`, `test_everyday_gaps.py` (kriz testleri) – geçti | Karşılandı |
| FR-16 | `health_scope.py` `route()` | `test_health_scope.py` – **test başarısız** (8 alt test, beklenen metin) | Kısmen |
| FR-17 | `medicines.py` `mentions()`, `resolve()`, `information()` | `test_medicines.py`, `test_medicine_csv_flow.py` – **test başarısız** (belirsiz marka netleştirmesi) | Kısmen |
| FR-18 | `app.py` `persist_chat()`; `db.py` `save_turn()` | `test_auth.py` (geçici hata, sahiplik) – geçti; gerçek PostgreSQL ile test yok | Karşılandı |
| FR-19 | `app.py` `history_list()`; `app.js` `applyHistoryFilter()` | Listeleme `test_auth.py` – geçti; arama için test yok | Karşılandı |
| FR-20 | `app.py` `history_detail()` | `test_auth.py` – geçti | Karşılandı |
| FR-21 | `app.py` `history_rename()`; `db.py` `rename_user_session()` | `test_auth.py` – geçti | Karşılandı |
| FR-22 | `app.py` `history_delete()`; `db.py` `delete_user_session()` | `test_auth.py` – geçti | Karşılandı |
| FR-23 | `app.py` `history_resume()`, `restore_chat()` | `test_auth.py` – geçti | Karşılandı |
| FR-24 | `app.py` `reset()` (`DELETE /api/session`) | `test_auth.py` – geçti | Karşılandı |
| FR-25 | `app.py` `admin_stats()`, `admin_users()`; `db.py` `admin_stats()`, `admin_list_users()`; `auth.py` `mask_email()` | `test_admin.py` `ListingTests` – geçti | Karşılandı |
| FR-26 | `app.py` `admin_set_active()`, `current_user()`, `login()`; `db.py` `set_user_active()`, `_guard_last_admin()` | `test_admin.py` `StatusTests`, `LastAdminDeletionTests`, `AdminSqlTests` – geçti | Karşılandı |
| FR-27 | `app.py` `require_admin()`, `admin_user()`; `db.py` `make_admin()` | `test_admin.py` `AccessTests`, `NoSelfPromotionTests`, `NoHealthDataTests` – geçti | Karşılandı |
| NFR-01 | `auth.py` `hash_password()`, `verify_password()` | `test_auth.py` – geçti | Karşılandı |
| NFR-02 | `app.py` `protect()`, `headers()`, `create_app()` | `test_auth.py` (CSRF) – geçti | Karşılandı |
| NFR-03 | `db.py` (tüm sorgular) | `test_account_recovery.py` (parametre kontrolü) – geçti | Karşılandı |
| NFR-04 | `auth.py` `LoginThrottle` | `test_auth.py` – geçti | Karşılandı |
| NFR-05 | `db.py` `_get()`; `app.py` `login()`, `forgot_password()` | `test_auth.py`, `test_account_recovery.py` – geçti | Karşılandı |
| NFR-06 | `db.py` `create_user()`, şema (CASCADE) | `test_auth.py`, `test_account_recovery.py` – geçti | Kısmen (KVKK metni yer tutucu) |
| NFR-07 | `app.py` `DatabaseUnavailable`, `persist_chat()` | `test_auth.py` – geçti | Karşılandı |
| NFR-08 | `style.css` medya sorguları, `templates/*.html` | test yok (elle kontrol) | Kısmen |
| NFR-09 | `model_102.py`, `source_links.py` | `test_app.py` – geçti; `test_symptom_compatibility.py` – 1 test başarısız (aday sırası) | Kısmen |
| NFR-10 | `app.py` `chat()`, `MAX_CONTENT_LENGTH` | `test_auth.py`, `test_app.py` – geçti | Karşılandı |
| NFR-11 | `app.py` `SESSION_COOKIE_SECURE` (ortam değişkeni) | test yok | Kısmen (canlı ortam yok) |

**Özet:** 27 fonksiyonel gereksinimden 19'u karşılandı, 8'i kısmen karşılandı.
11 fonksiyonel olmayan gereksinimden 7'si karşılandı, 4'ü kısmen karşılandı.
