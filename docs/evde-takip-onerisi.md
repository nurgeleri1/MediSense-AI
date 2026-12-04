# "Evde takip" triaj seviyesi — kural önerisi (uygulanmadı)

**Durum:** Öneri aşamasında bırakıldı; özellik kapatıldı (2026-11-22). Sağlık özetindeki seviye
çubuğunda yalnız "Doktor" ve "Acil" kademeleri var; değerlendirme sürerken "Değerlendirme sürüyor"
gösterilir. Bu belge, ileride yeniden ele alınırsa başlangıç noktasıdır.

## Neden hiç "Evde takip" çıkmıyordu

- Sunucu bir triaj seviyesi göndermez. Seviyeyi tarayıcı tahmin eder (`health_web/static/app.js`,
  `triageLevel`). Değerlendirme tamamlanınca veya mesajda bölüm önerisi olunca seviye "Doktor" olur.
- Sunucu her olumlu belirtide en az "Aile Hekimliği" bölümünü önerir
  (`health_web/department_guidance.py`). Bu yüzden her tamamlanmış değerlendirme "Doktor"da biter.
- Gerekli veriler zaten toplanıyor ama seviye için kullanılmıyordu:
  - süre (`chat['durations']`: "3 gündür", "dünden beri")
  - şiddet (`headache_severity`, `abdominal_severity`, `trauma_pain_severity`)
  - kırmızı bayrak cevapları (karın, yaralanma, kan şekeri, baş dönmesi)
  - NHS öz bakım ve "doktora başvurun" kayıtları (`health_recommendations`)

## Önerilen kural

İlke: "Evde takip"i sunucu verir ve **yalnız aşağıdaki koşulların hepsi** sağlanırsa. Biri bile
sağlanmazsa veya belirsizse "Doktor" kalır. Kural yalnız güvence verilebilecek durumları ayırır;
şüphede her zaman "Doktor".

| # | Koşul | Gerekçe |
|---|---|---|
| 1 | Değerlendirme yeterli bilgiyle tamamlanmış (`completion_reason` `insufficient_information` veya `early_stop` değil) | Bilgi yetersizken veya "bitir" ile erken durdurulmuşken güvence verilemez |
| 2 | Sohbette hiç acil uyarı veya acil değerlendirme durumu olmamış | Acil kontrol her zaman önceliklidir |
| 3 | Sorulan tüm kırmızı bayrak sorularının cevabı "yok"; açık güvenlik sorusu yok | "Bilmiyorum" güvence değildir |
| 4 | Açık bir kan şekeri riski yok (`glucose_context.unresolved_risk` yanlış) | Mevcut kan şekeri güvenlik akışıyla tutarlılık |
| 5 | Kaydedilmiş her şiddet bilgisi "hafif" | Orta, şiddetli veya "çok" içeren yakınmada evde takip önerilmez |
| 6 | Süre biliniyor ve en fazla 3 gün (bugün, dünden beri, 1–3 gündür) | Süre bilinmiyorsa "kısa" denemez |
| 7 | Tüm olumlu belirtiler "evde takip edilebilir" listesinde | Yalnız doğrulanmış NHS öz bakım kaydı olan yakınmalar |

### Evde takip edilebilir belirtiler

Projede doğrulanmış NHS öz bakım kaydı bulunan yakınmalardan çıkarıldı:

- Solunum yolu: öksürük, boğaz ağrısı, burun akıntısı, burun tıkanıklığı, hapşırma
- Baş ağrısı (yalnız hafif)
- İshal, kusma
- Yorgunluk ve hafif ateş (yalnız bu listedeki yakınmalarla birlikteyse)

### Asla evde takip önerilmeyecekler (her zaman Doktor veya Acil)

- Göğüs ağrısı ve sıkışma, nefes darlığı, çarpıntı
- Baş dönmesi
- Karın ağrısı
- İdrarda yanma, idrarda kan
- Yutma güçlüğü
- Diş ağrısı (NHS diş hekimine yönlendirir)
- Göz ağrısı ve görme değişikliği
- İnme ve bilinç belirtileri
- Kan kusma
- Yaralanma akışı: kendi öz bakım ve acil kuralları vardır (`trauma_safety.py`), ona dokunulmaz

### Süre eşiği

Projedeki NHS "doktora başvurun" metinleri öksürükte 3 hafta, boğaz ağrısında 1 hafta sınırı verir.
Evde takip için daha kısa ve tek bir sınır önerildi: süre bilinmeli ve en fazla 3 gün olmalı.

## Evde takip seçilirse kullanıcının göreceği

- Kart başlığı "Evde takip edilebilir" ve metin: "Bildirdiğiniz yakınmalar şu an evde izlenebilir
  görünüyor. Bu bir tanı değildir."
- Altında mevcut veriden: NHS öz bakım önerileri, "şu durumlarda doktora başvurun" eşikleri ve 112
  uyarıları.
- Uygulama yaş, gebelik ve kronik hastalık sormadığı için her zaman görünen sabit not: "Gebelik,
  65 yaş üstü, kronik hastalık veya bağışıklık sisteminin baskılanması varsa doktora başvurun."
- MHRS randevu butonu gizli kalır (yalnız "Doktor" seviyesinde gösterilir).

## Önerilen uygulama

- Yeni modül (örneğin `health_web/triage_level.py`); değerlendirme tamamlanınca çağrılır. Model,
  NHS içerikleri ve sohbet akışı değişmez.
- Mesaja yalnız ek alanlar: `triage_level` (`home` / `doctor` / `emergency` / `pending`) ve hangi
  koşulların sağlandığını gösteren `triage_reasons`. Tarayıcı sunucunun seviyesini kullanır; alan
  yoksa bugünkü tahmine döner.
- Seviye çubuğuna "Evde takip" kademesi geri eklenir (şablon, `.triage-scale` 3 sütun).

## Örnekler

| Girdi ve cevaplar | Sonuç | Neden |
|---|---|---|
| "Dünden beri burnum akıyor, hapşırıyorum", takip sorularına "hayır" | Evde takip | Tüm koşullar sağlanıyor |
| "2 gündür boğazım ağrıyor ve öksürüyorum", kırmızı bayrak yok | Evde takip | Tüm koşullar sağlanıyor |
| "Boğazım ağrıyor" (süre belirtilmemiş) | Doktor | Koşul 6: süre bilinmiyor |
| "Bir haftadır öksürüyorum" | Doktor | Koşul 6: 3 günden uzun |
| "Başım çok ağrıyor" | Doktor | Koşul 5: şiddet hafif değil |
| "Aniden ayağa kalkınca başım dönüyor" | Doktor | Koşul 7: baş dönmesi listede yok |
| "Karnım hafif ağrıyor, dünden beri" | Doktor | Koşul 7: karın ağrısı listede yok |
| Herhangi bir kırmızı bayrak sorusuna "bilmiyorum" | Doktor | Koşul 3 |

## Yeniden ele alınırsa verilmesi gereken kararlar

1. **Süre bilinmiyorsa:** Öneri "Doktor". Kullanıcılar süreyi çoğu zaman yazmadığı için evde takip
   seyrek çıkar. Alternatif: listedeki yakınmalarda bir kez "Ne zamandır sürüyor?" sorusu (yeni soru,
   5 soru sınırını kullanır).
2. **Baş ağrısında şiddet belirtilmemişse:** Öneri "Doktor". Uygulama baş ağrısı şiddetini sormaz;
   yalnız "hafif/biraz" yazılırsa yakalar.
3. **3 günlük üst sınır:** Uygun mu, yoksa yakınmaya göre NHS eşiklerinin bir oranı mı?
4. **Karın ağrısı ve baş dönmesi:** Hafif, kısa ve kırmızı bayraksız durumlarda evde takibe izin
   verilsin mi?

## Test planı (uygulanırsa)

- Yukarıdaki örneklerin her biri.
- Her koşulun tek başına "Doktor"a düşürdüğünü gösteren testler.
- Acil durum ve kırmızı bayrak önceliğinin korunduğu testler.
