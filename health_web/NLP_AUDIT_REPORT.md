# Türkçe sohbet ve belirti anlama: ilk aşama incelemesi

30 Ekim 2026. **Üretim koduna müdahale edilmedi; bulunan hatalar düzeltilmedi.**
Yeni bağımlılık, API, dil modeli veya eğitim eklenmedi. 102 hastalık / 263 özellik
yapısı, veri setleri, ilaç sistemi ve arayüz korundu.

## Ölçülen mevcut durum

| Değerlendirme | Sonuç |
| --- | --- |
| Mevcut kararlı sürüm regresyonları | 17/17 başarılı |
| Mevcut `TurkishExtractionTests` | 8/8 başarılı |
| Yeni sentetik senaryolar: tüm belirtilen beklentiler | 45/68 başarılı; 23 eksik |
| Yeni senaryolar: yalnız belirti durumu ve triyaj kaydı | 56/68 başarılı |
| Yeni senaryolardaki açık acil / acil olmayan durum kontrolleri | 13 kontrolden 11'i başarılı |

Bu oranlar seçilmiş sentetik örneklere aittir; genel Türkçe anlama doğruluğu,
hastalık tanısı doğruluğu veya klinik güvenilirlik ölçümü değildir. Eski testlerin
tamamı çalıştırılmadı. Önceki beş soru / üç hastalık sunumu beklentileri içeren
dosyalar değiştirilmeksizin bırakıldı.

Her yeni senaryo için beklenen belirti kodu, `var/yok/bilmiyorum`, varsa bekleyen
soru ve önceki kayıt, süre, şiddet, seyir ve acil durum beklentisi ayrı tanımlıdır.
Tam liste [NLP_AUDIT_SCENARIOS.md](NLP_AUDIT_SCENARIOS.md) dosyasındadır.
Beklenen ve gerçekleşen kayıtların ayrıntıları [nlp_audit_results.json](nlp_audit_results.json)
içindedir. Başarı için beklenen belirtilerin bulunması kadar ek/yanlış belirti
üretilmemesi de aranır.

| Konu | Senaryo | Tam destek |
| --- | --- | --- |
| Günlük ifadeler ve yazım | 7 | 5 |
| Hapşırma / öksürme / burun akıntısı | 9 | 5 |
| Süre | 6 | 4 |
| Şiddet | 5 | 1 |
| İyileşme / kötüleşme | 4 | 0 |
| Olumsuzluk | 7 | 6 |
| Belirsizlik | 5 | 5 |
| Önceki bilgiyi düzeltme | 3 | 2 |
| Kısa yanıt ve bekleyen soru | 8 | 7 |
| Acil ifadeler ve olumsuzları | 14 | 10 |

Mide-bağırsak örneği günlük ifadeler grubunda bulunur: dört belirti doğru
tanınırken “dün geceden beri” süre bilgisi kaydedilmediği için tam destek sayılmaz.
Şiddet ve seyir beklentileri yeni değerlendirme sözleşmesidir; mevcut sistemin
bu alanları zaten sunduğu varsayılmadı. `mild_fever` gibi bir özellik şiddeti
zaten kodluyorsa kabul edildi; sırf ayrı alan yok diye başarısız sayılmadı.
“Hafif ateş” bu nedenle başarılıdır. Genel ağrı şiddeti ve seyir için yapılandırılmış
bağlam bulunmaması ise eksik kapsamdır.

## Mevcut mimari ve güçlü yanlar

`turkish_nlp.py`, Türkçe karakterleri sadeleştiren `fold()`, açık ifade listeleri,
etiket eşleşmeleri ve düzenli ifadeler kullanıyor. Belirsiz genel bir kök tahmini
yapılmıyor. Uzun ifade çakışmalarda öncelikli; “yüksek ateş” ayrıca genel ateş
olarak çoğaltılmıyor. Olumsuzluk/belirsizlik çoğunlukla cümlecik içinde işleniyor.

“Başım ağrıyor”, ASCII/büyük harf varyantları, “öksürüyorum”, “burnum akıyor”,
“kusmadım”, “ateş ve öksürük yok”, “ateşim olabilir”, “galiba ateşim var” çalıştı.
`2 gündür`, `iki gündür`, `3 saattir`, `bir haftadır` biçimleri yakalandı.

`conversation.py`, belirtileri tekil anahtarlı `facts` sözlüğünde tutuyor;
açık düzeltmeler önceki durumu değiştiriyor. Olumlu, olumsuz ve belirsiz girdiler
ayrı listelerle adaptöre gidiyor. Model girişine ham sohbet/süre eklenmiyor.
`pending`, `asked`, `pending_safety` ve `followup_count` soruları izliyor.
Bilinen yanıtlar soru seçiminden eleniyor; normal akışın 0–2 soru hedefi ve beş
soru üst sınırı var. Güvenlik akışı ayrı çalışıyor. “Hayır, ışık rahatsız etmiyor”
ifadesi bekleyen ses hassasiyeti sorusunu yanlış cevaplamadı.

`response_presentation.py` soru yararlılığında yakın durumların kayıtlı ayırıcı
bilgilerini ve mevcut değerlendirmedeki olası değişimi kullanıyor. Bu varsayımsal
var/yok karşılaştırmasında öğrenilmiş model sırası sabit; bu kontrol yeni yanıt
geldikten sonraki tüm model davranışının garantisi değildir. Gerçek yeni yanıtta
adaptör tekrar çağrılıyor. Birleşik maruziyet ayırıcısı normal sorulardan dışlanıyor.

17 regresyon testi; acil öncelik, kimyasal güvenliği, düzeltmeler, gereksiz soru
tekrarı, bakım ve bölüm önerilerini koruyan senaryolarda geçti. Bu sonuçlar yeni
dil varyantlarının tamamının kapsandığı anlamına gelmiyor.

## Öncelikli eksikler ve kök nedenler

### P0 — Güvenlik ifadeleri ve olumsuzluğun kapsamı

- **E13:** “Göğsüm ağrıyor ve nefesim yetmiyor.” yalnız `chest_pain=var`
  oluşturdu; doğrudan `emergency` yerine `safety_clarification` döndü.
  Günlük nefes ifadesi açık ifade listesinde yok. Bilinen göğüs ağrısı + nefes
  darlığı güvenlik kuralı, ikinci belirti tanınamadığı için çalışamıyor.
- **E06:** “Nefes alamıyorum değil, rahat nefes alıyorum.” açık reddine rağmen
  `severe_difficulty_breathing=var` ve `emergency` oluştu. `extract()` içindeki
  “nefes alamıyorum” özel kuralı, genel olumsuzluk sonucunu tekrar `var` yapıyor.
  Yanlış acil pozitif; gerçek bir acilin kaçırılmasıyla aynı hata türü değildir.
- **E05:** “Nefesim daralmıyor.” olumsuz kayıt oluşturmadı ve sohbet sağlık dışı
  sayıldı. **E07:** “Kan kusmadım.” yalnız genel `vomiting=yok` üretti;
  kan kusmanın reddi ayrı kaydedilmedi. İkisinde de yanlış acil yönlendirme olmadı.

Kontrol olarak “göğsüm ağrıyor ve nefes almakta zorlanıyorum”, “nefes alamıyorum”,
göğüs ağrısı yanında açık nefes darlığı reddi ve ani yüz kayması doğru güvenlik
sonuçlarını verdi. Özel güvenlik kurallarını topluca gevşetmek yerine ifade ve
olumsuzluk kapsamı birlikte ele alınmalı.

### P1 — Sık kullanılan çekimler ve kısa yanıt bağlamı

- **R02/R03/N04:** “Hapşırıyorum”, “sürekli hapşırıyorum”, “hapşırmıyorum” yok;
  yalnız ad biçimi “hapşırma var” tanınıyor.
- **R05:** “Öksürdüm” yok. **D04/R09:** “ağrıyo”, “akıyo”, “öksürüyom” yok.
  Karakter sadeleştirme çekim/yazım çeşitliliğini tek başına çözmüyor.
- **Q06:** “Evet arada oluyor” bekleyen soruya bağlanmadı. Kısa yanıt kuralı
  tam eşleşmeler ve belirli virgüllü biçimlerle sınırlı.
- **C03:** Bekleyen ateş sorusunda “aslında var” önceki `fever=yok` kaydını
  değiştirmedi; `out_of_scope` oldu. “Yanlış söyledim, ateşim yok” gibi belirtiyi
  adlandıran düzeltmeler geçti. Örtük düzeltme güvenli bağlam çözümlemesi istiyor.

### P2 — Süre, şiddet ve seyir metaverisi

- **T03/T04/G01:** “Dün başladı”, “dün geceden beri” yok. Süre düzenli ifadesi
  sayı + `gündür/haftadır/aydır/saattir` ile sınırlı. Mevcut süreler sohbet düzeyinde
  liste olarak birikiyor; hangi belirtiye ait olduğu ayrı tutulmuyor.
- **S02–S05:** Genel ağrının hafif/şiddetli veya 8/10 olduğu yapılandırılmıyor.
  “Hafif ateş” gibi mevcut özel özellikler bunun istisnası.
- **W01–W04:** Belirtinin sürmesi/geçmesi bazen doğru işleniyor, ancak “giderek
  artıyor”, “azaldı ama devam ediyor”, “geçti” ayrı seyir bilgisi olarak tutulmuyor.
  İyileşme, semptomu otomatik yok saymak için yeterli kabul edilmemeli.

## En az riskli geliştirme sırası

1. **Önce güvenlik için karşıt örnekler:** E13 gibi olumlu günlük nefes ifadelerini
   ve bunların olumsuz/belirsiz/üçüncü kişi varyantlarını birlikte kabul ölçütü yap.
   E06 özel kuralının olumsuzluk kapsamını düzeltmeden listeyi genişletme.
2. **Sınırlı çekim listeleri:** Hapşırma ve öksürmenin sık fiil biçimlerini, her
   biri için olumlu/olumsuz/belirsiz örneklerle mevcut tokenlara eşleştir. Genel
   benzerlik veya kontrolsüz bulanık eşleştirmeyle acil ifadeleri dönüştürme.
3. **Bekleyen soru ve düzeltmeler:** Yalnız tek ve açık bir hedef varsa “arada
   oluyor”, “aslında var” gibi yanıtları çöz. Başka bir belirti bildirimini bu
   hedefe cevap sayma; bağlam yetersizse kısa açıklama iste.
4. **Model dışında süre bağlamı:** Göreli başlangıç ifadelerini önce ham metin
   ve ilgili belirtiyle koru; belirsiz saati kesin başlangıca dönüştürme. Mevcut
   263 özellik girişini genişletme.
5. **Model dışında şiddet/seyir:** Ortak bir bağlam sözleşmesi belirle. “Azaldı”
   ifadesini “yok”a çevirmeden, mevcut özellikleri değiştirmeden tut.
6. **Her küçük değişiklikten sonra** 17 koruma testi + ilgili yeni senaryolar;
   sonra kapsam genişletme. Test beklentilerini yalnız geçsin diye gevşetme.

Bu aşamada bu adımların hiçbiri uygulanmadı.

## Tekrar üretme ve dosyalar

Proje kökünde, mevcut Python ortamıyla:

```powershell
python -B -m unittest health_web.test_stable_regressions health_web.test_chat.TurkishExtractionTests -v
python -B -m health_web.evaluate_nlp_audit
```

Değerlendirici sentetik girdileri kullanır, ağ bağlantısını engeller ve yalnız
kendi JSON/Markdown çıktılarını yazar. Üretim Python dosyaları ve yerel model
dizinindeki dosyalar için 43 dosyanın SHA-256 değerleri değerlendirme öncesi/sonrası
aynı kaldı. Bu kontrol tüm çalışma alanının karşılaştırması değildir; veri
setlerine veya arayüze yönelik yazma işlemi yapılmadı. `-B` önbellek yazımını engeller.

Eklenen dosyalar:

- `nlp_audit_scenarios.py`: 68 senaryonun girişleri ve beklenen sonuçları.
- `evaluate_nlp_audit.py`: üretim sistemini değiştirmeyen çevrimdışı değerlendirici.
- `nlp_audit_results.json`: gerçekleşen kayıtlar, alan bazında sonuçlar ve hashler.
- `NLP_AUDIT_SCENARIOS.md`: 68 senaryonun okunabilir beklenti/sonuç tablosu.
- `NLP_AUDIT_REPORT.md`: bu inceleme ve önceliklendirme.
