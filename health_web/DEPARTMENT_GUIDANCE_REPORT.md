# Bölüm yönlendirme kapsamı

Kontrol tarihi: 30 Ekim 2026. Test çalıştırılmadı; yalnız veri ve kod okuması yapıldı.

Mevcut Python, JSON ve CSV dosyalarında hastalık–uzmanlık eşleştirmesi bulunmadı.
Mevcut `conditions_102.json` hastalık kimlikleri yeniden kullanıldı; model, ilaç
sistemi ve arayüz dosyaları değiştirilmedi.

## Veri

`department_guidance.json`: 102 hastalığın tamamı için kayıt bulunur. **36 kayıt**
için kaynakta açık karşılığı bulunan uzmanlık eşleştirmesi vardır. **66 kayıt**
`not_verified` ve `department: null` olarak bırakılmıştır. Bunlar doğrulanmış
uzmanlık eşleştirmeleri değildir. Acil olmayan belirsiz değerlendirmelerde genel
ilk başvuru olarak Aile Hekimliği kuralı uygulanır. 102 hastalığın tamamı için
hastalığa özel uzmanlık doğrulandığı iddia edilmez.

10 şikâyet kuralı; Nöroloji, Dermatoloji, KBB, Gastroenteroloji, Dahiliye,
Ortopedi, Üroloji, Göz Hastalıkları, Psikiyatri ve Göğüs Hastalıklarını kapsar.
Kaynak URL'leri, incelenen bölümler, kontrol tarihi ve eşleştirme gerekçeleri
JSON içinde kayıtlıdır. Bu çalışma klinisyen onayı değildir.

Kaynaklar:

- [Büyükçekmece Devlet Hastanesi: Aile Hekimliği](https://buyukcekmecedh.saglik.gov.tr/TR-1435670/sikca-sorulan-sorular.html): acil olmayan durumda ilk başvuru ve gerektiğinde uzman yönlendirmesi.
- [Araklı Bayram Halil Devlet Hastanesi: Nerede Muayene Olmalıyım?](https://araklidh.saglik.gov.tr/TR-220805/nerede-muayene-olmaliyim.html): branşların açıkça listelenen hastalık ve şikâyet kapsamları. Sayfanın tüm önerileri aktarılmadı; acil bulgular poliklinik kuralı yapılmadı.
- [Şile Devlet Hastanesi: Nöroloji](https://siledh.saglik.gov.tr/TR-86621/noroloji.html): migren, gerilim baş ağrısı ve periferik sinir hastalıkları.
- [Kanuni Eğitim ve Araştırma Hastanesi: Dermatoloji](https://kanunieah.saglik.gov.tr/TR-1468997/klinik-hakkinda.html): cilt, saç ve tırnak şikâyetleri; kaşıntı ve döküntü.

## Davranış ve sınırlar

`department_guidance.py` yalnız bölüm bilgilendirmesi üretir. Model sırasını,
adaylarını, skorlarını veya tanı değerlendirmesini değiştirmez. Güvenilir lider
varsa yalnız doğrulanmış hastalık eşleştirmesi ve olumlu eşleşen belirtiler
kullanılır. Aksi halde açık olumlu şikâyetlerin en fazla eşleştiği bölüm seçilir;
eşitlikte uzmanlık zorlanmaz, yalnız Aile Hekimliği sunulur. Bu basit şikâyet
sayımı klinik şiddet veya kullanıcının öznel önceliğini ölçmez.

Negatif ve belirsiz yanıtlar gerekçe olamaz. Eşdeğer olumsuz/belirsiz kayıtlar
olumlu kümeden çıkarılır. En fazla Aile Hekimliği ve bir uzmanlık önerilir.
Doğrulanmamış hastalık eşleştirmeleri kullanılmaz; bu hastalıklarda doğrulanmış
şikâyet kuralı varsa o kural kullanılabilir.

`final_assessment.py`, son özete “Hangi Bölüme Başvurmalısınız?” bölümünü ve
kaynaklarını ekler. Mevcut öz bakım, doktora başvuru ve acil uyarı bölümleri
korunur. Yeni takip sorusu eklenmez. Acil ve güvenlik netleştirme durumlarında
normal bölüm önerisi üretilmez; mevcut 112 önceliği devam eder. Mevcut arayüzün
genel `sections` gösterimi kullanıldığı için arayüz değişikliği gerekmez.
