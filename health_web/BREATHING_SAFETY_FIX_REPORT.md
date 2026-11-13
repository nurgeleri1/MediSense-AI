# İki nefes güvenliği hatasının düzeltmesi

30 Ekim 2026. Yalnız iki güvenlik hatası ele alındı; diğer NLP eksikleri düzeltilmedi.

## Kök neden ve değişiklik

1. `turkish_nlp.py` içindeki açık nefes ifadeleri arasında “nefesim yetmiyor”
   yoktu. Mevcut `breathlessness` belirti koduna bu ifade eklendi. Mevcut ortak
   güvenlik kontrolü göğüs ağrısı ile nefes darlığını zaten acil sayıyor;
   bu kontrol veya hastalık eşikleri değiştirilmedi.
2. “Nefes alamıyorum” için özel bir son işlem, `polarity()` tarafından bulunan
   açık olumsuzluğu tekrar olumluya çeviriyordu. Bu zorlama kaldırıldı. İfadenin
   kendisi zaten olumlu bir solunum şikâyeti olarak tanınıyor; sonradan gelen
   “değil” reddi artık korunuyor. Nefes ifadelerinde belirsizlik veya kapsamı
   açık olmayan “değil mi / değil demiyorum” biçimleri `bilmiyorum` olarak
   ayrılıyor; bunlardan olumlu belirti çıkarılmıyor.

`conversation.py` belirsiz nefes kayıtlarını güvenlik netleştirmesine alıyor.
Bu kayıtların sözlükte zaten bulunması, ilk güvenlik sorusunu engellemiyor.
Normal hastalık sorularında bilinen kayıtları eleme değişmedi; güvenlik sorusu
soru sayacını artırmıyor. Açık evet acile, hayır olumsuz kayda geçiyor.
Başka bir kesin acil bulgu varsa belirsiz nefes ifadesi acil önceliğini düşürmüyor.

## Testler

```powershell
python -B -m unittest health_web.test_stable_regressions health_web.test_breathing_safety -v
python -B -m health_web.evaluate_nlp_audit
```

- Mevcut regresyonlar: **17/17 başarılı**.
- Yeni güvenlik testleri: **8/8 başarılı**; alt örneklerde farklı olumlu,
  olumsuz, belirsiz, büyük harf ve ASCII ifadeler de kontrol edildi.
- Toplam unittest: **25 test, 0 hata / başarısızlık**.
- Kimyasal güvenlik, acil sonrası hastalık/bakım/poliklinik sonucu üretilmemesi,
  doğrudan acilde modelin çağrılmaması ve güvenlik sorusunun normal soru
  sayacını artırmaması doğrulandı.

## Aynı 68 senaryoda önce / sonra

Senaryo girişleri, beklentileri ve değerlendirme kuralları değiştirilmedi.
Önceki çıktı `nlp_audit_before_breathing_fix.json` içinde korundu.

| Ölçüm | Önce | Sonra |
| --- | --- | --- |
| Tüm beklentileri karşılayan senaryo | 45/68 | 47/68 |
| Belirti durumu ve triyajı doğru senaryo | 56/68 | 58/68 |
| Açık acil / acil olmayan durum kontrolleri | 11/13 | 13/13 |

Gerçek çıktı değişen senaryolar yalnız **E06 ve E13**:

- **E06:** “Nefes alamıyorum değil, rahat nefes alıyorum.”
  Önce `severe_difficulty_breathing=var`, `emergency`;
  sonra `severe_difficulty_breathing=yok`, `need_more_information`.
  Yanlış acil pozitif ortadan kalktı; girdide başka bir olumlu şikâyet yok.
- **E13:** “Göğsüm ağrıyor ve nefesim yetmiyor.”
  Önce yalnız göğüs ağrısı ve `safety_clarification`;
  sonra göğüs ağrısı + nefes darlığı ve doğrudan `emergency` / 112.

Diğer **66 senaryonun gerçekleşen kayıtları aynı** kaldı. Alan bazında daha
önce geçen bir kontrolün başarısız olduğu regresyon bulunmadı. Kalan 21 eksik
senaryo bu görevin kapsamı dışındadır. Bu sınırlı sentetik değerlendirme genel
veya klinik güvenilirlik garantisi değildir.

## Dosyalar ve korunan kapsam

Üretim değişikliği yalnız:

- `turkish_nlp.py`: ifade tanıma ve nefes olumsuzluğu/belirsizliği.
- `conversation.py`: belirsiz nefes için güvenlik sorusuna geçiş.

Eklenenler:

- `test_breathing_safety.py`: sekiz yeni çevrimdışı güvenlik testi.
- `nlp_audit_before_breathing_fix.json`: önceki sonuçların değiştirilmemiş kopyası.
- `BREATHING_SAFETY_FIX_REPORT.md`: bu rapor.

Yenilenen değerlendirme çıktıları:

- `nlp_audit_results.json`
- `NLP_AUDIT_SCENARIOS.md`

Önceki ve sonraki denetimlerin korunan dosya hashleri karşılaştırıldığında
yalnız `conversation.py` ve `turkish_nlp.py` farklıdır. Model dosyaları aynı
kalmıştır. Son değerlendirme sırasında 43 korunan kaynak/model dosyasının
hashleri ayrıca değişmeden kaldı. Veri setleri, ilaç sistemi, frontend,
kimyasal güvenlik modülü ve hastalık eşikleri değiştirilmedi. Eski NLP denetim
raporu ilk aşamanın tarihsel sonucu olarak bırakıldı; güncel karşılaştırma bu
rapordadır. Yeni bağımlılık, eğitim veya dış ağ erişimi kullanılmadı.
