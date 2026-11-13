# Takip sorusu ve maruziyet güvenliği

30 Ekim 2026. Test veya model çıkarımı çalıştırılmadı. İnceleme kod ve mevcut hastalık kayıtları üzerinden yapıldı.

## Neden

Birleşik sorunun kaynağı `conditions_102.json` içindeki `noninfectious gastroenteritis` kaydının `noninfectious_exposure` ayırıcısıdır. Önceki değişiklikte `useful_questions()` yakın ilk üç değerlendirmede eksik zorunlu ayırıcı soruları geri getiriyordu. Olası evet yanıtı enfeksiyon dışı gastroenteriti destekli durumlara ekleyebildiğinden ilk üç değerlendirme imzası değişiyor ve soru yararlı kabul ediliyordu. Bu, tek bir hastalığın ayırt edildiği anlamına gelmiyordu.

Soru metni ilaç kullanımı ve kimyasal maruziyetini birleştiriyordu. Evet yanıtı doğrudan hastalık bağlamı olarak kaydediliyor; kimyasal zehirlenme olasılığı için ayrı bir güvenlik geçişi bulunmuyordu. Veri ilişkisinin ve değerlendirme değişikliğinin bulunması, sorunun güvenli ve bağlama uygun olduğunu tek başına kanıtlamıyordu.

## Değişiklikler

- `response_presentation.py`: Birleşik `noninfectious_exposure` normal hastalık ayırıcılarından çıkarıldı. Kalan sorular mevcut kayıtlı ayırıcı ilişki, bilinen yanıtları eleme ve var/yok yanıtının değerlendirmeyi değiştirmesi kontrollerini korur. Yararlı sorular arasında en yakın mevcut durumla doğrudan ilişkili olanlar önceliklidir.
- `followup_prompts.py`: Eski birleşik metin kaldırıldı; eski token için yedek metin yalnız yeni ilaç kullanımını sorar. Normal akışta bu token zaten seçilmez. İlaç kullanımı kimyasal zehirlenme olarak değerlendirilmez.
- `exposure_safety.py`: Açık kişisel kimyasal temas/yutma/soluma ve zehirlenme şüphesi için ayrı güvenlik akışı eklendi. Açıklanmamış kimyasal ifadesi veya eski birleşik soruya evet/belirsiz yanıtı, kimyasal temasını ayrıca sorar. Kimyasal temasına evet veya açık zararlı madde olayı acil yönlendirmeye geçer. Maddenin adı, zaman ve temas yolu sağlık ekibine bildirilmek üzere sorulur; yardım bu bilgiler beklenerek geciktirilmez. Akış belirsiz kaldığında rutin bakım ve poliklinik sonucu üretilmez. Güvenlik durumu takip eden turlarda korunur. Olumsuz kısa yanıt ve açık kimyasal maruziyet reddi netleştirme durumunu kapatır; sıradan hastalık değerlendirmesine dönülür. Acil olarak işaretlenmiş maruziyet sohbetle güvenli ilan edilmez.
- `conversation.py`: Mevcut ilaç acil kontrolünün ardından, rutin ilaç/bilgilendirme ve sonuç oluşturma akışından önce maruziyet güvenlik geçişi çağrılır. Daha önce belirlenmiş başka acil durumlar önceliklerini korur. Yeni belirtiler kaydedilir; kimyasal güvenlik yanıtı model özelliği olarak eklenmez. Güvenlik soruları normal soru sayacını artırmaz.

Kimyasal tanıma sınırlı, açık Türkçe ifadelerden oluşur; serbest metindeki bütün madde adlarını veya maruziyet biçimlerini tanıdığı iddia edilmez. Maddenin toksisitesi sohbet üzerinden güvenli kabul edilmez. Bu çalışma klinik doğrulama değildir.

Model, eşikler, hastalık ilişkileri, ilaç bilgisi sistemi ve arayüz değiştirilmedi. Normal 0–2 soru hedefi, beş normal soru üst sınırı, mevcut bakım/bölüm önerileri ve 112 önceliği korunur. Bu mide-bağırsak girdisi tek başına kimyasal maruziyet varsayımına dönüştürülmez.

## Kaynaklar

- [NHS — Poisoning](https://www.nhs.uk/conditions/poisoning/): zararlı madde yutma, temas veya soluma şüphesinde acil değerlendirme; madde bilgisinin aktarılması ve kusturmama.
- [İstanbul İl Sağlık Müdürlüğü — 112 Acil Sağlık Hizmetleri](https://istanbul.saglik.gov.tr/TR-56073/112-acil-saglik-hizmetleri.html): zehirlenmelerde 112 yönlendirmesi.
