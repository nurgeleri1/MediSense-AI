# MediSense AI — Sohbete göre güncellenen sağlık tavsiyeleri

Tarih: 19 Ekim 2026.

## Sonuç ve sınırlar

102 hastalık kaydının mevcut açıklama/belirti/kapsam envanteri incelendi. **34 yeni kural**, **16 NHS kaynak sayfası** kullanıldı. Mevcut 9 NHS bakım kuralı, 5 başvuru kuralı ve hastalık kayıtları değiştirilmeden kullanılıyor; içerikler kopyalanarak ikinci bir bilgi tabanı oluşturulmadı.
102 hastalığın tamamı için hastalığa özel evde bakım protokolü oluşturulmadı. Kaynak sayfalarının semptom bölümünün doğrulanmış olması bakım bölümünün doğrulandığı anlamına gelmez. Aşağıdaki eksik kayıtlar tamamlandı olarak işaretlenmedi. Buradaki testler yazılım davranış testidir; klinik doğruluk, kişisel tedavi veya klinisyen onayı değildir.

## Kapsam sayıları

| Durum | Hastalık kaydı |
|---|---:|
| Mevcut NHS hastalık kaydında bakım bilgisi | 3 |
| Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | 21 |
| Hastalığa özel bakım bu aşamada doğrulanmadı | 71 |
| Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | 7 |

Belirtiye bağlı ortak öneriler, hastalığa özel kapsam sayısını artırmak için kullanılmadı. Örneğin baş dönmesi için güvenli davranış bilgisi bulunması, bütün nörolojik hastalıkların bakımının doğrulandığı anlamına gelmez.

## Seçim ve güvenlik

- Tavsiyeler her belirti/takip yanıtında birikmiş gözlemlerden yeniden seçilir; sıralamanın değişmesi gerekmez. Yeni olumlu belirtinin bakım önerisi, eski önerilerin uzunluk sınırında kaybolmaz.
- Evet, hayır ve emin değilim ayrı tutulur. Bildirilmeyen belirtiler negatif sayılmaz. Olumsuz veya belirsiz bir belirti bakım kuralını etkinleştiremez; belirsiz engelleyici durumlar da ilgili öneriyi durdurur.
- Genel belirti bakımına öncelik verilir. Adaya bağlı bel/sırt veya diş bakımı, ayrıca bildirilen ilgili belirti ve uygun koşullar gerektirir; aday ismi tek başına öneri üretmez. Hastalığa özgü içerik gerektiğinde koşulludur.
- Acil veya güvenlik netleştirme durumlarında normal bakım/kaçınma/başvuru listeleri boş bırakılır; mevcut acil akış önceliklidir. İlaç mesajları mevcut ayrı akışında kalır; ilaç veya doz üretilmez.
- Yutma güçlüğü/belirsizliği ve sıvı kısıtlamasında ağızdan sıvı/gıda önerileri durur. Gözde ağrı veya görme/ışık hassasiyeti belirsizliği sıradan göz bakımını engeller. Yeni başvuru bilgileri bu konuları ayrıca açıklar.
- Kaynaklı uygun bakım yoksa eksiklik açıkça söylenir; rastgele ortak tavsiye ile alan doldurulmaz.
- API mevcut alanlarını korur; `recommendations` ve `sections` ek alanları vardır. Düz metin yanıt tam kalır, arayüz önerileri aynı metni tekrarlamadan ayrı bölümlerde gösterir. CSS, HTML şablonu, renk ve yerleşim tasarımı değişmedi.

## Kaynak incelemesi ve eklenmeyen içerikler

Yeni kaynakların bakım/kaçınma ve yardım alma bölümleri açılarak incelendi; kontrol tarihi 2026-10-19 her kaynakta saklanır. Her etkin öneri kaynağını ve tarihini taşır. Mevcut NHS kurallarında özgün kontrol tarihi korunur.
Ayrıca NHS burkulma, atopik egzama ve kabızlık sayfaları incelendi. Yaralanma süresi, yaş ve tanı bağlamını varsayan otomatik talimatlar eklenmedi; egzama için reçeteli tedavi veya ürün seçimi yapılmadı. Prostat için sıvı azaltma, mesane eğitimi ve tanıya bağlı müdahaleler otomatik önerilmedi; yalnız başvuru bilgisi eklendi. Gastrit için tanıyı varsayan tedavi üretilmedi. Kaynaklı hastalık açıklamaları ve mevcut NHS bakım kuralları korunuyor.

| Kaynak | Kontrol | İncelenen bölümler |
|---|---|---|
| [NHS · Konjonktivit: bakım ve yardım alma](https://www.nhs.uk/conditions/conjunctivitis/) | 2026-10-19 | How to treat conjunctivitis yourself, Stop infectious conjunctivitis from spreading, Urgent advice |
| [NHS · Baş dönmesinde öz bakım](https://www.nhs.uk/symptoms/dizziness/) | 2026-10-19 | How you can treat dizziness yourself, See a GP if |
| [NHS · İdrar yolu yakınmalarında bakım](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) | 2026-10-19 | Things you can do yourself, Urgent advice |
| [NHS · Cilt kaşıntısı](https://www.nhs.uk/symptoms/itchy-skin/) | 2026-10-19 | How to treat itchy skin yourself, See a GP if |
| [NHS · Bel ve sırt ağrısı](https://www.nhs.uk/conditions/back-pain/) | 2026-10-19 | How to ease back pain yourself, Immediate action required |
| [NHS · Reflü yakınmalarında bakım](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) | 2026-10-19 | How you can ease heartburn, See a GP if |
| [NHS · Diş apsesi](https://www.nhs.uk/conditions/dental-abscess/) | 2026-10-19 | How to ease pain, Urgent advice, Immediate action required |
| [NHS · Kaygı için destek](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/) | 2026-10-19 | Things you can try, When and where to get medical help |
| [NHS · Çarpıntı](https://www.nhs.uk/symptoms/heart-palpitations/) | 2026-10-19 | See a GP if, Immediate action required |
| [NHS · Göz kuruluğu](https://www.nhs.uk/symptoms/dry-eyes/) | 2026-10-19 | How to treat dry eyes yourself, Urgent advice |
| [NHS · Göz kapağı bakımı](https://www.nhs.uk/conditions/blepharitis/) | 2026-10-19 | Things you can do, Urgent advice |
| [NHS · Kulak yakınmaları](https://www.nhs.uk/conditions/ear-infections/) | 2026-10-19 | Things you can do, See a GP if |
| [NHS · Vajinal yakınmalarda bakım](https://www.nhs.uk/conditions/vaginitis/) | 2026-10-19 | Things you can do, See a GP if |
| [NHS · Dış genital bölge ağrısı](https://www.nhs.uk/conditions/vulvodynia/) | 2026-10-19 | Things you can do, See a GP if |
| [NHS · Prostat ve idrar yakınmaları](https://www.nhs.uk/conditions/enlarged-prostate/) | 2026-10-19 | See a GP if, Things you can do |
| [NHS · Gastrit: yardım alma](https://www.nhs.uk/conditions/gastritis/) | 2026-10-19 | When and where to get medical help |

## Eklenen öneriler

| Kimlik | Tür | Öneri | Kaynak |
|---|---|---|---|
| eye_cool | care | Göz yakınmalarını hafifletmek için kapalı gözlerinize birkaç dakika temiz, serin bir bez koyabilirsiniz. | [NHS · Konjonktivit: bakım ve yardım alma](https://www.nhs.uk/conditions/conjunctivitis/) |
| eye_avoid | avoid | Gözlerinizi ovuşturmayın; kontakt lens kullanıyorsanız gözleriniz düzelene kadar takmayın. Havlu paylaşmayın. | [NHS · Konjonktivit: bakım ve yardım alma](https://www.nhs.uk/conditions/conjunctivitis/) |
| eye_help | doctor | Gözde ağrı, ışığa hassasiyet veya görme değişikliği olursa gecikmeden değerlendirme alın; yakınmalar yedi günde geçmezse doktora başvurun. | [NHS · Konjonktivit: bakım ve yardım alma](https://www.nhs.uk/conditions/conjunctivitis/) |
| dizzy_rest | care | Başınız dönerken uzanın; geçince yavaşça kalkın ve hareketlerinizi yavaşlatın. | [NHS · Baş dönmesinde öz bakım](https://www.nhs.uk/symptoms/dizziness/) |
| dizzy_avoid | avoid | Baş dönmesi sürerken araç kullanmayın, yüksek yerlere çıkmayın ve tehlikeli makinelerle çalışmayın. | [NHS · Baş dönmesinde öz bakım](https://www.nhs.uk/symptoms/dizziness/) |
| dizzy_help | doctor | Baş dönmesi geçmiyorsa veya tekrarlıyorsa doktora başvurun. Bayılma, işitme ya da görme değişikliği eşlik ederse değerlendirmeyi geciktirmeyin. | [NHS · Baş dönmesinde öz bakım](https://www.nhs.uk/symptoms/dizziness/) |
| urinary_avoid | avoid | İdrar yakınmaları varken mesaneyi tahriş edebilen kahve, alkol ve meyve sularından kaçının. | [NHS · İdrar yolu yakınmalarında bakım](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) |
| urinary_fluids | care | Dinlenin; rahatça yutabiliyorsanız ve sıvı kısıtlamanız yoksa yeterli su almaya özen gösterin. Bu, enfeksiyon tedavisinin yerine geçmez. | [NHS · İdrar yolu yakınmalarında bakım](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) |
| urinary_help | doctor | İdrarda yanmanın nedenini değerlendirmek için sağlık uzmanına danışın. Ateş, titreme, yan veya bel ağrısı, kanlı idrar ya da gebelik varsa gecikmeden başvurun; bunların olmadığını varsaymıyorum. | [NHS · İdrar yolu yakınmalarında bakım](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) |
| skin_cool | care | Cildiniz kaşınıyorsa serin, nemli bir bezle rahatlatmayı deneyin; kaşımak yerine hafifçe dokunun. | [NHS · Cilt kaşıntısı](https://www.nhs.uk/symptoms/itchy-skin/) |
| skin_avoid | avoid | Parfümlü sabun ve bakım ürünlerinden, uzun ve sıcak duşlardan kaçının. | [NHS · Cilt kaşıntısı](https://www.nhs.uk/symptoms/itchy-skin/) |
| skin_help | doctor | Kaşıntı şiddetliyse, yaygınsa, tekrarlıyorsa veya gebelikte başladıysa sağlık uzmanına danışın. | [NHS · Cilt kaşıntısı](https://www.nhs.uk/symptoms/itchy-skin/) |
| back_active | care | Bel veya sırt ağrısı kas-iskelet kaynaklıysa, ağrıyı artırmayan günlük hareketleri sürdürmek ve uzun süre yatakta kalmamak yardımcı olabilir. | [NHS · Bel ve sırt ağrısı](https://www.nhs.uk/conditions/back-pain/) |
| back_help | doctor | Ağrı günlük işlerinizi engelliyorsa veya birkaç haftada düzelmiyorsa doktora başvurun. Ani şiddetli ağrı ya da ateş eşlik ederse beklemeyin. | [NHS · Bel ve sırt ağrısı](https://www.nhs.uk/conditions/back-pain/) |
| back_alarm | warnings | Bel ağrısına iki bacakta güçsüzlük, genital bölgede his kaybı veya yeni idrar-dışkı kontrol sorunu eklenirse 112’yi arayın. | [NHS · Bel ve sırt ağrısı](https://www.nhs.uk/conditions/back-pain/) |
| reflux_meals | care | Mide yanması veya reflü benzeri yakınmalarda daha küçük öğünler deneyin; yatmadan önceki üç-dört saatte yemek yemeyin. | [NHS · Reflü yakınmalarında bakım](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) |
| reflux_avoid | avoid | Yakınmanızı artırdığını bildiğiniz yiyecek ve içeceklerden kaçının; reçeteli ilacınızı kendi kendinize bırakmayın. | [NHS · Reflü yakınmalarında bakım](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) |
| reflux_help | doctor | Mide yanması çoğu gün oluyorsa, yiyecekler boğazınıza takılıyorsa veya açıklanamayan kilo kaybınız varsa doktora başvurun. | [NHS · Reflü yakınmalarında bakım](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) |
| dental_soft | care | Diş hekimini beklerken yumuşak gıdalar tercih edin; çok sıcak veya soğuk yiyeceklerden kaçının. Bu, diş tedavisinin yerine geçmez. | [NHS · Diş apsesi](https://www.nhs.uk/conditions/dental-abscess/) |
| dental_help | doctor | Diş apsesi olasılığı varsa gecikmeden diş hekimine başvurun; kendiliğinden geçmesini beklemeyin. | [NHS · Diş apsesi](https://www.nhs.uk/conditions/dental-abscess/) |
| mental_support | care | Kaygı yaşıyorsanız duygularınızı güvendiğiniz biriyle veya bir sağlık uzmanıyla paylaşmak yardımcı olabilir. | [NHS · Kaygı için destek](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/) |
| mental_help | doctor | Kaygıyla baş etmekte zorlanıyorsanız veya kendi denedikleriniz yardımcı olmuyorsa bir sağlık uzmanından destek alın. | [NHS · Kaygı için destek](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/) |
| palpitation_help | doctor | Çarpıntı tekrarlıyorsa, sıklaşıyorsa veya birkaç dakikadan uzun sürüyorsa doktor değerlendirmesi alın. | [NHS · Çarpıntı](https://www.nhs.uk/symptoms/heart-palpitations/) |
| palpitation_alarm | warnings | Çarpıntıyla birlikte göğüs ağrısı, nefes darlığı veya bayılma olursa 112’yi arayın; bunları yalnızca kaygıya bağlamayın. | [NHS · Çarpıntı](https://www.nhs.uk/symptoms/heart-palpitations/) |
| dry_eye_break | care | Göz kuruluğu hissediyorsanız ekran kullanırken gözlerinizi dinlendirmek için ara verin; kuru, tozlu ve dumanlı ortamlarda uzun kalmayın. | [NHS · Göz kuruluğu](https://www.nhs.uk/symptoms/dry-eyes/) |
| lid_avoid | avoid | Kirpik diplerinde kabuklanma ve göz kapağı yakınmaları varken göz makyajı ve kontakt lens kullanmayın; düzelmiyorsa göz hekimine danışın. | [NHS · Göz kapağı bakımı](https://www.nhs.uk/conditions/blepharitis/) |
| ear_avoid | avoid | Kulağınızın içine parmağınızı veya kulak çubuğu sokmayın. Kulak yakınmaları varken su ve şampuan kaçırmamaya çalışın. | [NHS · Kulak yakınmaları](https://www.nhs.uk/conditions/ear-infections/) |
| ear_help | doctor | Kulak ağrısı üç günde düzelmezse değerlendirme alın; kulak çevresinde şişlik, akıntı veya yeni işitme kaybında gecikmeyin. | [NHS · Kulak yakınmaları](https://www.nhs.uk/conditions/ear-infections/) |
| vaginal_avoid | avoid | Vajinal yakınmalar varken vajina içine yıkama yapmayın; parfümlü genital ürünlerden kaçının. | [NHS · Vajinal yakınmalarda bakım](https://www.nhs.uk/conditions/vaginitis/) |
| vaginal_help | doctor | Yakınma ilk kez oluyorsa, akıntı size göre alışılmadıksa veya yakınmalar düzelmiyorsa doktora danışın. Ateş veya alt karın ağrısı eşlik ederse başvuruyu geciktirmeyin. | [NHS · Vajinal yakınmalarda bakım](https://www.nhs.uk/conditions/vaginitis/) |
| vulvar_care | care | Dış genital bölgede ağrı varsa bol, pamuklu iç çamaşırı tercih etmek ve uzun süre aynı pozisyonda oturmamak rahatlatabilir; bu, ağrının nedenini belirlemez. | [NHS · Dış genital bölge ağrısı](https://www.nhs.uk/conditions/vulvodynia/) |
| vulvar_help | doctor | Dış genital bölge ağrısı geçmiyor veya tekrarlıyorsa doktor değerlendirmesi alın. | [NHS · Dış genital bölge ağrısı](https://www.nhs.uk/conditions/vulvodynia/) |
| prostate_help | doctor | İdrara başlamakta zorlanma veya zayıf akım için doktora danışın; bunu otomatik olarak prostat büyümesine bağlamayın. İdrar yapamıyorsanız acil yardım alın. | [NHS · Prostat ve idrar yakınmaları](https://www.nhs.uk/conditions/enlarged-prostate/) |
| gastritis_help | doctor | Mide ağrısı veya hazımsızlık bir haftayı geçerse, kötüleşirse ya da tekrarlarsa doktora başvurun. Sürekli kusma, yutma sorunu veya açıklanamayan kilo kaybında gecikmeyin. | [NHS · Gastrit: yardım alma](https://www.nhs.uk/conditions/gastritis/) |

## Aşama testleri

| Aşama | Test | Başarısız / hata | Kayıt |
|---|---:|---:|---|
| advice_stage_01_eight_scenarios | 390 | 1 / 0 | [JSON](migration_reports/expansion_102/advice_stage_01_eight_scenarios.json) |
| advice_stage_01_fixed | 390 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_01_fixed.json) |
| advice_stage_02_groups | 390 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_02_groups.json) |
| advice_stage_03_ui_and_evidence | 393 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_03_ui_and_evidence.json) |
| advice_stage_04_remaining_groups | 393 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_04_remaining_groups.json) |
| advice_stage_05_final_selection | 396 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_05_final_selection.json) |
| advice_stage_06_preservation | 397 | 0 / 0 | [JSON](migration_reports/expansion_102/advice_stage_06_preservation.json) |

İlk koşuda “başım dönmüyor” olumsuz çekiminin eksikliği bulundu; açık eşleştirme eklenip aynı test yeniden çalıştırıldı. İlk başarısız kayıt silinmedi. Aşama günlüklerindeki `verified: 102` alanı eski belirti bilgi tabanını ifade eder; 102 hastalık için bakım doğrulaması anlamına gelmez.

Son tam doğrulama: **397 test; 0 başarısız, 0 hata**. Yerel gerçek HTTP: 6 senaryo / 21 tur. [Tam doğrulama](migration_reports/validation_102.json).
İstenen sekiz senaryonun çok turlu örnekleri: **8 senaryo / 17 tur**. [Yanıtlar ve gözlemler](migration_reports/advice_conversations.json).
DOM oluşturma regresyonu, önerinin iki kez gösterilmemesini, ayrı kaynak bağlantılarını ve acil çağrı bağlantısını denetler. Bu, gerçek tarayıcıda görsel ekran karşılaştırması değildir.

## 102 kaydın bakım envanteri

| Hastalık | Durum | Yeni ilişkili kurallar |
|---|---|---|
| Akne (`acne`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Aktinik keratoz (`actinic keratosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Akut bronşiolit (`acute bronchiolitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Akut bronşit (`acute bronchitis`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | — |
| Akut orta kulak iltihabı (`acute otitis media`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | ear_avoid, ear_help |
| Akut sinüzit (`acute sinusitis`) | Mevcut NHS hastalık kaydında bakım bilgisi | — |
| Alerji (`allergy`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kaygı bozukluğu (`anxiety`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | mental_support, mental_help |
| Astım (`asthma`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | — |
| İyi huylu prostat büyümesi (`benign prostatic hyperplasia (bph)`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | prostate_help |
| Göz kapağı iltihabı (`blepharitis`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | lid_avoid |
| Bursit (`bursitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Karpal tünel sendromu (`carpal tunnel syndrome`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Şalazyon (`chalazion`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Safra kesesi iltihabı (`cholecystitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kronik sırt ağrısı (`chronic back pain`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | back_active |
| Kronik kabızlık (`chronic constipation`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| KOAH (`chronic obstructive pulmonary disease (copd)`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kronik orta kulak iltihabı (`chronic otitis media`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kronik sinüzit (`chronic sinusitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Soğuk algınlığı (`common cold`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | — |
| Konjonktivit (`conjunctivitis`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | eye_cool, eye_avoid, eye_help |
| Alerjik konjonktivit (`conjunctivitis due to allergy`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | eye_cool, eye_avoid, eye_help |
| Viral konjonktivit (`conjunctivitis due to virus`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | eye_cool, eye_avoid, eye_help |
| Temas dermatiti (`contact dermatitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Sistit (`cystitis`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | urinary_avoid, urinary_fluids, urinary_help |
| Dejeneratif disk hastalığı (`degenerative disc disease`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | back_active |
| Diş çürüğü (`dental caries`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Depresyon (`depression`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Pişik (`diaper rash`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Divertikülit (`diverticulitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Divertiküloz (`diverticulosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Nedeni belirlenmemiş göz kuruluğu (`dry eye of unknown cause`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | dry_eye_break |
| Kulak kiri tıkanıklığı (`ear wax impaction`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Egzama (`eczema`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Yemek borusu iltihabı (`esophagitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Östaki tüpü işlev bozukluğu (`eustachian tube dysfunction (ear disorder)`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Fibromiyalji (`fibromyalgia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Grip (`flu`) | Mevcut NHS hastalık kaydında bakım bilgisi | — |
| Saç mantarı enfeksiyonu (`fungal infection of the hair`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Deri mantarı enfeksiyonu (`fungal infection of the skin`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Safra taşı (`gallstone`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Ganglion kisti (`ganglion cyst`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Gastrit (`gastritis`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | gastritis_help |
| Gastroözofageal reflü (`gastroesophageal reflux disease (gerd)`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | reflux_meals, reflux_avoid, reflux_help |
| Gut (`gout`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Diş eti hastalığı (`gum disease`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Hemoroid (`hemorrhoids`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Disk fıtığı (`herniated disk`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | back_active |
| Mide fıtığı (`hiatal hernia`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | reflux_meals, reflux_avoid, reflux_help |
| Kan şekeri düşüklüğü (`hypoglycemia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| İmpetigo (`impetigo`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Enfeksiyöz gastroenterit (`infectious gastroenteritis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Tırnak batması (`ingrown toe nail`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kasık fıtığı (`inguinal hernia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Demir eksikliği anemisi (`iron deficiency anemia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| İrritabl bağırsak sendromu (`irritable bowel syndrome`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Nedeni belirlenmemiş kaşıntı (`itching of unknown cause`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Böbrek taşı (`kidney stone`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| İç kulak iltihabı (labirentit) (`labyrinthitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Larenjit (`laryngitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Lipom (`lipoma`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Migren (`migraine`) | Mevcut NHS hastalık kaydında bakım bilgisi | — |
| Molluskum kontagiozum (`molluscum contagiosum`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Kas spazmı (`muscle spasm`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Nevralji (`neuralgia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Enfeksiyon dışı gastroenterit (`noninfectious gastroenteritis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Tırnak mantarı (`onychomycosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Ağızda pamukçuk (`oral thrush (yeast infection)`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Osteoartrit (`osteoarthritis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Dış kulak iltihabı (`otitis externa (swimmer's ear)`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | ear_avoid, ear_help |
| Orta kulak iltihabı (`otitis media`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | ear_avoid, ear_help |
| Panik bozukluğu (`panic disorder`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | mental_support, mental_help |
| Periferik sinir bozukluğu (`peripheral nerve disorder`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Zatürre (`pneumonia`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | — |
| Prostatit (`prostatitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Sedef hastalığı (`psoriasis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Böbrek enfeksiyonu (piyelonefrit) (`pyelonephritis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Romatoid artrit (`rheumatoid arthritis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Rozasea (`rosacea`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Siyatik (`sciatica`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | back_active |
| Mevsimsel alerji (saman nezlesi) (`seasonal allergies (hay fever)`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Sebase kist (`sebaceous cyst`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Seboreik dermatit (`seborrheic dermatitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Seboreik keratoz (`seborrheic keratosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Sinüs bradikardisi (`sinus bradycardia`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Omurga kanalında daralma (`spinal stenosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Spondiloz (`spondylosis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Burkulma veya zorlanma (`sprain or strain`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Streptokokal boğaz enfeksiyonu (`strep throat`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Arpacık (`stye`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Tendinit (`tendinitis`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Gerilim tipi baş ağrısı (`tension headache`) | Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi | — |
| Diş apsesi (`tooth abscess`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | dental_soft, dental_help |
| Diş hastalığı (`tooth disorder`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| İdrar yolu enfeksiyonu (`urinary tract infection`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | urinary_avoid, urinary_fluids, urinary_help |
| İdrar yolu tıkanıklığı (`urinary tract obstruction`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Vajinal mantar enfeksiyonu (`vaginal yeast infection`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Vajinit (`vaginitis`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | vaginal_avoid, vaginal_help |
| Varikosel (`varicocele of the testicles`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Viral döküntü (`viral exanthem`) | Hastalığa özel bakım bu aşamada doğrulanmadı | — |
| Vulvodini (`vulvodynia`) | Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi | vulvar_care, vulvar_help |

## Hastalığa özel bakım eklenmeyen kayıtlar

Aşağıdaki liste; yalnız başvuru bilgisi olanları ve bakım kaynağı bu aşamada doğrulanmayanları içerir. Bu kayıtların kaynaklı belirti bilgisi korunmuştur. İlgili belirtiler ayrıca biliniyorsa ortak belirti önerileri uygulanabilir; bu, bu hastalığa özel bakım sayılmaz.

- Akne (`acne`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Aktinik keratoz (`actinic keratosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Cilt görüntüsü veya metinden kanser tanısı konmaz.
- Akut bronşiolit (`acute bronchiolitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Yaş bilinmeden erişkine özgü hastalık gibi sunulmaz.
- Akut bronşit (`acute bronchitis`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Alerji (`allergy`): Hastalığa özel bakım bu aşamada doğrulanmadı. Genel sınıftır; belirli bir alerjen veya alerji alt türü varsayılmaz.
- Astım (`asthma`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- İyi huylu prostat büyümesi (`benign prostatic hyperplasia (bph)`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Belirtiler prostat büyümesini kanıtlamaz; cinsiyet veya anatomi tahmin edilmez.
- Bursit (`bursitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ateşli ve şiddetli şiş eklem yalnız bursite bağlanmaz.
- Karpal tünel sendromu (`carpal tunnel syndrome`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Şalazyon (`chalazion`): Hastalığa özel bakım bu aşamada doğrulanmadı. Arpacıkla yalnız sohbet üzerinden kesin ayırt edilmez.
- Safra kesesi iltihabı (`cholecystitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak akut kolesistiti açıklar; modelin genel etiketinden kronik alt tür çıkarılmaz.
- Kronik kabızlık (`chronic constipation`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tek kabızlık mesajından kronik olduğu varsayılmaz.
- KOAH (`chronic obstructive pulmonary disease (copd)`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tek akut öksürükten KOAH sonucu çıkarılmaz; tanı için solunum testleri gerekir.
- Kronik orta kulak iltihabı (`chronic otitis media`): Hastalığa özel bakım bu aşamada doğrulanmadı. Süre ve tekrarlama bilinmeden kronik olduğu varsayılmaz.
- Kronik sinüzit (`chronic sinusitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Akut ve kronik sınıflar süre bilgisi olmadan eşitlenmez.
- Soğuk algınlığı (`common cold`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Temas dermatiti (`contact dermatitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Diş çürüğü (`dental caries`): Hastalığa özel bakım bu aşamada doğrulanmadı. Diş hekimi incelemesi gerekir.
- Depresyon (`depression`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Pişik (`diaper rash`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak bebeklerdeki pişiği açıklar; yaş ve yerleşim varsayılmaz.
- Divertikülit (`diverticulitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Divertiküloz (`diverticulosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Belirtisiz durum semptomdan saptanmaz. Önceden saptanmış divertikül bağlamı sorulur; divertikülit ile aynı sayılmaz.
- Kulak kiri tıkanıklığı (`ear wax impaction`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Egzama (`eczema`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak atopik egzama örneğidir; diğer dermatitler aynı kabul edilmez.
- Yemek borusu iltihabı (`esophagitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Yutamama ve acil göğüs bulguları önce değerlendirilir.
- Östaki tüpü işlev bozukluğu (`eustachian tube dysfunction (ear disorder)`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Fibromiyalji (`fibromyalgia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tek bölgedeki ağrı yaygın ağrı olarak varsayılmaz.
- Saç mantarı enfeksiyonu (`fungal infection of the hair`): Hastalığa özel bakım bu aşamada doğrulanmadı. Saçlı deri ve sakal alt türleri kendiliğinden aynı tanı olarak seçilmez.
- Deri mantarı enfeksiyonu (`fungal infection of the skin`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak dermatofit enfeksiyonlarını açıklar; tüm mantar etkenleri eşitlenmez.
- Safra taşı (`gallstone`): Hastalığa özel bakım bu aşamada doğrulanmadı. Belirtisiz taşlar bu sohbetle saptanamaz.
- Ganglion kisti (`ganglion cyst`): Hastalığa özel bakım bu aşamada doğrulanmadı. Her el bileği kitlesi ganglion değildir.
- Gastrit (`gastritis`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Sadece bulantıdan gastrit sonucu çıkarılmaz.
- Gut (`gout`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ateşli sıcak eklem enfeksiyon açısından da değerlendirilmelidir.
- Diş eti hastalığı (`gum disease`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Hemoroid (`hemorrhoids`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kanama otomatik olarak hemoroide bağlanmaz.
- Kan şekeri düşüklüğü (`hypoglycemia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- İmpetigo (`impetigo`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Enfeksiyöz gastroenterit (`infectious gastroenteritis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak viral alt türü açıklar; bütün enfeksiyon etkenleri aynı sayılmaz.
- Tırnak batması (`ingrown toe nail`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Kasık fıtığı (`inguinal hernia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Yeni, ağrılı veya kötüleşen kitle sağlık değerlendirmesi gerektirir.
- Demir eksikliği anemisi (`iron deficiency anemia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- İrritabl bağırsak sendromu (`irritable bowel syndrome`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kanama veya belirgin kilo kaybı IBS olarak geçiştirilmez.
- Nedeni belirlenmemiş kaşıntı (`itching of unknown cause`): Hastalığa özel bakım bu aşamada doğrulanmadı. Bu sınıf nedenin bilinmediğini ifade eder; alerji ya da enfeksiyon olarak yeniden adlandırılmaz.
- Böbrek taşı (`kidney stone`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- İç kulak iltihabı (labirentit) (`labyrinthitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Larenjit (`laryngitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ateş yalnız çocuklara ilişkin kaynak bölümünde yer alır; genel erişkin belirtisi olarak eklenmedi.
- Lipom (`lipoma`): Hastalığa özel bakım bu aşamada doğrulanmadı. Her cilt altı kitle lipom sayılmaz.
- Molluskum kontagiozum (`molluscum contagiosum`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Kas spazmı (`muscle spasm`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Nevralji (`neuralgia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Genel sınıf trigeminal nevraljiyle kendiliğinden eşitlenmez.
- Enfeksiyon dışı gastroenterit (`noninfectious gastroenteritis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ateşin yokluğu enfeksiyon dışı neden kanıtı sayılmaz. İlaç veya kimyasal maruziyetinde güvenlik akışı önceliklidir.
- Tırnak mantarı (`onychomycosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Ağızda pamukçuk (`oral thrush (yeast infection)`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Osteoartrit (`osteoarthritis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Periferik sinir bozukluğu (`peripheral nerve disorder`): Hastalığa özel bakım bu aşamada doğrulanmadı. Genel model sınıfından tek bir sinir, neden veya nöropati alt türü seçilmez.
- Zatürre (`pneumonia`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Prostatit (`prostatitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Prostat anatomisi kullanıcı adına varsayılmaz.
- Sedef hastalığı (`psoriasis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Böbrek enfeksiyonu (piyelonefrit) (`pyelonephritis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Belirtiler muayene ve idrar incelemesinin yerine geçmez.
- Romatoid artrit (`rheumatoid arthritis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Belirtiler romatoid artrit tanısını doğrulamaz.
- Rozasea (`rosacea`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Mevsimsel alerji (saman nezlesi) (`seasonal allergies (hay fever)`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Sebase kist (`sebaceous cyst`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak epidermoid ve pilar kist için bu adın kullanılabildiğini belirtir; histolojik alt tür seçilmez.
- Seboreik dermatit (`seborrheic dermatitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Seboreik keratoz (`seborrheic keratosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Fotoğrafsız veya muayenesiz iyi huylu olduğu kesin söylenmez.
- Sinüs bradikardisi (`sinus bradycardia`): Hastalığa özel bakım bu aşamada doğrulanmadı. Çarpıntı hızlı kalp atımıyla ya da ölçülmüş yavaş ritimle otomatik eşitlenmez; ritim değerlendirmesi gerekir.
- Omurga kanalında daralma (`spinal stenosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kanal daralması metinle doğrulanmaz.
- Spondiloz (`spondylosis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak boyun alt türünü açıklar; model etiketinden omurga seviyesi kesin atanmaz.
- Burkulma veya zorlanma (`sprain or strain`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kırık ya da ciddi yaralanma bu sohbetle dışlanmaz.
- Streptokokal boğaz enfeksiyonu (`strep throat`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Arpacık (`stye`): Hastalığa özel bakım bu aşamada doğrulanmadı. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Tendinit (`tendinitis`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ağrının yeri ve muayene olmadan belirli tendon tanısı konmaz.
- Gerilim tipi baş ağrısı (`tension headache`): Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi. Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.
- Diş hastalığı (`tooth disorder`): Hastalığa özel bakım bu aşamada doğrulanmadı. Genel sınıftan belirli bir diş hastalığı sonucu çıkarılmaz.
- İdrar yolu tıkanıklığı (`urinary tract obstruction`): Hastalığa özel bakım bu aşamada doğrulanmadı. Kaynak idrar retansiyonunu açıklar; her retansiyon tıkanıklık değildir ve neden muayenesiz seçilmez.
- Vajinal mantar enfeksiyonu (`vaginal yeast infection`): Hastalığa özel bakım bu aşamada doğrulanmadı. Diğer vajinit nedenleri değerlendirilmelidir.
- Varikosel (`varicocele of the testicles`): Hastalığa özel bakım bu aşamada doğrulanmadı. Ani şiddetli testis ağrısı bu kayda dayanarak açıklanamaz.
- Viral döküntü (`viral exanthem`): Hastalığa özel bakım bu aşamada doğrulanmadı. Her döküntü viral kabul edilmez.

## Değiştirilen ve eklenen dosyalar

- Yeni: `health_recommendations.py`, `health_recommendations.json`, `health_recommendations_coverage.json`, `reviewed_advice_batches.py`.
- Sohbet: `conversation.py`; küçük olumsuz çekim düzeltmesi: `turkish_nlp.py`.
- Sunum: yalnız `static/app.js`; mevcut CSS ve şablon değişmedi.
- Testler: `test_health_recommendations.py`, `test_recommendation_render.py`.
- Bütünlük: `asset_integrity.py`, `test_medicines.py`, `validate_migration_102.py`, `migration_reports/recommendation_ui_changes.json`; eski manifestler değiştirilmeden önceki göz düzeltmesi ile yeni onaylı sunum değişikliğinin özet zinciri kontrol edilir.
- Rapor: `build_recommendation_report.py`, `HEALTH_RECOMMENDATIONS_REPORT.md`, aşama ve sohbet kayıtları; README bağlantısı.

## Korunanlar

Logistic Regression yeniden eğitilmedi. 102 hastalık kataloğu, model dosyaları, veri setleri, NHS içerikleri, ilaç akışı ve eski arşivlere yazılmadı. Türkçe algılamanın yalnız açık “başım dönmüyor” olumsuz çekimi tamamlandı. Akıllı soru seçimi ve sohbet belleği korunuyor.
Başlangıçta alınan özetler, NHS dosyaları/102 katalog/güvenlik kuralları ve CSS için otomatik testte kontrol ediliyor. Mevcut model/veri/arşiv bütünlük denetimi 79 dosyayı doğruluyor; statik JS değişikliği önceki manifestlere bağlı ayrı kayıtta açıklanıyor.

## Çalıştırma

```powershell
python -B health_web/validate_migration_102.py
python -B health_web/build_recommendation_report.py
python -B health_web/app.py
```

Uygulama: http://127.0.0.1:5000. Çalışan Flask sürecini yeniden başlatın; tarayıcıda Ctrl+F5 kullanın.
