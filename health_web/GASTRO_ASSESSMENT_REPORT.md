# Dört belirtiyle hastalık gösterimi incelemesi

30 Ekim 2026. Test çalıştırılmadı. İnceleme için mevcut `suggest()` adaptörü
`abdominal_pain`, `diarrhoea`, `nausea`, `vomiting` olumlu girdileriyle bir kez
çağrıldı; olumsuz/belirsiz girdiler boş bırakıldı. Bu çağrı test paketi veya
uçtan uca sohbet çalıştırması değildir. Değişiklik sonrasında çalışma zamanı
doğrulaması yapılmadı.

## Gerçek çıktı

Ham öğrenilmiş model sırası: 1. Grip, 2. Divertiküloz, 3. Gastrit,
4. Enfeksiyöz gastroenterit, 5. Divertikülit, 6. Enfeksiyon dışı gastroenterit.
Puanlar klinik olasılık olarak yorumlanmadı veya sonuç metnine eklenmedi.

`model_102.py` bu sırayı mevcut `assess()` değerlendirmesine gönderiyor.
Kaynak ilişkileri ve gerekli ayırıcı bilgiler uygulandıktan sonra kullanıcıya
sunulabilecek durumlar Gastrit ve Enfeksiyöz gastroenterit olarak kalıyor:

| Durum | Olumlu ilişkili belirtiler | Bilgi durumu |
| --- | --- | --- |
| Gastrit | Karın ağrısı, bulantı, kusma | supported |
| Enfeksiyöz gastroenterit | İshal, bulantı, kusma | supported |
| Enfeksiyon dışı gastroenterit | İshal, bulantı, kusma | Maruziyet bilgisi eksik; needs_clarification |

Enfeksiyöz gastroenterit, doğru hastalık kimliğiyle mevcut değerlendirmeye
giriyor. Genel karın ağrısı, karın krampı olarak otomatik eşitlenmiyor;
gastroenteritin kayıtlı destek listesinde `abdominal_cramps` var. Bu yüzden dört
algılanan belirtinin yalnız üçü bu hastalığın eşleşme kümesinde bulunuyor.
Bu ayrımı değiştirmek veya genel karın ağrısını kramp kabul etmek gerekçeli değil.

## Sonucu engelleyen kontrol

`response_presentation.supported_leader()` içindeki
`any(not set(r['matched_symptoms']) < evidence for r in rivals)` koşulu
tek durum gösterimini engelliyor. Gastritin üç belirtisi ile gastroenteritin
üç belirtisi birbirinin öz alt kümesi değil. İki durum arasında bu kuralla
güvenilir lider yok. `not_covered` kontrolü bu örnekte neden değil: sayısı sıfır.
İki kayıt da asgari iki belirti eşiğini geçiyor ve ikisinin de zorunlu ayırıcı
bilgisi eksik değil. Hastalık adı eşleştirmesi hatası yok.

`present()` yalnız güvenilir lideri isimle sunuyor. `final_assessment.finish()`
aynı kontrolü kullanarak belirsizlik metnine geçiyor. `conversation.py`, yararlı
soru kalmadığında erken sonlandırıyor. Dolayısıyla iki farklı neden var:
isim gösterilmemesi mevcut kanıtların birbirini ayırmamasından; çok erken
bitirilmesi yakın alternatifin ayırıcı sorusunun listeye alınmamasından.

Adaptörün mevcut soru üreticisi desteklenen durumlar varken yalnız bunların
sorularını getiriyor. `useful_questions()` yakın ilk üç değerlendirmede
enfeksiyon dışı gastroenteriti görse de, onun kayıtlı `noninfectious_exposure`
sorusu gelen listede bulunmadığı için değerlendiremiyordu. İnceleme çağrısında
filtrelenmiş yararlı soru listesi bu nedenle boştu.

## En küçük düzeltme

- `response_presentation.py`: Yakın ilk üç değerlendirmedeki alternatiflerin
  eksik zorunlu ayırıcı soruları aynı mevcut soru üreticisinden alınır. Yeni
  hastalık, soru ilişkisi veya model eklenmedi. Sorular yine bilinen yanıt,
  kayıtlı ayırıcı ilişki ve olası var/yok yanıtının mevcut değerlendirmeyi
  değiştirmesi kontrollerinden geçer. Bu girdide maruziyet sorusu artık bu
  kontrolden geçirilebilir. Yanıt hastalığı kesinleştirmez.
- `final_assessment.py`: Birden fazla destekli durum kaldığında, yalnız gerçekten
  olumlu bildirilen ortak belirtiler kullanılarak belirsizlik daha somut açıklanır.

Lider eşiği gevşetilmedi; Gastrit veya Enfeksiyöz gastroenterit elle seçilmedi.
Güvenilir lider oluşursa mevcut doğal Türkçe kesin-tanı-olmayan anlatım kullanılır.
Ayırıcı soru kalmazsa bakım ve uygun bölüm önerisiyle bitirme davranışı korunur.
Normal 0–2 soru hedefi, beş soru üst sınırı, güvenlik soruları, 112 önceliği ve
olumlu/olumsuz/belirsiz kayıtları değişmedi. Model adaptörü, model dosyaları,
ilaç sistemi ve arayüz değiştirilmedi.
