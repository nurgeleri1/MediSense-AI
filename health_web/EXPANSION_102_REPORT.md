# MediSense AI: 102 hastalık kaynak ve takip sorusu genişletmesi

Kontrol tarihi: 18 Ekim 2026.

Kaynak içeriği incelenen: **102/102**. Eksik veya kaynak doğrulaması bekleyen: **0**.
İlk 18 hastalığın özgün uyumluluk kuralları ve dosyası korundu; açıklama ve kaynak metadata eksikleri ayrı katalogda tamamlandı. Kalan 84 kayıt eklendi.

## Doğrulamanın kapsamı

NHS, CDC, MedlinePlus/NLM, NIDDK, Cleveland Clinic ve Mayo Clinic sayfaları açılıp açıklama, belirtiler ve soru ilişkileri incelendi. Her kayıtta URL, kontrol tarihi, kısa Türkçe özet, kaynak ilişkisi, ayırt edici belirti ve soru bulunur. Sentetik eğitim sıklıkları tıbbi kaynak olarak kullanılmadı. İnceleme klinisyen onayı veya klinik doğruluk değerlendirmesi değildir.
Geniş veya nedeni bilinmeyen model sınıflarının kaynak kapsamı aşağıda ayrıca belirtilir. Bir alt tipe ait kaynak bütün alt tiplerin aynı olduğu anlamına gelmez. Kaynakta anılmayan belirti başka bir hastalık için kesin negatif sayılamaz. Bu kayıtlar tüm olası belirtilerin veya güvenlik durumlarının eksiksiz listesi değildir.

## Uygulanan davranış

- 102 LR adayı kaynak uyumluluğuyla değerlendirilir; ham model skoru değişmez. Gösterim kaynak desteği katmanı, bildirilen ilişkili belirtilerin sayısı ve eşitlikte LR sırasını kullanır. Bu sayım klinik ağırlık veya hastalık olasılığı değildir.
- En fazla üç desteklenen aday gösterilir. Bilgi eksikse uygun soru sorulur; liste desteksiz adaylarla doldurulmaz.
- Takip soruları gösterilen adayların kaynaklı sorularından seçilir. Henüz desteklenen aday yoksa ilk üç ilişkili adayın eksik ayırt edici bilgisi netleştirilir. Soru açıklamasında yalnızca gerçek kaynak ilişkisi olan hastalıklar adlandırılır. Dokümantasyon kapsamını ayıran sorular önceliklendirilir; bu klinik bilgi kazanımı ölçümü değildir.
- Evet, Hayır ve Emin değilim ayrı saklanır; önceki gözlemler korunur. Bilinmeyenler yok sayılmaz. Normal takip sorusu sınırı beştir; aynı soru tekrarlanmaz, kullanıcı erken bitirebilir.
- Göz, baş, karın, boğaz, göğüs, cilt ve idrar günlük ifadeleri ile olumsuzluklar genişletildi. Yer belirsizliğinde belirti uydurulmaz. Elektrik çarpar gibi ağrı benzetmesi belirsizlik ifadesinden ayrılır.
- Yeni acil kontroller: ani dil/dudak/boğaz şişmesi, eşlik eden ciddi bulgularla kan kusma, göğüs baskısı ve eşlik eden bulgular, idrar yapamama. Mevcut inme, göğüs/solunum, yutma ve ilaç güvenlik kontrolleri korunur. Acil akış ilaç sorusu ve sıralamadan önce çalışır.
- Eski NHS açıklamaları önceliklidir; bulunmazsa doğrulanmış yeni katalog açıklaması kullanılır. Kaynaklı bakım önerisi yoksa eksiklik açıkça söylenir. Yeni hastalık adıyla genel bilgi soruları tahmin akışından ayrılır.

## Grup bazında ilerleme ve testler

Tablo her çalıştırmanın gerçek sonucunu gösterir. Başlangıçtaki sıfır, özgün 18 kuralın yokluğunu değil yeni metadata kataloğundaki inceleme durumunu ifade eder. Başarısız denemeler ve sonraki düzeltmeler silinmedi.

| Aşama | İncelenen kayıt | Test | Başarısız / hata | Kanıt |
|---|---:|---:|---:|---|
| stage_00_language_safety | 0 | 171 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_00_language_safety.json) · [test günlüğü](migration_reports/expansion_102/stage_00_language_safety_tests.txt) |
| stage_01_existing_a | 6 | 171 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_01_existing_a.json) · [test günlüğü](migration_reports/expansion_102/stage_01_existing_a_tests.txt) |
| stage_02_existing_b | 12 | 195 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_02_existing_b.json) · [test günlüğü](migration_reports/expansion_102/stage_02_existing_b_tests.txt) |
| stage_03_existing_c | 18 | 207 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_03_existing_c.json) · [test günlüğü](migration_reports/expansion_102/stage_03_existing_c_tests.txt) |
| stage_04_ent_a | 24 | 219 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_04_ent_a.json) · [test günlüğü](migration_reports/expansion_102/stage_04_ent_a_tests.txt) |
| stage_05_ent_eye | 30 | 231 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_05_ent_eye.json) · [test günlüğü](migration_reports/expansion_102/stage_05_ent_eye_tests.txt) |
| stage_06_eye_digestive | 36 | 243 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_06_eye_digestive.json) · [test günlüğü](migration_reports/expansion_102/stage_06_eye_digestive_tests.txt) |
| stage_07_digestive_b | 42 | 255 | 1 / 0 | [JSON](migration_reports/expansion_102/stage_07_digestive_b.json) · [test günlüğü](migration_reports/expansion_102/stage_07_digestive_b_tests.txt) |
| stage_07_digestive_b_fixed | 48 | 267 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_07_digestive_b_fixed.json) · [test günlüğü](migration_reports/expansion_102/stage_07_digestive_b_fixed_tests.txt) |
| stage_08_digestive_skin | 48 | 267 | 1 / 0 | [JSON](migration_reports/expansion_102/stage_08_digestive_skin.json) · [test günlüğü](migration_reports/expansion_102/stage_08_digestive_skin_tests.txt) |
| stage_08_digestive_skin_fixed | 48 | 267 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_08_digestive_skin_fixed.json) · [test günlüğü](migration_reports/expansion_102/stage_08_digestive_skin_fixed_tests.txt) |
| stage_09_skin_a | 54 | 279 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_09_skin_a.json) · [test günlüğü](migration_reports/expansion_102/stage_09_skin_a_tests.txt) |
| stage_10_skin_b | 60 | 291 | 2 / 0 | [JSON](migration_reports/expansion_102/stage_10_skin_b.json) · [test günlüğü](migration_reports/expansion_102/stage_10_skin_b_tests.txt) |
| stage_10_skin_b_fixed | 60 | 291 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_10_skin_b_fixed.json) · [test günlüğü](migration_reports/expansion_102/stage_10_skin_b_fixed_tests.txt) |
| stage_11_skin_c | 66 | 303 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_11_skin_c.json) · [test günlüğü](migration_reports/expansion_102/stage_11_skin_c_tests.txt) |
| stage_12_musculoskeletal_a | 71 | 313 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_12_musculoskeletal_a.json) · [test günlüğü](migration_reports/expansion_102/stage_12_musculoskeletal_a_tests.txt) |
| stage_13_musculoskeletal_b | 76 | 323 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_13_musculoskeletal_b.json) · [test günlüğü](migration_reports/expansion_102/stage_13_musculoskeletal_b_tests.txt) |
| stage_14_musculoskeletal_c | 81 | 333 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_14_musculoskeletal_c.json) · [test günlüğü](migration_reports/expansion_102/stage_14_musculoskeletal_c_tests.txt) |
| stage_15_neuro_mental_cardiac | 87 | 345 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_15_neuro_mental_cardiac.json) · [test günlüğü](migration_reports/expansion_102/stage_15_neuro_mental_cardiac_tests.txt) |
| stage_16_urinary_a | 93 | 357 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_16_urinary_a.json) · [test günlüğü](migration_reports/expansion_102/stage_16_urinary_a_tests.txt) |
| stage_17_urinary_b | 98 | 367 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_17_urinary_b.json) · [test günlüğü](migration_reports/expansion_102/stage_17_urinary_b_tests.txt) |
| stage_18_dental | 102 | 375 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_18_dental.json) · [test günlüğü](migration_reports/expansion_102/stage_18_dental_tests.txt) |
| stage_19_question_integration | 102 | 375 | 1 / 0 | [JSON](migration_reports/expansion_102/stage_19_question_integration.json) · [test günlüğü](migration_reports/expansion_102/stage_19_question_integration_tests.txt) |
| stage_20_language_questions | 102 | 381 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_20_language_questions.json) · [test günlüğü](migration_reports/expansion_102/stage_20_language_questions_tests.txt) |
| stage_21_all_condition_language | 102 | 381 | 2 / 0 | [JSON](migration_reports/expansion_102/stage_21_all_condition_language.json) · [test günlüğü](migration_reports/expansion_102/stage_21_all_condition_language_tests.txt) |
| stage_22_language_fixed | 102 | 381 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_22_language_fixed.json) · [test günlüğü](migration_reports/expansion_102/stage_22_language_fixed_tests.txt) |
| stage_23_final | 102 | 381 | 1 / 0 | [JSON](migration_reports/expansion_102/stage_23_final.json) · [test günlüğü](migration_reports/expansion_102/stage_23_final_tests.txt) |
| stage_24_final_fixed | 102 | 381 | 0 / 0 | [JSON](migration_reports/expansion_102/stage_24_final_fixed.json) · [test günlüğü](migration_reports/expansion_102/stage_24_final_fixed_tests.txt) |

Ara düzeltmeler: yeni kaynak kapsamıyla eskimiş desteksiz-aday beklentisi güncellendi; eksik pullanma etiketi eklendi; soruya rastgele ikinci hastalık eklenmesini bekleyen test gerçek kaynak ilişkisini denetleyecek şekilde düzeltildi. 102 Türkçe eşleştirme denemesi iki dil sorununu ortaya çıkardı ve bunlar düzeltildi. Son soru metni düzenlemesinde ortaya çıkan yutma güvenliği varsayılan-değer hatası giderildi. Son tam koşu bütün bu kontrolleri içerir.

## Son doğrulama

- Tam otomatik koşu: **381 test, 0 başarısız, 0 hata**. Her hastalık için en az bir Türkçe belirti okuma/uyumluluk testi ve bir kaynaklı takip sorusu testi bulunur (204 kayıt testi). Bunlar yazılım regresyonudur, klinik doğruluk testi değildir.
- Gerçek yerel HTTP: 6 senaryo, 21 kullanıcı turu; Flask giriş noktası ve API korunuyor.
- Gruplar arası ek sohbet denemeleri: 11 senaryo, 33 tur; [tam yanıtlar](migration_reports/expansion_102/conversations.json).
- Bütünlük: 79 korunan dosyanın SHA-256 özeti eşleşti; 16 arşiv kaydı dahil. Model yeniden eğitilmedi, model/veri/arayüz/NHS/ilaç içerikleri ve eski arşivler korundu.
- Önceki ek HTTP smoke denemesi: 6 sohbet, 21 tur geçti; [kayıt](example_conversations.json).

| Grup | İlk yanıttaki adaylar | İlk soru / güvenlik |
|---|---|---|
| respiratory | Grip, Soğuk algınlığı, Streptokokal boğaz enfeksiyonu | Kas ağrısı var mı? Bu soru Grip için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| respiratory_cough | Grip, Soğuk algınlığı, Zatürre | Kas ağrısı var mı? Bu soru Grip için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| neurology | Migren, Grip, Gerilim tipi baş ağrısı | Işığa hassasiyet var mı? Bu soru Migren için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| digestive | Divertikülit, Enfeksiyöz gastroenterit | Sol alt karın ağrısı var mı? Bu soru Divertikülit için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| eye | Konjonktivit, Alerjik konjonktivit, Viral konjonktivit | Göz yakınmanız önce bir gözde başlayıp diğerine geçti mi? Bu soru Viral konjonktivit için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| skin | Viral döküntü, Nedeni belirlenmemiş kaşıntı | Ateş var mı? Bu soru Viral döküntü için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| musculoskeletal | Disk fıtığı, Böbrek enfeksiyonu (piyelonefrit), Dejeneratif disk hastalığı | Karıncalanma var mı? Bu soru Disk fıtığı için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| cardiac_safety | Liste gösterilmedi | Çarpıntıyla birlikte göğüs ağrısı, nefes darlığı veya bayılacak gibi olma var mı? |
| urinary | Sistit, İdrar yolu enfeksiyonu | İdrarda kan var mı? Bu soru İdrar yolu enfeksiyonu için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| dental | Diş hastalığı, Diş eti hastalığı, Diş çürüğü | Dişte renk değişikliği var mı? Bu soru Diş hastalığı, Diş çürüğü için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |
| urgent_drug_switch | Kan şekeri düşüklüğü | Diyabetiniz var mı veya kan şekerini düşüren bir ilaç kullanıyor musunuz? Bu soru Kan şekeri düşüklüğü için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz. |

## Tamamlanan hastalıklar: tam 102 sınıf listesi

Her satırın kaynağı açılarak incelendi. Belirti/soru sayısı klinik doğruluk ölçütü değildir. Ayrıntılı kısa açıklamalar ve soru metinleri aşağıdaki kayıt dökümündedir.

| # | Model sınıfı | Türkçe ad | Belirti / soru | Kaynak ve kontrol tarihi |
|---:|---|---|---:|---|
| 1 | acne | Akne | 3 / 2 | [NHS · Acne](https://www.nhs.uk/conditions/acne/) · 2026-10-18 |
| 2 | actinic keratosis | Aktinik keratoz | 3 / 2 | [NHS · Actinic keratoses](https://www.nhs.uk/conditions/actinic-keratoses/) · 2026-10-18 |
| 3 | acute bronchiolitis | Akut bronşiolit | 5 / 2 | [NHS · Bronchiolitis](https://www.nhs.uk/conditions/bronchiolitis/) · 2026-10-18 |
| 4 | acute bronchitis | Akut bronşit | 2 / 1 | [NHS · Bronchitis](https://www.nhs.uk/conditions/bronchitis/) · 2026-10-18 |
| 5 | acute otitis media | Akut orta kulak iltihabı | 5 / 2 | [NHS · Ear infections](https://www.nhs.uk/conditions/ear-infections/) · 2026-10-18 |
| 6 | acute sinusitis | Akut sinüzit | 3 / 2 | [NHS · Sinusitis](https://www.nhs.uk/conditions/sinusitis-sinus-infection/) · 2026-10-18 |
| 7 | allergy | Alerji | 5 / 2 | [NHS · Allergies](https://www.nhs.uk/conditions/allergies/) · 2026-10-18 |
| 8 | anxiety | Kaygı bozukluğu | 5 / 2 | [NHS · Anxiety fear and panic](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/) · 2026-10-18 |
| 9 | asthma | Astım | 4 / 1 | [NHS · Asthma](https://www.nhs.uk/conditions/asthma/) · 2026-10-18 |
| 10 | benign prostatic hyperplasia (bph) | İyi huylu prostat büyümesi | 4 / 2 | [NHS · Enlarged prostate](https://www.nhs.uk/conditions/enlarged-prostate/) · 2026-10-18 |
| 11 | blepharitis | Göz kapağı iltihabı | 4 / 2 | [NHS · Blepharitis](https://www.nhs.uk/conditions/blepharitis/) · 2026-10-18 |
| 12 | bursitis | Bursit | 4 / 2 | [NHS · Bursitis](https://www.nhs.uk/conditions/bursitis/) · 2026-10-18 |
| 13 | carpal tunnel syndrome | Karpal tünel sendromu | 4 / 2 | [NHS · Carpal tunnel syndrome](https://www.nhs.uk/conditions/carpal-tunnel-syndrome/) · 2026-10-18 |
| 14 | chalazion | Şalazyon | 4 / 2 | [Cleveland Clinic · Chalazion](https://my.clevelandclinic.org/health/diseases/17657-chalazion) · 2026-10-18 |
| 15 | cholecystitis | Safra kesesi iltihabı | 5 / 2 | [NHS · Acute cholecystitis](https://www.nhs.uk/conditions/acute-cholecystitis/) · 2026-10-18 |
| 16 | chronic back pain | Kronik sırt ağrısı | 3 / 2 | [NHS · Back pain](https://www.nhs.uk/conditions/back-pain/) · 2026-10-18 |
| 17 | chronic constipation | Kronik kabızlık | 4 / 2 | [NHS · Constipation](https://www.nhs.uk/conditions/constipation/) · 2026-10-18 |
| 18 | chronic obstructive pulmonary disease (copd) | KOAH | 5 / 2 | [NHS · COPD symptoms](https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/symptoms/) · 2026-10-18 |
| 19 | chronic otitis media | Kronik orta kulak iltihabı | 4 / 2 | [MedlinePlus · Chronic ear infection](https://medlineplus.gov/ency/article/000619.htm) · 2026-10-18 |
| 20 | chronic sinusitis | Kronik sinüzit | 4 / 2 | [MedlinePlus · Sinusitis](https://medlineplus.gov/ency/article/000647.htm) · 2026-10-18 |
| 21 | common cold | Soğuk algınlığı | 8 / 4 | [NHS · Common cold](https://www.nhs.uk/conditions/common-cold/) · 2026-10-18 |
| 22 | conjunctivitis | Konjonktivit | 4 / 3 | [NHS · Conjunctivitis](https://www.nhs.uk/conditions/conjunctivitis/) · 2026-10-18 |
| 23 | conjunctivitis due to allergy | Alerjik konjonktivit | 3 / 2 | [NHS · Conjunctivitis: allergy](https://www.nhs.uk/conditions/conjunctivitis/) · 2026-10-18 |
| 24 | conjunctivitis due to virus | Viral konjonktivit | 4 / 2 | [CDC · Viral pink eye symptoms](https://www.cdc.gov/conjunctivitis/signs-symptoms/index.html) · 2026-10-18 |
| 25 | contact dermatitis | Temas dermatiti | 4 / 2 | [NHS · Contact dermatitis symptoms](https://www.nhs.uk/conditions/contact-dermatitis/symptoms/) · 2026-10-18 |
| 26 | cystitis | Sistit | 4 / 2 | [NHS · UTIs including cystitis](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) · 2026-10-18 |
| 27 | degenerative disc disease | Dejeneratif disk hastalığı | 4 / 2 | [Cleveland Clinic · Degenerative disk disease](https://my.clevelandclinic.org/health/diseases/16912-degenerative-disk-disease) · 2026-10-18 |
| 28 | dental caries | Diş çürüğü | 3 / 2 | [NHS · Tooth decay](https://www.nhs.uk/conditions/tooth-decay/) · 2026-10-18 |
| 29 | depression | Depresyon | 5 / 2 | [NHS · Depression symptoms](https://www.nhs.uk/mental-health/conditions/depression-in-adults/symptoms/) · 2026-10-18 |
| 30 | diaper rash | Pişik | 4 / 2 | [NHS · Nappy rash](https://www.nhs.uk/baby/caring-for-a-newborn/nappy-rash/) · 2026-10-18 |
| 31 | diverticulitis | Divertikülit | 6 / 2 | [NIDDK · Diverticular disease symptoms](https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis/symptoms-causes) · 2026-10-18 |
| 32 | diverticulosis | Divertiküloz | 3 / 2 | [NIDDK · Chronic symptoms of diverticula](https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis/symptoms-causes) · 2026-10-18 |
| 33 | dry eye of unknown cause | Nedeni belirlenmemiş göz kuruluğu | 5 / 2 | [NHS · Dry eyes](https://www.nhs.uk/symptoms/dry-eyes/) · 2026-10-18 |
| 34 | ear wax impaction | Kulak kiri tıkanıklığı | 4 / 2 | [NHS · Earwax build-up](https://www.nhs.uk/conditions/earwax-build-up/) · 2026-10-18 |
| 35 | eczema | Egzama | 4 / 2 | [NHS · Atopic eczema](https://www.nhs.uk/conditions/atopic-eczema/) · 2026-10-18 |
| 36 | esophagitis | Yemek borusu iltihabı | 4 / 2 | [Cleveland Clinic · Esophagitis](https://my.clevelandclinic.org/health/diseases/10138-esophagitis) · 2026-10-18 |
| 37 | eustachian tube dysfunction (ear disorder) | Östaki tüpü işlev bozukluğu | 5 / 2 | [Cleveland Clinic · Eustachian tube dysfunction](https://my.clevelandclinic.org/health/diseases/22527-eustachian-tube-dysfunction) · 2026-10-18 |
| 38 | fibromyalgia | Fibromiyalji | 4 / 2 | [NHS · Fibromyalgia symptoms](https://www.nhs.uk/conditions/fibromyalgia/symptoms/) · 2026-10-18 |
| 39 | flu | Grip | 6 / 4 | [NHS · Flu](https://www.nhs.uk/conditions/flu/) · 2026-10-18 |
| 40 | fungal infection of the hair | Saç mantarı enfeksiyonu | 4 / 2 | [CDC · Ringworm: scalp and beard](https://www.cdc.gov/ringworm/signs-symptoms/index.html) · 2026-10-18 |
| 41 | fungal infection of the skin | Deri mantarı enfeksiyonu | 4 / 2 | [CDC · Ringworm: skin](https://www.cdc.gov/ringworm/signs-symptoms/index.html) · 2026-10-18 |
| 42 | gallstone | Safra taşı | 4 / 2 | [NHS · Gallstones](https://www.nhs.uk/conditions/gallstones/) · 2026-10-18 |
| 43 | ganglion cyst | Ganglion kisti | 3 / 2 | [NHS · Ganglion cyst](https://www.nhs.uk/conditions/ganglion-cyst/) · 2026-10-18 |
| 44 | gastritis | Gastrit | 7 / 2 | [NHS · Gastritis](https://www.nhs.uk/conditions/gastritis/) · 2026-10-18 |
| 45 | gastroesophageal reflux disease (gerd) | Gastroözofageal reflü | 6 / 2 | [NHS · Heartburn and acid reflux](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) · 2026-10-18 |
| 46 | gout | Gut | 4 / 2 | [NHS · Gout](https://www.nhs.uk/conditions/gout/) · 2026-10-18 |
| 47 | gum disease | Diş eti hastalığı | 4 / 2 | [NHS · Gum disease](https://www.nhs.uk/conditions/gum-disease/) · 2026-10-18 |
| 48 | hemorrhoids | Hemoroid | 4 / 2 | [NHS · Piles](https://www.nhs.uk/conditions/piles-haemorrhoids/) · 2026-10-18 |
| 49 | herniated disk | Disk fıtığı | 5 / 2 | [NHS · Slipped disc](https://www.nhs.uk/conditions/slipped-disc/) · 2026-10-18 |
| 50 | hiatal hernia | Mide fıtığı | 5 / 2 | [NHS · Hiatus hernia](https://www.nhs.uk/conditions/hiatus-hernia/) · 2026-10-18 |
| 51 | hypoglycemia | Kan şekeri düşüklüğü | 7 / 2 | [NHS · Low blood sugar](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/) · 2026-10-18 |
| 52 | impetigo | İmpetigo | 4 / 2 | [NHS · Impetigo](https://www.nhs.uk/conditions/impetigo/) · 2026-10-18 |
| 53 | infectious gastroenteritis | Enfeksiyöz gastroenterit | 5 / 2 | [NIDDK · Gastroenteritis symptoms](https://www.niddk.nih.gov/health-information/digestive-diseases/viral-gastroenteritis/symptoms-causes) · 2026-10-18 |
| 54 | ingrown toe nail | Tırnak batması | 3 / 2 | [NHS · Ingrown toenail](https://www.nhs.uk/conditions/ingrown-toenail/) · 2026-10-18 |
| 55 | inguinal hernia | Kasık fıtığı | 2 / 2 | [NHS · Inguinal hernia](https://www.nhs.uk/tests-and-treatments/inguinal-hernia-repair/) · 2026-10-18 |
| 56 | iron deficiency anemia | Demir eksikliği anemisi | 5 / 2 | [NHS · Iron deficiency anaemia](https://www.nhs.uk/conditions/iron-deficiency-anaemia/) · 2026-10-18 |
| 57 | irritable bowel syndrome | İrritabl bağırsak sendromu | 6 / 2 | [NHS · IBS symptoms](https://www.nhs.uk/conditions/irritable-bowel-syndrome-ibs/symptoms/) · 2026-10-18 |
| 58 | itching of unknown cause | Nedeni belirlenmemiş kaşıntı | 2 / 2 | [NHS · Itchy skin](https://www.nhs.uk/symptoms/itchy-skin/) · 2026-10-18 |
| 59 | kidney stone | Böbrek taşı | 5 / 2 | [NHS · Kidney stones](https://www.nhs.uk/conditions/kidney-stones/) · 2026-10-18 |
| 60 | labyrinthitis | İç kulak iltihabı (labirentit) | 6 / 3 | [NHS · Labyrinthitis](https://www.nhs.uk/conditions/labyrinthitis/) · 2026-10-18 |
| 61 | laryngitis | Larenjit | 3 / 1 | [NHS · Laryngitis](https://www.nhs.uk/conditions/laryngitis/) · 2026-10-18 |
| 62 | lipoma | Lipom | 3 / 2 | [NHS · Lipoma](https://www.nhs.uk/conditions/lipoma/) · 2026-10-18 |
| 63 | migraine | Migren | 4 / 2 | [NHS · Migraine](https://www.nhs.uk/conditions/migraine/) · 2026-10-18 |
| 64 | molluscum contagiosum | Molluskum kontagiozum | 3 / 2 | [NHS · Molluscum contagiosum](https://www.nhs.uk/conditions/molluscum-contagiosum/) · 2026-10-18 |
| 65 | muscle spasm | Kas spazmı | 4 / 2 | [Cleveland Clinic · Muscle spasms](https://my.clevelandclinic.org/health/diseases/muscle-spasms-muscle-cramps) · 2026-10-18 |
| 66 | neuralgia | Nevralji | 3 / 2 | [MedlinePlus · Neuralgia](https://medlineplus.gov/ency/article/001407.htm) · 2026-10-18 |
| 67 | noninfectious gastroenteritis | Enfeksiyon dışı gastroenterit | 4 / 2 | [Cleveland Clinic · Gastroenteritis](https://my.clevelandclinic.org/health/articles/gastroenteritis) · 2026-10-18 |
| 68 | onychomycosis | Tırnak mantarı | 3 / 2 | [CDC · Ringworm nail infections](https://www.cdc.gov/ringworm/signs-symptoms/index.html) · 2026-10-18 |
| 69 | oral thrush (yeast infection) | Ağızda pamukçuk | 2 / 1 | [NHS · Oral thrush](https://www.nhs.uk/conditions/oral-thrush-mouth-thrush/) · 2026-10-18 |
| 70 | osteoarthritis | Osteoartrit | 4 / 2 | [NHS · Osteoarthritis symptoms](https://www.nhs.uk/conditions/osteoarthritis/symptoms/) · 2026-10-18 |
| 71 | otitis externa (swimmer's ear) | Dış kulak iltihabı | 4 / 2 | [NHS · Outer ear infections](https://www.nhs.uk/conditions/ear-infections/) · 2026-10-18 |
| 72 | otitis media | Orta kulak iltihabı | 5 / 2 | [NHS · Middle ear infection](https://www.nhs.uk/conditions/ear-infections/) · 2026-10-18 |
| 73 | panic disorder | Panik bozukluğu | 7 / 1 | [NHS · Panic disorder](https://www.nhs.uk/mental-health/conditions/panic-disorder/) · 2026-10-18 |
| 74 | peripheral nerve disorder | Periferik sinir bozukluğu | 4 / 2 | [NHS · Peripheral neuropathy symptoms](https://www.nhs.uk/conditions/peripheral-neuropathy/symptoms/) · 2026-10-18 |
| 75 | pneumonia | Zatürre | 3 / 1 | [NHS · Pneumonia](https://www.nhs.uk/conditions/pneumonia/) · 2026-10-18 |
| 76 | prostatitis | Prostatit | 5 / 2 | [NHS · Prostatitis](https://www.nhs.uk/conditions/prostatitis/) · 2026-10-18 |
| 77 | psoriasis | Sedef hastalığı | 4 / 2 | [NHS · Psoriasis](https://www.nhs.uk/conditions/psoriasis/) · 2026-10-18 |
| 78 | pyelonephritis | Böbrek enfeksiyonu (piyelonefrit) | 7 / 2 | [NHS · Kidney infection](https://www.nhs.uk/conditions/kidney-infection/) · 2026-10-18 |
| 79 | rheumatoid arthritis | Romatoid artrit | 4 / 2 | [NHS · Rheumatoid arthritis symptoms](https://www.nhs.uk/conditions/rheumatoid-arthritis/symptoms/) · 2026-10-18 |
| 80 | rosacea | Rozasea | 3 / 2 | [NHS · Rosacea](https://www.nhs.uk/conditions/rosacea/) · 2026-10-18 |
| 81 | sciatica | Siyatik | 5 / 2 | [NHS · Sciatica](https://www.nhs.uk/conditions/sciatica/) · 2026-10-18 |
| 82 | seasonal allergies (hay fever) | Mevsimsel alerji (saman nezlesi) | 7 / 2 | [NHS · Hay fever](https://www.nhs.uk/conditions/hay-fever/) · 2026-10-18 |
| 83 | sebaceous cyst | Sebase kist | 3 / 2 | [NHS · Skin cyst types](https://www.nhs.uk/conditions/skin-cyst/) · 2026-10-18 |
| 84 | seborrheic dermatitis | Seboreik dermatit | 4 / 2 | [Mayo Clinic · Seborrheic dermatitis](https://www.mayoclinic.org/diseases-conditions/seborrheic-dermatitis/symptoms-causes/syc-20352710) · 2026-10-18 |
| 85 | seborrheic keratosis | Seboreik keratoz | 3 / 2 | [Cleveland Clinic · Seborrheic keratosis](https://my.clevelandclinic.org/health/diseases/21721-seborrheic-keratosis) · 2026-10-18 |
| 86 | sinus bradycardia | Sinüs bradikardisi | 4 / 2 | [Cleveland Clinic · Sinus bradycardia](https://my.clevelandclinic.org/health/diseases/22473-sinus-bradycardia) · 2026-10-18 |
| 87 | spinal stenosis | Omurga kanalında daralma | 4 / 2 | [Cleveland Clinic · Spinal stenosis](https://my.clevelandclinic.org/health/diseases/17499-spinal-stenosis) · 2026-10-18 |
| 88 | spondylosis | Spondiloz | 4 / 2 | [NHS · Cervical spondylosis](https://www.nhs.uk/conditions/cervical-spondylosis/) · 2026-10-18 |
| 89 | sprain or strain | Burkulma veya zorlanma | 5 / 2 | [NHS · Sprains and strains](https://www.nhs.uk/conditions/sprains-and-strains/) · 2026-10-18 |
| 90 | strep throat | Streptokokal boğaz enfeksiyonu | 5 / 2 | [CDC · About Strep Throat](https://www.cdc.gov/group-a-strep/about/strep-throat.html) · 2026-10-18 |
| 91 | stye | Arpacık | 4 / 2 | [NHS · Stye](https://www.nhs.uk/conditions/stye/) · 2026-10-18 |
| 92 | tendinitis | Tendinit | 4 / 2 | [NHS · Tendonitis](https://www.nhs.uk/conditions/tendonitis/) · 2026-10-18 |
| 93 | tension headache | Gerilim tipi baş ağrısı | 2 / 1 | [NHS · Tension headaches](https://www.nhs.uk/conditions/tension-headaches/) · 2026-10-18 |
| 94 | tooth abscess | Diş apsesi | 5 / 2 | [NHS · Dental abscess](https://www.nhs.uk/conditions/dental-abscess/) · 2026-10-18 |
| 95 | tooth disorder | Diş hastalığı | 3 / 2 | [MedlinePlus · Tooth disorders](https://medlineplus.gov/toothdisorders.html) · 2026-10-18 |
| 96 | urinary tract infection | İdrar yolu enfeksiyonu | 5 / 2 | [NHS · Urinary tract infections](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) · 2026-10-18 |
| 97 | urinary tract obstruction | İdrar yolu tıkanıklığı | 4 / 2 | [NIDDK · Urinary retention symptoms and causes](https://www.niddk.nih.gov/health-information/urologic-diseases/urinary-retention/symptoms-causes) · 2026-10-18 |
| 98 | vaginal yeast infection | Vajinal mantar enfeksiyonu | 4 / 2 | [NHS · Thrush](https://www.nhs.uk/conditions/thrush-in-men-and-women/) · 2026-10-18 |
| 99 | vaginitis | Vajinit | 4 / 2 | [NHS · Vaginitis](https://www.nhs.uk/conditions/vaginitis/) · 2026-10-18 |
| 100 | varicocele of the testicles | Varikosel | 3 / 2 | [Cleveland Clinic · Varicocele](https://my.clevelandclinic.org/health/diseases/15239-varicocele of the testicles) · 2026-10-18 |
| 101 | viral exanthem | Viral döküntü | 4 / 2 | [Cleveland Clinic · Viral exanthem rash](https://my.clevelandclinic.org/health/diseases/22510-viral-exanthem-rash) · 2026-10-18 |
| 102 | vulvodynia | Vulvodini | 3 / 2 | [NHS · Vulvodynia](https://www.nhs.uk/conditions/vulvodynia/) · 2026-10-18 |

## Eksik kalan hastalıklar

Yok. 102 sınıfın tamamında incelenmiş temel kaynak kaydı var.

## Kaynak doğrulaması bekleyen hastalıklar

Yok. Bu durum kaynak kontrolünün tamamlandığını belirtir; klinik uzman incelemesinin yapıldığını belirtmez.

## Kayıt ayrıntıları ve kapsam sınırları

### 1. Akne — `acne`

Akne ciltte sivilceler, siyah veya beyaz noktalar ve bazen ağrılı derin şişliklerle görülebilir. Cilt yağlanması eşlik edebilir.

**Temel belirtiler:** Sivilce, Ciltte yağlanma, Ciltte ağrılı derin şişlik.
**Ayırt edici bilgiler:** Sivilce.
**Takip soruları:** Ciltte yağlanma var mı? / Ciltte ağrılı derin şişlik var mı?
**Kaynak:** [NHS · Acne](https://www.nhs.uk/conditions/acne/) (kontrol: 2026-10-18)

### 2. Aktinik keratoz — `actinic keratosis`

Aktinik keratoz güneş hasarıyla ilişkili kuru ve pürtüklü cilt alanlarıdır. Pullanma ve kaşıntı olabilir; değişen veya kanayan lezyonlar değerlendirilmelidir.

**Temel belirtiler:** Ciltte kuruluk veya pullanma, Kaşıntı, Deride lezyon.
**Ayırt edici bilgiler:** Güneş gören ciltte pürtüklü yama.
**Takip soruları:** Güneş gören ciltte pürtüklü yama var mı? / Kaşıntı var mı?
**Kapsam sınırı:** Cilt görüntüsü veya metinden kanser tanısı konmaz.
**Kaynak:** [NHS · Actinic keratoses](https://www.nhs.uk/conditions/actinic-keratoses/) (kontrol: 2026-10-18)

### 3. Akut bronşiolit — `acute bronchiolitis`

Bronşiolit çoğunlukla iki yaş altındaki çocukları etkileyen göğüs enfeksiyonudur. Öksürük, hızlı veya hırıltılı solunum ve beslenmede güçlük görülebilir.

**Temel belirtiler:** Öksürük, Hızlı nefes alıp verme, Hırıltılı solunum, Yemek yemede güçlük, Burun tıkanıklığı.
**Ayırt edici bilgiler:** Hastanın iki yaşından küçük olması.
**Takip soruları:** Yakınmaları yaşayan kişi iki yaşından küçük mü? / Hırıltılı solunum var mı?
**Kapsam sınırı:** Yaş bilinmeden erişkine özgü hastalık gibi sunulmaz.
**Kaynak:** [NHS · Bronchiolitis](https://www.nhs.uk/conditions/bronchiolitis/) (kontrol: 2026-10-18)

### 4. Akut bronşit — `acute bronchitis`

Akut bronşit hava yollarını etkileyen bir durumdur. Öksürük ön plandadır ve balgam eşlik edebilir. Öksürük tek başına nedeni doğrulamaz.

**Temel belirtiler:** Öksürük, Balgam çıkarma.
**Ayırt edici bilgiler:** Öksürük.
**Takip soruları:** Balgam çıkarma var mı?
**Kaynak:** [NHS · Bronchitis](https://www.nhs.uk/conditions/bronchitis/) (kontrol: 2026-10-18)

### 5. Akut orta kulak iltihabı — `acute otitis media`

Akut orta kulak enfeksiyonunda kulak ağrısı, ateş, işitmede azalma veya kulaktan akıntı görülebilir. Türü kulak muayenesiyle değerlendirilir.

**Temel belirtiler:** Kulak ağrısı, Ateş, İşitme güçlüğü, Kulak akıntısı, Kulakta tıkanıklık hissi.
**Ayırt edici bilgiler:** Kulak ağrısı, Kulak akıntısı, İşitme güçlüğü.
**Takip soruları:** İşitme güçlüğü var mı? / Kulak akıntısı var mı?
**Kapsam sınırı:** Akutluk ve orta kulak yerleşimi yalnız belirtilerle doğrulanmaz.
**Kaynak:** [NHS · Ear infections](https://www.nhs.uk/conditions/ear-infections/) (kontrol: 2026-10-18)

### 6. Akut sinüzit — `acute sinusitis`

Sinüzit sinüslerde şişmedir. Yüz çevresinde ağrı veya basınç, burun tıkanıklığı ve koku almada azalma görülebilir.

**Temel belirtiler:** Yüz ağrısı, Burun tıkanıklığı, Koku alamama.
**Ayırt edici bilgiler:** Yüz ağrısı, Burun tıkanıklığı.
**Takip soruları:** Burun tıkanıklığı var mı? / Yüz ağrısı var mı?
**Kapsam sınırı:** Akut sınıf için uzun süreli yakınmaların varlığı ayrıca değerlendirilir.
**Kaynak:** [NHS · Sinusitis](https://www.nhs.uk/conditions/sinusitis-sinus-infection/) (kontrol: 2026-10-18)

### 7. Alerji — `allergy`

Alerjide bir maddeye tepki olarak hapşırma, burun akıntısı, göz sulanması, kaşıntılı döküntü veya başka belirtiler olabilir. Ani dil veya boğaz şişmesi acil değerlendirilir.

**Temel belirtiler:** Hapşırma, Burun akıntısı, Göz yaşarması, Kaşıntı, Deri döküntüsü.
**Ayırt edici bilgiler:** Yakınma öncesinde bilinen alerjenle temas.
**Takip soruları:** Yakınmanızdan önce alerjiniz olduğunu bildiğiniz bir maddeyle temas ettiniz mi? / Hapşırma var mı?
**Kapsam sınırı:** Genel sınıftır; belirli bir alerjen veya alerji alt türü varsayılmaz.
**Kaynak:** [NHS · Allergies](https://www.nhs.uk/conditions/allergies/) (kontrol: 2026-10-18)

### 8. Kaygı bozukluğu — `anxiety`

Kaygı; endişe, gerginlik ve bazen çarpıntı, terleme veya uyku güçlüğüyle birlikte olabilir. Fiziksel belirtilerin başka nedenleri de vardır; belirli kaygı bozukluğu tanısı konmaz.

**Temel belirtiler:** Kaygı ve sinirlilik, Sürekli endişe, Uykusuzluk, Çarpıntı, Terleme.
**Ayırt edici bilgiler:** Kaygı ve sinirlilik, Sürekli endişe.
**Takip soruları:** Sürekli endişe var mı? / Uykusuzluk var mı?
**Kapsam sınırı:** Genel model etiketi yaygın kaygı bozukluğu olarak yeniden adlandırılmaz.
**Kaynak:** [NHS · Anxiety fear and panic](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/) (kontrol: 2026-10-18)

### 9. Astım — `asthma`

Astım öksürük, hırıltı, nefes darlığı ve göğüste sıkışmaya yol açabilen bir solunum yolu durumudur. Belirtiler zaman içinde değişebilir.

**Temel belirtiler:** Öksürük, Hırıltılı solunum, Soluk almada güçlük, Göğüste sıkışma.
**Ayırt edici bilgiler:** Hırıltılı solunum, Soluk almada güçlük, Göğüste sıkışma.
**Takip soruları:** Hırıltılı solunum var mı?
**Kaynak:** [NHS · Asthma](https://www.nhs.uk/conditions/asthma/) (kontrol: 2026-10-18)

### 10. İyi huylu prostat büyümesi — `benign prostatic hyperplasia (bph)`

İyi huylu prostat büyümesinde idrara başlama güçlüğü, zayıf akım, tam boşaltamama hissi ve gece sık idrara çıkma görülebilir. Prostatın varlığı ve belirtilerin gelişimi varsayılmaz.

**Temel belirtiler:** İdrara başlamada güçlük, İdrar akımında zayıflama, Geceleri sık idrara çıkma, Sık idrara çıkma.
**Ayırt edici bilgiler:** Prostat anatomisinin bulunması.
**Takip soruları:** Prostatınız var mı? Bilmiyorsanız emin değilim diyebilirsiniz. / İdrar akımında zayıflama var mı?
**Kapsam sınırı:** Belirtiler prostat büyümesini kanıtlamaz; cinsiyet veya anatomi tahmin edilmez.
**Kaynak:** [NHS · Enlarged prostate](https://www.nhs.uk/conditions/enlarged-prostate/) (kontrol: 2026-10-18)

### 11. Göz kapağı iltihabı — `blepharitis`

Blefarit göz kapağı kenarlarında tahriş ve iltihaplanmayla ilişkilidir. Kaşıntı, kumlanma, kirpik diplerinde kabuklanma ve sabah kapakların yapışması görülebilir.

**Temel belirtiler:** Gözlerde kaşıntı, Gözde kumlanma hissi, Göz kapağında şişlik, Kirpik diplerinde kabuklanma.
**Ayırt edici bilgiler:** Kirpik diplerinde kabuklanma, Göz kapağında şişlik.
**Takip soruları:** Kirpik diplerinde kabuklanma var mı? / Gözde kumlanma hissi var mı?
**Kaynak:** [NHS · Blepharitis](https://www.nhs.uk/conditions/blepharitis/) (kontrol: 2026-10-18)

### 12. Bursit — `bursitis`

Bursitte eklem çevresindeki sıvı kesecikleri iltihaplanır. Ağrı, hassasiyet, şişlik ve hareketle veya bastırmayla artan ağrı olabilir.

**Temel belirtiler:** Eklem ağrısı, Eklemlerde şişlik, Eklem çevresinde sıcaklık ve hassasiyet, Ağrının ilgili bölgeyi hareket ettirmekle artması.
**Ayırt edici bilgiler:** Eklem ağrısı, Eklemlerde şişlik.
**Takip soruları:** Eklem çevresinde sıcaklık ve hassasiyet var mı? / Ağrının ilgili bölgeyi hareket ettirmekle artması var mı?
**Kapsam sınırı:** Ateşli ve şiddetli şiş eklem yalnız bursite bağlanmaz.
**Kaynak:** [NHS · Bursitis](https://www.nhs.uk/conditions/bursitis/) (kontrol: 2026-10-18)

### 13. Karpal tünel sendromu — `carpal tunnel syndrome`

Karpal tünelde el bileğindeki sinir basısı el ve parmaklarda ağrı, uyuşma veya karıncalanma yapabilir. Kavrama güçlüğü ve gece artan yakınmalar sorulabilir.

**Temel belirtiler:** El veya parmak ağrısı, El ve parmaklarda uyuşma, Karıncalanma, El veya parmakta güçsüzlük.
**Ayırt edici bilgiler:** El ve parmaklarda uyuşma, El veya parmak ağrısı.
**Takip soruları:** El ve parmaklarda uyuşma var mı? / Yakınmanız geceleri artıyor mu?
**Kaynak:** [NHS · Carpal tunnel syndrome](https://www.nhs.uk/conditions/carpal-tunnel-syndrome/) (kontrol: 2026-10-18)

### 14. Şalazyon — `chalazion`

Şalazyon göz kapağındaki yağ bezinin tıkanmasıyla oluşan şişliktir. Başlangıçta hassas olsa da çoğunlukla ağrısızlaşır; büyük olduğunda bulanık görme yapabilir.

**Temel belirtiler:** Göz kapağında kitle, Göz kapağında şişlik, Göz yaşarması, Bulanık görme.
**Ayırt edici bilgiler:** Göz kapağında kitle.
**Takip soruları:** Göz kapağında şişlik var mı? / Bulanık görme var mı?
**Kapsam sınırı:** Arpacıkla yalnız sohbet üzerinden kesin ayırt edilmez.
**Kaynak:** [Cleveland Clinic · Chalazion](https://my.clevelandclinic.org/health/diseases/17657-chalazion) (kontrol: 2026-10-18)

### 15. Safra kesesi iltihabı — `cholecystitis`

Safra kesesi iltihabında özellikle sağ üst karında kalıcı ve keskin ağrı görülebilir. Ateş, bulantı veya kusma eşlik edebilir; gecikmeden sağlık değerlendirmesi gerekir.

**Temel belirtiler:** Üst karın ağrısı, Sağ üst karın ağrısı, Ateş, Bulantı, Kusma.
**Ayırt edici bilgiler:** Sağ üst karın ağrısı.
**Takip soruları:** Sağ üst karın ağrısı var mı? / Ateş var mı?
**Kapsam sınırı:** Kaynak akut kolesistiti açıklar; modelin genel etiketinden kronik alt tür çıkarılmaz.
**Kaynak:** [NHS · Acute cholecystitis](https://www.nhs.uk/conditions/acute-cholecystitis/) (kontrol: 2026-10-18)

### 16. Kronik sırt ağrısı — `chronic back pain`

Uzun süren veya tekrarlayan sırt-bel ağrısının birden çok nedeni olabilir. Ağrının süresi, yeri, günlük etkinliklere etkisi ve eşlik eden belirtiler değerlendirilir.

**Temel belirtiler:** Sırt ağrısı, Bel ağrısı, Uzun süren veya tekrarlayan sırt-bel ağrısı.
**Ayırt edici bilgiler:** Uzun süren veya tekrarlayan sırt-bel ağrısı.
**Takip soruları:** Sırt veya bel ağrınız uzun sürüyor ya da tekrar ediyor mu? / Bel ağrısı var mı?
**Kapsam sınırı:** Süre belirtilmeden kronik kabul edilmez ve belirli bir yapısal neden atanmaz.
**Kaynak:** [NHS · Back pain](https://www.nhs.uk/conditions/back-pain/) (kontrol: 2026-10-18)

### 17. Kronik kabızlık — `chronic constipation`

Kabızlıkta dışkılama seyrekleşebilir; dışkı sert olabilir ve ıkınma gerekebilir. Kronik sınıf için yakınmanın sürekli veya tekrarlayan olup olmadığı ayrıca sorulur.

**Temel belirtiler:** Kabızlık, Sert dışkı, Dışkılarken ıkınma, Şişkinlik.
**Ayırt edici bilgiler:** Sürekli veya tekrarlayan kabızlık.
**Takip soruları:** Kabızlığınız sürekli oluyor veya tekrar ediyor mu? / Sert dışkı var mı?
**Kapsam sınırı:** Tek kabızlık mesajından kronik olduğu varsayılmaz.
**Kaynak:** [NHS · Constipation](https://www.nhs.uk/conditions/constipation/) (kontrol: 2026-10-18)

### 18. KOAH — `chronic obstructive pulmonary disease (copd)`

KOAH yavaş gelişen solunum güçlüğüyle ilişkili bir akciğer hastalığıdır. Kalıcı balgamlı öksürük, hırıltı ve eforla nefes darlığı görülebilir.

**Temel belirtiler:** Öksürük, Balgam, Hırıltılı solunum, Soluk almada güçlük, Yorgunluk.
**Ayırt edici bilgiler:** Uzun süredir devam eden solunum yakınmaları.
**Takip soruları:** Solunum yakınmalarınız uzun süredir devam ediyor mu? / Hırıltılı solunum var mı?
**Kapsam sınırı:** Tek akut öksürükten KOAH sonucu çıkarılmaz; tanı için solunum testleri gerekir.
**Kaynak:** [NHS · COPD symptoms](https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/symptoms/) (kontrol: 2026-10-18)

### 19. Kronik orta kulak iltihabı — `chronic otitis media`

Kronik orta kulak enfeksiyonu geçmeyen veya tekrarlayan bir durumdur. Kulakta basınç veya hafif ağrı, irinli akıntı ve işitme kaybı görülebilir.

**Temel belirtiler:** Kulak ağrısı, Kulakta tıkanıklık hissi, Kulaktan irinli akıntı, İşitme güçlüğü.
**Ayırt edici bilgiler:** Geçmeyen veya tekrarlayan kulak yakınmaları.
**Takip soruları:** Kulak yakınmanız geçmiyor veya tekrar ediyor mu? / Kulaktan irinli akıntı var mı?
**Kapsam sınırı:** Süre ve tekrarlama bilinmeden kronik olduğu varsayılmaz.
**Kaynak:** [MedlinePlus · Chronic ear infection](https://medlineplus.gov/ency/article/000619.htm) (kontrol: 2026-10-18)

### 20. Kronik sinüzit — `chronic sinusitis`

Kronik sinüzitte sinüs yakınmaları uzun sürer. Burun tıkanıklığı, yüz çevresinde basınç, koku kaybı ve akıntı görülebilir; kaynak on iki haftayı aşan süreden söz eder.

**Temel belirtiler:** Burun tıkanıklığı, Yüz ağrısı, Koku alamama, Burun akıntısı.
**Ayırt edici bilgiler:** Sinüs yakınmalarının üç aydan uzun sürmesi.
**Takip soruları:** Sinüs yakınmalarınız üç aydan uzun süredir devam ediyor mu? / Koku alamama var mı?
**Kapsam sınırı:** Akut ve kronik sınıflar süre bilgisi olmadan eşitlenmez.
**Kaynak:** [MedlinePlus · Sinusitis](https://medlineplus.gov/ency/article/000647.htm) (kontrol: 2026-10-18)

### 21. Soğuk algınlığı — `common cold`

Soğuk algınlığı burun ve boğazı etkiler; burun akıntısı veya tıkanıklığı, hapşırma, boğaz ağrısı ve öksürük görülebilir. Belirtiler genellikle birkaç günde gelişir.

**Temel belirtiler:** Burun tıkanıklığı, Burun akıntısı, Hapşırma, Boğaz ağrısı, Öksürük, Yorgunluk, Ateş, Ses kısıklığı.
**Ayırt edici bilgiler:** Burun tıkanıklığı, Hapşırma, Ses kısıklığı, Öksürük.
**Takip soruları:** Burun tıkanıklığı var mı? / Hapşırma var mı? / Ses kısıklığı var mı? / Öksürük var mı?
**Kaynak:** [NHS · Common cold](https://www.nhs.uk/conditions/common-cold/) (kontrol: 2026-10-18)

### 22. Konjonktivit — `conjunctivitis`

Konjonktivit enfeksiyon veya alerjiyle ilişkili bir göz durumudur. Gözde kızarıklık, kaşıntı, yanma, sulanma veya yapışkan akıntı görülebilir.

**Temel belirtiler:** Gözlerde kızarıklık, Gözlerde kaşıntı, Gözlerden yaş gelmesi, Gözde yanma veya batma.
**Ayırt edici bilgiler:** Gözlerde kızarıklık, Gözlerde kaşıntı, Gözlerden yaş gelmesi, Gözde yanma veya batma.
**Takip soruları:** Gözlerden yaş gelmesi var mı? / Gözlerde kızarıklık var mı? / Gözlerde kaşıntı var mı?
**Kapsam sınırı:** Belirtiler nedeni tek başına ayırmaz.
**Kaynak:** [NHS · Conjunctivitis](https://www.nhs.uk/conditions/conjunctivitis/) (kontrol: 2026-10-18)

### 23. Alerjik konjonktivit — `conjunctivitis due to allergy`

Alerjiyle ilişkili konjonktivitte gözlerde kızarıklık, kaşıntı ve sulanma görülebilir. Göz bulguları tek başına alerjik nedeni doğrulamaz.

**Temel belirtiler:** Gözlerde kızarıklık, Gözlerde kaşıntı, Gözlerden yaş gelmesi.
**Ayırt edici bilgiler:** Gözlerde kaşıntı, Gözlerden yaş gelmesi.
**Takip soruları:** Gözlerden yaş gelmesi var mı? / Gözlerde kaşıntı var mı?
**Kapsam sınırı:** Alerjik alt tür açıkça kaynakta anılır; genel konjonktivit bulguları kesin alt tür tanısı değildir.
**Kaynak:** [NHS · Conjunctivitis: allergy](https://www.nhs.uk/conditions/conjunctivitis/) (kontrol: 2026-10-18)

### 24. Viral konjonktivit — `conjunctivitis due to virus`

Viral konjonktivitte kızarıklık ve genellikle sulu akıntı görülebilir. Bir gözde başlayıp diğerine geçebilir ve solunum enfeksiyonuyla birlikte olabilir.

**Temel belirtiler:** Gözlerde kızarıklık, Göz yaşarması, Gözde yanma veya batma, Göz yakınmasının bir gözden diğerine geçmesi.
**Ayırt edici bilgiler:** Gözlerde kızarıklık, Göz yaşarması.
**Takip soruları:** Göz yakınmanız önce bir gözde başlayıp diğerine geçti mi? / Göz yaşarması var mı?
**Kapsam sınırı:** Sulu akıntı viral nedeni kesin doğrulamaz; alerjik ve diğer nedenlerle örtüşür.
**Kaynak:** [CDC · Viral pink eye symptoms](https://www.cdc.gov/conjunctivitis/signs-symptoms/index.html) (kontrol: 2026-10-18)

### 25. Temas dermatiti — `contact dermatitis`

Temas dermatitinde bir maddeyle temas sonrası ciltte kuruluk, kızarıklık, kaşıntı, yanma veya kabarcıklar gelişebilir. Tahriş edici ve alerjik nedenler yalnız belirtilerle kesin ayrılmaz.

**Temel belirtiler:** Kaşıntı, Ciltte kızarıklık, Ciltte kuruluk veya pullanma, Deride su kabarcıkları.
**Ayırt edici bilgiler:** Yakınmadan önce yeni ürün veya maddeyle cilt teması.
**Takip soruları:** Yakınmanızdan önce cildiniz yeni bir ürün veya maddeyle temas etti mi? / Deride su kabarcıkları var mı?
**Kaynak:** [NHS · Contact dermatitis symptoms](https://www.nhs.uk/conditions/contact-dermatitis/symptoms/) (kontrol: 2026-10-18)

### 26. Sistit — `cystitis`

Sistit mesaneyi etkileyen idrar yolu enfeksiyonudur. İdrar yaparken yanma veya ağrı, sık idrara çıkma ve alt karın yakınmaları olabilir.

**Temel belirtiler:** İdrar yaparken ağrı, İdrar yaparken yanma, Sık idrara çıkma, Alt karın ağrısı.
**Ayırt edici bilgiler:** İdrar yaparken ağrı, İdrar yaparken yanma, Sık idrara çıkma.
**Takip soruları:** Sık idrara çıkma var mı? / Ateş var mı?
**Kapsam sınırı:** Mesane ile üst idrar yolu enfeksiyonu yalnız belirtilerle kesin ayrılmaz.
**Kaynak:** [NHS · UTIs including cystitis](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) (kontrol: 2026-10-18)

### 27. Dejeneratif disk hastalığı — `degenerative disc disease`

Dejeneratif disk değişiklikleri omurlar arasındaki disklerin yıpranmasıdır ve her zaman belirti vermez. Boyun veya bel ağrısı, oturma ve eğilmeyle artış görülebilir.

**Temel belirtiler:** Boyun ağrısı, Bel ağrısı, Sırt ağrısı, Bel veya boyun ağrısının oturmakla ya da eğilmekle artması.
**Ayırt edici bilgiler:** Boyun ağrısı, Bel ağrısı.
**Takip soruları:** Bel veya boyun ağrısının oturmakla ya da eğilmekle artması var mı? / Boyun ağrısı var mı?
**Kapsam sınırı:** Görüntüleme bulgusu sohbetle doğrulanmaz.
**Kaynak:** [Cleveland Clinic · Degenerative disk disease](https://my.clevelandclinic.org/health/diseases/16912-degenerative-disk-disease) (kontrol: 2026-10-18)

### 28. Diş çürüğü — `dental caries`

Diş çürüğü başlangıçta belirti vermeyebilir. İlerlediğinde dişte delik veya renk değişimi, diş ağrısı ve sıcak, soğuk ya da tatlıyla hassasiyet görülebilir.

**Temel belirtiler:** Diş ağrısı, Sıcak, soğuk veya tatlıyla diş hassasiyeti, Dişte renk değişikliği.
**Ayırt edici bilgiler:** Diş ağrısı, Dişte renk değişikliği, Sıcak, soğuk veya tatlıyla diş hassasiyeti.
**Takip soruları:** Sıcak, soğuk veya tatlıyla diş hassasiyeti var mı? / Dişte görünen delik var mı?
**Kapsam sınırı:** Diş hekimi incelemesi gerekir.
**Kaynak:** [NHS · Tooth decay](https://www.nhs.uk/conditions/tooth-decay/) (kontrol: 2026-10-18)

### 29. Depresyon — `depression`

Depresyonda haftalar süren düşük ruh hali veya ilgi ve haz kaybı olabilir. Uyku, iştah ve enerji değişiklikleri eşlik edebilir; tek yorgunluk belirtisi tanı koydurmaz.

**Temel belirtiler:** Depresif hissetme, Önceden sevilen etkinliklere ilgi veya haz kaybı, Uykusuzluk, Yorgunluk, İştahsızlık.
**Ayırt edici bilgiler:** Depresif hissetme, Önceden sevilen etkinliklere ilgi veya haz kaybı.
**Takip soruları:** Önceden sevilen etkinliklere ilgi veya haz kaybı var mı? / Haftalar süren düşük ruh hali var mı?
**Kaynak:** [NHS · Depression symptoms](https://www.nhs.uk/mental-health/conditions/depression-in-adults/symptoms/) (kontrol: 2026-10-18)

### 30. Pişik — `diaper rash`

Pişik bez bölgesinde kızarıklık, tahriş, pullanma, kaşıntı veya ağrı yapabilir. Bölge ve bez kullanımı bilgisi diğer cilt sorunlarından ayırmaya yardımcı olur.

**Temel belirtiler:** Pişik, Ciltte kızarıklık, Ciltte tahriş, Ciltte kuruluk veya pullanma.
**Ayırt edici bilgiler:** Döküntünün bez bölgesinde olması, Pişik.
**Takip soruları:** Döküntü bezin kapladığı bölgede mi? / Ciltte tahriş var mı?
**Kapsam sınırı:** Kaynak bebeklerdeki pişiği açıklar; yaş ve yerleşim varsayılmaz.
**Kaynak:** [NHS · Nappy rash](https://www.nhs.uk/baby/caring-for-a-newborn/nappy-rash/) (kontrol: 2026-10-18)

### 31. Divertikülit — `diverticulitis`

Divertikülitte bağırsak duvarındaki keseciklerde iltihaplanma olur. Genellikle sol alt karında ağrı, ateş, kabızlık veya ishal ve bulantı görülebilir.

**Temel belirtiler:** Alt karın ağrısı, Sol alt karın ağrısı, Ateş, Kabızlık, İshal, Bulantı.
**Ayırt edici bilgiler:** Alt karın ağrısı, Sol alt karın ağrısı.
**Takip soruları:** Sol alt karın ağrısı var mı? / Ateş var mı?
**Kaynak:** [NIDDK · Diverticular disease symptoms](https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis/symptoms-causes) (kontrol: 2026-10-18)

### 32. Divertiküloz — `diverticulosis`

Divertiküloz bağırsak duvarında keseciklerin bulunmasıdır ve çoğunlukla belirti vermez. Kesecikleri olan bazı kişilerde şişkinlik, kabızlık veya alt karın ağrısı bulunabilir; bunlar tek başına tanı koydurmaz.

**Temel belirtiler:** Şişkinlik, Kabızlık, Alt karın ağrısı.
**Ayırt edici bilgiler:** Daha önce tetkikte divertikül saptanması.
**Takip soruları:** Daha önce yapılan bir tetkikte divertikül saptandığı söylendi mi? / Kabızlık var mı?
**Kapsam sınırı:** Belirtisiz durum semptomdan saptanmaz. Önceden saptanmış divertikül bağlamı sorulur; divertikülit ile aynı sayılmaz.
**Kaynak:** [NIDDK · Chronic symptoms of diverticula](https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis/symptoms-causes) (kontrol: 2026-10-18)

### 33. Nedeni belirlenmemiş göz kuruluğu — `dry eye of unknown cause`

Göz kuruluğunda kuruluk, kumlanma, kaşıntı veya bulanık görme olabilir. Sulanma da eşlik edebilir; bu sınıf nedenin belirlenmiş olduğunu ifade etmez.

**Temel belirtiler:** Göz kuruluğu, Gözde kumlanma hissi, Gözlerde kaşıntı, Bulanık görme, Göz yaşarması.
**Ayırt edici bilgiler:** Göz kuruluğu.
**Takip soruları:** Gözde kumlanma hissi var mı? / Bulanık görme var mı?
**Kapsam sınırı:** Neden bilinmiyorsa belirli bir hastalık veya ekran kullanımı neden olarak atanmaz.
**Kaynak:** [NHS · Dry eyes](https://www.nhs.uk/symptoms/dry-eyes/) (kontrol: 2026-10-18)

### 34. Kulak kiri tıkanıklığı — `ear wax impaction`

Kulak kiri tıkanıklığı işitmede azalma, kulakta doluluk veya ağrı ve çınlamaya neden olabilir. Muayene başka nedenleri ayırır.

**Temel belirtiler:** Kulakta tıkanıklık hissi, İşitme güçlüğü, Kulak ağrısı, Kulak çınlaması.
**Ayırt edici bilgiler:** Kulakta tıkanıklık hissi, İşitme güçlüğü.
**Takip soruları:** İşitme güçlüğü var mı? / Kulak çınlaması var mı?
**Kaynak:** [NHS · Earwax build-up](https://www.nhs.uk/conditions/earwax-build-up/) (kontrol: 2026-10-18)

### 35. Egzama — `eczema`

Egzamada kaşıntılı, kuru, çatlak veya pullu cilt alanları görülebilir. Yakınmalar alevlenmelerle tekrarlayabilir; modelin genel etiketi belirli bir alt türü kanıtlamaz.

**Temel belirtiler:** Kaşıntı, Ciltte kuruluk veya pullanma, Deride çatlama, Ciltte kızarıklık.
**Ayırt edici bilgiler:** Ciltte kuruluk veya pullanma, Deride çatlama.
**Takip soruları:** Tekrarlayan kaşıntılı cilt yamaları var mı? / Deride çatlama var mı?
**Kapsam sınırı:** Kaynak atopik egzama örneğidir; diğer dermatitler aynı kabul edilmez.
**Kaynak:** [NHS · Atopic eczema](https://www.nhs.uk/conditions/atopic-eczema/) (kontrol: 2026-10-18)

### 36. Yemek borusu iltihabı — `esophagitis`

Özofajit yemek borusunda iltihaplanmadır. Göğüste veya boğazda ağrı, yanma, yutarken ağrı ya da yutma güçlüğü ve reflü olabilir.

**Temel belirtiler:** Mide yanması, Yutma güçlüğü, Yutarken ağrı, Mide içeriğinin ağza geri gelmesi.
**Ayırt edici bilgiler:** Yutma güçlüğü, Yutarken ağrı, Mide yanması.
**Takip soruları:** Yutarken ağrı var mı? / Mide içeriğinin ağza geri gelmesi var mı?
**Kapsam sınırı:** Yutamama ve acil göğüs bulguları önce değerlendirilir.
**Kaynak:** [Cleveland Clinic · Esophagitis](https://my.clevelandclinic.org/health/diseases/10138-esophagitis) (kontrol: 2026-10-18)

### 37. Östaki tüpü işlev bozukluğu — `eustachian tube dysfunction (ear disorder)`

Östaki tüpü işlev bozukluğu kulakta doluluk, boğuk işitme, ağrı ve bazen çınlama veya baş dönmesiyle görülebilir. Basınç değişiklikleriyle ilişkisi değerlendirilebilir.

**Temel belirtiler:** Kulakta tıkanıklık hissi, İşitme güçlüğü, Kulak ağrısı, Kulak çınlaması, Baş dönmesi.
**Ayırt edici bilgiler:** Kulakta tıkanıklık hissi, İşitme güçlüğü, Kulak ağrısı.
**Takip soruları:** Kulakta tıkanıklık hissi var mı? / Kulak çınlaması var mı?
**Kaynak:** [Cleveland Clinic · Eustachian tube dysfunction](https://my.clevelandclinic.org/health/diseases/22527-eustachian-tube-dysfunction) (kontrol: 2026-10-18)

### 38. Fibromiyalji — `fibromyalgia`

Fibromiyaljide yaygın ağrı, yorgunluk, uyku sorunları ve vücutta sertlik görülebilir. Belirtiler başka durumlarla örtüşebilir; tanı sağlık değerlendirmesi gerektirir.

**Temel belirtiler:** Yaygın ağrı, Yorgunluk, Tüm vücutta sertlik, Uykusuzluk.
**Ayırt edici bilgiler:** Yaygın ağrı.
**Takip soruları:** Tüm vücutta sertlik var mı? / Uykusuzluk var mı?
**Kapsam sınırı:** Tek bölgedeki ağrı yaygın ağrı olarak varsayılmaz.
**Kaynak:** [NHS · Fibromyalgia symptoms](https://www.nhs.uk/conditions/fibromyalgia/symptoms/) (kontrol: 2026-10-18)

### 39. Grip — `flu`

Grip; hızlı başlayan ateş, kas ağrısı, öksürük, boğaz ağrısı ve belirgin yorgunluk yapabilen bir enfeksiyondur.

**Temel belirtiler:** Ateş, Yorgunluk, Öksürük, Boğaz ağrısı, Baş ağrısı, Kas ağrısı.
**Ayırt edici bilgiler:** Kas ağrısı, Öksürük, Ateş, Boğaz ağrısı.
**Takip soruları:** Kas ağrısı var mı? / Öksürük var mı? / Ateş var mı? / Boğaz ağrısı var mı?
**Kaynak:** [NHS · Flu](https://www.nhs.uk/conditions/flu/) (kontrol: 2026-10-18)

### 40. Saç mantarı enfeksiyonu — `fungal infection of the hair`

Saçlı deri mantarında kaşıntılı, pullu alanlar ve bölgesel saç kaybı olabilir. Saç veya sakal bölgesi ve dökülmenin biçimi sorulmalıdır.

**Temel belirtiler:** Saçlı deride kaşıntı, Saçlarda azalma, Saçlı deride kuruluk veya kepek, Saçlı deride bölgesel saçsız ve pullu alan.
**Ayırt edici bilgiler:** Saçlı deride bölgesel saçsız ve pullu alan.
**Takip soruları:** Saçlı deride bölgesel saçsız ve pullu alan var mı? / Saçlarda azalma var mı?
**Kapsam sınırı:** Saçlı deri ve sakal alt türleri kendiliğinden aynı tanı olarak seçilmez.
**Kaynak:** [CDC · Ringworm: scalp and beard](https://www.cdc.gov/ringworm/signs-symptoms/index.html) (kontrol: 2026-10-18)

### 41. Deri mantarı enfeksiyonu — `fungal infection of the skin`

Deri mantarı enfeksiyonlarında kaşıntılı, pullu ve bazen halka biçimli döküntüler görülebilir. Etkilenen vücut bölgesi ve lezyon şekli önemlidir.

**Temel belirtiler:** Kaşıntı, Deri döküntüsü, Ciltte kuruluk veya pullanma, Halka biçimli kaşıntılı döküntü.
**Ayırt edici bilgiler:** Halka biçimli kaşıntılı döküntü.
**Takip soruları:** Halka biçimli kaşıntılı döküntü var mı? / Ciltte kuruluk veya pullanma var mı?
**Kapsam sınırı:** Kaynak dermatofit enfeksiyonlarını açıklar; tüm mantar etkenleri eşitlenmez.
**Kaynak:** [CDC · Ringworm: skin](https://www.cdc.gov/ringworm/signs-symptoms/index.html) (kontrol: 2026-10-18)

### 42. Safra taşı — `gallstone`

Safra taşları çoğu kişide belirti vermez. Belirti verdiğinde üst veya sağ üst karında süren ağrı, bulantı ve kusma görülebilir.

**Temel belirtiler:** Üst karın ağrısı, Sağ üst karın ağrısı, Bulantı, Kusma.
**Ayırt edici bilgiler:** Üst karın ağrısı, Sağ üst karın ağrısı.
**Takip soruları:** Karın ağrınız yarım saatten uzun sürüyor mu? / Sağ üst karın ağrısı var mı?
**Kapsam sınırı:** Belirtisiz taşlar bu sohbetle saptanamaz.
**Kaynak:** [NHS · Gallstones](https://www.nhs.uk/conditions/gallstones/) (kontrol: 2026-10-18)

### 43. Ganglion kisti — `ganglion cyst`

Ganglion eklem veya tendon yakınında gelişen sıvı dolu bir şişliktir; sıkça el bileğinde görülür. Hareketle ağrı veya rahatsızlık olabilir.

**Temel belirtiler:** El bileğinde kitle, El veya parmakta kitle, El bileği ağrısı.
**Ayırt edici bilgiler:** El bileğinde kitle, El veya parmakta kitle.
**Takip soruları:** El bileğinde kitle var mı? / El bileği ağrısı var mı?
**Kapsam sınırı:** Her el bileği kitlesi ganglion değildir.
**Kaynak:** [NHS · Ganglion cyst](https://www.nhs.uk/conditions/ganglion-cyst/) (kontrol: 2026-10-18)

### 44. Gastrit — `gastritis`

Gastrit mide iç yüzeyinin iltihaplanmasıdır. Karın ağrısı, hazımsızlık, şişkinlik, bulantı veya kusma görülebilir.

**Temel belirtiler:** Mide ağrısı, Karın ağrısı, Hazımsızlık, Şişkinlik, Bulantı, Kusma, İştahsızlık.
**Ayırt edici bilgiler:** Mide ağrısı, Karın ağrısı, Hazımsızlık.
**Takip soruları:** Hazımsızlık var mı? / Şişkinlik var mı?
**Kapsam sınırı:** Sadece bulantıdan gastrit sonucu çıkarılmaz.
**Kaynak:** [NHS · Gastritis](https://www.nhs.uk/conditions/gastritis/) (kontrol: 2026-10-18)

### 45. Gastroözofageal reflü — `gastroesophageal reflux disease (gerd)`

Reflü mide asidinin boğaza doğru geri gelmesiyle ilişkilidir. Göğüste yanma, ağızda ekşi tat, tekrarlayan öksürük veya ses kısıklığı görülebilir; yemek ve yatmayla ilişkisi sorulabilir.

**Temel belirtiler:** Mide yanması, Mide içeriğinin ağza geri gelmesi, Ses kısıklığı, Öksürük, Şişkinlik, Bulantı.
**Ayırt edici bilgiler:** Mide yanması, Mide içeriğinin ağza geri gelmesi.
**Takip soruları:** Yakınmanız yemekten sonra artıyor mu? / Mide içeriğinin ağza geri gelmesi var mı?
**Kapsam sınırı:** Göğüs yakınmalarında acil güvenlik akışı reflüden önce değerlendirilir.
**Kaynak:** [NHS · Heartburn and acid reflux](https://www.nhs.uk/conditions/heartburn-and-acid-reflux/) (kontrol: 2026-10-18)

### 46. Gut — `gout`

Gut ani ve şiddetli eklem ağrısı atakları yapabilir; sıklıkla ayak başparmağı etkilenir. Eklemde sıcaklık, şişlik ve kızarıklık olabilir.

**Temel belirtiler:** Eklem ağrısı, Ayak veya ayak parmağı ağrısı, Eklemlerde şişlik, Eklem çevresinde sıcaklık ve hassasiyet.
**Ayırt edici bilgiler:** Eklemde ani şiddetli ağrı atağı.
**Takip soruları:** Eklemde ani şiddetli ağrı atağı var mı? / Eklem çevresinde sıcaklık ve hassasiyet var mı?
**Kapsam sınırı:** Ateşli sıcak eklem enfeksiyon açısından da değerlendirilmelidir.
**Kaynak:** [NHS · Gout](https://www.nhs.uk/conditions/gout/) (kontrol: 2026-10-18)

### 47. Diş eti hastalığı — `gum disease`

Diş eti hastalığında diş etleri kızarabilir, şişebilir, ağrıyabilir ve fırçalamayla kanayabilir. Ağız kokusu veya dişlerde sallanma gelişebilir.

**Temel belirtiler:** Diş eti kanaması, Diş eti ağrısı, Diş etinde şişlik, Ağız kokusu.
**Ayırt edici bilgiler:** Diş eti kanaması, Diş eti ağrısı, Diş etinde şişlik.
**Takip soruları:** Diş eti kanaması var mı? / Diş etinde şişlik var mı?
**Kaynak:** [NHS · Gum disease](https://www.nhs.uk/conditions/gum-disease/) (kontrol: 2026-10-18)

### 48. Hemoroid — `hemorrhoids`

Hemoroidler makat çevresindeki damarsal şişliklerdir. Dışkılama sonrası parlak kırmızı kan, kaşıntı, ağrı veya makat çevresinde kitle görülebilir.

**Temel belirtiler:** Makattan kanama, Makatta kaşıntı, Makat çevresinde şişlik veya kitle, Makat bölgesinde ağrı.
**Ayırt edici bilgiler:** Makat çevresinde şişlik veya kitle, Makatta kaşıntı, Makat bölgesinde ağrı.
**Takip soruları:** Makat çevresinde şişlik veya kitle var mı? / Makatta kaşıntı var mı?
**Kapsam sınırı:** Kanama otomatik olarak hemoroide bağlanmaz.
**Kaynak:** [NHS · Piles](https://www.nhs.uk/conditions/piles-haemorrhoids/) (kontrol: 2026-10-18)

### 49. Disk fıtığı — `herniated disk`

Disk fıtığında disk dokusu dışarı taşarak sinirleri etkileyebilir. Bel veya boyun ağrısı, kola ya da bacağa yayılan ağrı, uyuşma veya güçsüzlük olabilir.

**Temel belirtiler:** Bel ağrısı, Boyun ağrısı, Karıncalanma, Kas güçsüzlüğü, Bacak ağrısı.
**Ayırt edici bilgiler:** Bel ağrısı, Boyun ağrısı, Bacak ağrısı.
**Takip soruları:** Karıncalanma var mı? / Bacak ağrısı var mı?
**Kapsam sınırı:** İdrar yapamama ve bel ağrısı gibi acil birleşimler önceliklidir.
**Kaynak:** [NHS · Slipped disc](https://www.nhs.uk/conditions/slipped-disc/) (kontrol: 2026-10-18)

### 50. Mide fıtığı — `hiatal hernia`

Mide fıtığında midenin bir kısmı göğüs boşluğuna doğru yer değiştirir. Belirti vermeyebilir; reflü, göğüste yanma, şişkinlik veya yutma yakınmaları olabilir.

**Temel belirtiler:** Mide yanması, Mide içeriğinin ağza geri gelmesi, Şişkinlik, Bulantı, Yutma güçlüğü.
**Ayırt edici bilgiler:** Mide yanması, Mide içeriğinin ağza geri gelmesi.
**Takip soruları:** Mide içeriğinin ağza geri gelmesi var mı? / Şişkinlik var mı?
**Kapsam sınırı:** Reflü belirtileri fıtığı kesin göstermez.
**Kaynak:** [NHS · Hiatus hernia](https://www.nhs.uk/conditions/hiatus-hernia/) (kontrol: 2026-10-18)

### 51. Kan şekeri düşüklüğü — `hypoglycemia`

Kan şekeri düşüklüğünde terleme, titreme, baş dönmesi, çarpıntı ve halsizlik görülebilir. Diyabet ve kan şekerini düşüren ilaç kullanımı önemli bağlamdır; belirtiler ölçüm yerine geçmez.

**Temel belirtiler:** Baş dönmesi, Terleme, Çarpıntı, Titreme, Yorgunluk, Kaygı ve sinirlilik, Bulanık görme.
**Ayırt edici bilgiler:** Diyabet veya kan şekerini düşüren ilaç kullanımı, Titreme.
**Takip soruları:** Diyabetiniz var mı veya kan şekerini düşüren bir ilaç kullanıyor musunuz? / Titreme var mı?
**Kaynak:** [NHS · Low blood sugar](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/) (kontrol: 2026-10-18)

### 52. İmpetigo — `impetigo`

İmpetigo bulaşıcı bir cilt enfeksiyonudur. Yaralar veya kabarcıklar açılarak altın-kahverengi kabuklar bırakabilir; kaşıntı ve ağrı olabilir.

**Temel belirtiler:** Deride lezyon, Deride su kabarcıkları, Sarı kabuklanma ve sızıntı, Kaşıntı.
**Ayırt edici bilgiler:** Sarı kabuklanma ve sızıntı, Deride su kabarcıkları.
**Takip soruları:** Sarı kabuklanma ve sızıntı var mı? / Deride su kabarcıkları var mı?
**Kaynak:** [NHS · Impetigo](https://www.nhs.uk/conditions/impetigo/) (kontrol: 2026-10-18)

### 53. Enfeksiyöz gastroenterit — `infectious gastroenteritis`

Enfeksiyöz gastroenteritte ishal, karında kramp, bulantı ve kusma görülebilir; bazen ateş olur. Enfeksiyon etkeni yalnız belirtilerle belirlenemez.

**Temel belirtiler:** İshal, Karında kramp, Bulantı, Kusma, Ateş.
**Ayırt edici bilgiler:** İshal, Kusma.
**Takip soruları:** Kusma var mı? / İshal var mı?
**Kapsam sınırı:** Kaynak viral alt türü açıklar; bütün enfeksiyon etkenleri aynı sayılmaz.
**Kaynak:** [NIDDK · Gastroenteritis symptoms](https://www.niddk.nih.gov/health-information/digestive-diseases/viral-gastroenteritis/symptoms-causes) (kontrol: 2026-10-18)

### 54. Tırnak batması — `ingrown toe nail`

Tırnak batmasında tırnak kenarı parmak derisine doğru büyür. Parmakta ağrı, kızarıklık ve şişlik olabilir; irin enfeksiyona işaret edebilir.

**Temel belirtiler:** Ayak veya ayak parmağı ağrısı, Ayak veya ayak parmağında şişlik, Tırnak kenarının parmak derisine batması.
**Ayırt edici bilgiler:** Tırnak kenarının parmak derisine batması.
**Takip soruları:** Tırnak kenarının parmak derisine batması var mı? / Ayak veya ayak parmağında şişlik var mı?
**Kaynak:** [NHS · Ingrown toenail](https://www.nhs.uk/conditions/ingrown-toenail/) (kontrol: 2026-10-18)

### 55. Kasık fıtığı — `inguinal hernia`

Kasık fıtığı kasık bölgesindeki zayıf bir noktadan dokunun dışarı doğru kabarmasıdır. Kasıkta şişlik veya kitle ve ağrı olabilir.

**Temel belirtiler:** Kasıkta kitle, Kasık ağrısı.
**Ayırt edici bilgiler:** Kasıkta kitle.
**Takip soruları:** Kasık ağrısı var mı? / Kasıkta kitle var mı?
**Kapsam sınırı:** Yeni, ağrılı veya kötüleşen kitle sağlık değerlendirmesi gerektirir.
**Kaynak:** [NHS · Inguinal hernia](https://www.nhs.uk/tests-and-treatments/inguinal-hernia-repair/) (kontrol: 2026-10-18)

### 56. Demir eksikliği anemisi — `iron deficiency anemia`

Demir eksikliği anemisi yorgunluk, solukluk, nefes darlığı, çarpıntı veya baş ağrısıyla görülebilir. Doğrulama için kan testleri ve nedenin değerlendirilmesi gerekir.

**Temel belirtiler:** Yorgunluk, Soluk almada güçlük, Çarpıntı, Ciltte solukluk, Baş ağrısı.
**Ayırt edici bilgiler:** Yorgunluk, Ciltte solukluk.
**Takip soruları:** Yorgunluk var mı? / Ciltte solukluk var mı?
**Kaynak:** [NHS · Iron deficiency anaemia](https://www.nhs.uk/conditions/iron-deficiency-anaemia/) (kontrol: 2026-10-18)

### 57. İrritabl bağırsak sendromu — `irritable bowel syndrome`

İrritabl bağırsak sendromunda tekrarlayan karın ağrısı veya kramp, şişkinlik ve dışkılama değişiklikleri görülebilir. Ağrı yemekle artıp dışkılama sonrası hafifleyebilir.

**Temel belirtiler:** Karında kramp, Karın ağrısı, Şişkinlik, İshal, Kabızlık, Gaz şikâyeti.
**Ayırt edici bilgiler:** Tekrarlayan karın ve dışkılama yakınmaları.
**Takip soruları:** Karın ağrınız dışkıladıktan sonra hafifliyor mu? / Karın ve dışkılama yakınmalarınız tekrar ediyor mu?
**Kapsam sınırı:** Kanama veya belirgin kilo kaybı IBS olarak geçiştirilmez.
**Kaynak:** [NHS · IBS symptoms](https://www.nhs.uk/conditions/irritable-bowel-syndrome-ibs/symptoms/) (kontrol: 2026-10-18)

### 58. Nedeni belirlenmemiş kaşıntı — `itching of unknown cause`

Kaşıntının birden çok nedeni olabilir ve neden ilk görüşmede belirlenemeyebilir. Kuruluk, tahriş, döküntü veya şişlik olup olmadığı sorulur; belirtiler belirli bir nedeni kanıtlamaz.

**Temel belirtiler:** Kaşıntı, Ciltte kuruluk veya pullanma.
**Ayırt edici bilgiler:** Kaşıntı.
**Takip soruları:** Deri döküntüsü var mı? / Ciltte kuruluk veya pullanma var mı?
**Kapsam sınırı:** Bu sınıf nedenin bilinmediğini ifade eder; alerji ya da enfeksiyon olarak yeniden adlandırılmaz.
**Kaynak:** [NHS · Itchy skin](https://www.nhs.uk/symptoms/itchy-skin/) (kontrol: 2026-10-18)

### 59. Böbrek taşı — `kidney stone`

Böbrek taşları küçükse belirti vermeyebilir. Büyük taşlarda yan veya belden kasığa yayılabilen, gelip giden şiddetli ağrı, bulantı veya kusma olabilir.

**Temel belirtiler:** Böğür ağrısı, Bel ağrısı, Kasık ağrısı, Bulantı, Kusma.
**Ayırt edici bilgiler:** Böğür ağrısı, Kasık ağrısı.
**Takip soruları:** Ağrınız dalgalar halinde gelip gidiyor mu? / Kasık ağrısı var mı?
**Kaynak:** [NHS · Kidney stones](https://www.nhs.uk/conditions/kidney-stones/) (kontrol: 2026-10-18)

### 60. İç kulak iltihabı (labirentit) — `labyrinthitis`

Labirentit dengeyi etkileyen iç kulak enfeksiyonudur. Dönme hissi, bulantı, dengesizlik, işitmede azalma veya kulak çınlaması görülebilir.

**Temel belirtiler:** Baş dönmesi, Dönme hissi, Bulantı, Kusma, İşitme güçlüğü, Kulak çınlaması.
**Ayırt edici bilgiler:** Dönme hissi, İşitme güçlüğü, Kulak çınlaması.
**Takip soruları:** Dönme hissi var mı? / İşitme güçlüğü var mı? / Kulak çınlaması var mı?
**Kaynak:** [NHS · Labyrinthitis](https://www.nhs.uk/conditions/labyrinthitis/) (kontrol: 2026-10-18)

### 61. Larenjit — `laryngitis`

Larenjit ses kutusu veya ses tellerinde tahriş ve şişmedir. Ses kısıklığı, ses kaybı, boğaz ağrısı ve tahriş edici öksürük görülebilir.

**Temel belirtiler:** Ses kısıklığı, Boğaz ağrısı, Öksürük.
**Ayırt edici bilgiler:** Ses kısıklığı.
**Takip soruları:** Ses kısıklığı var mı?
**Kapsam sınırı:** Ateş yalnız çocuklara ilişkin kaynak bölümünde yer alır; genel erişkin belirtisi olarak eklenmedi.
**Kaynak:** [NHS · Laryngitis](https://www.nhs.uk/conditions/laryngitis/) (kontrol: 2026-10-18)

### 62. Lipom — `lipoma`

Lipom cilt altında yavaş büyüyen yumuşak yağ dokusu kitlesidir. Genellikle ağrısız ve hafif hareketlidir; yeni veya değişen kitle muayene edilmelidir.

**Temel belirtiler:** Deride büyüyen oluşum, Cilt altında yumuşak ve hareketli kitle, Kitlenin yavaş büyümesi.
**Ayırt edici bilgiler:** Cilt altında yumuşak ve hareketli kitle.
**Takip soruları:** Cilt altında yumuşak ve hareketli kitle var mı? / Kitlenin yavaş büyümesi var mı?
**Kapsam sınırı:** Her cilt altı kitle lipom sayılmaz.
**Kaynak:** [NHS · Lipoma](https://www.nhs.uk/conditions/lipoma/) (kontrol: 2026-10-18)

### 63. Migren — `migraine`

Migren ataklarında zonklayıcı baş ağrısı, bulantı ve ışık veya sese hassasiyet görülebilir. Bazı kişilerde görsel veya duyusal aura belirtileri olur.

**Temel belirtiler:** Baş ağrısı, Bulantı, Işığa hassasiyet, Sese hassasiyet.
**Ayırt edici bilgiler:** Baş ağrısı.
**Takip soruları:** Işığa hassasiyet var mı? / Sese hassasiyet var mı?
**Kapsam sınırı:** Ani nörolojik bulgular migrene bağlanmaz; acil akış önceliklidir.
**Kaynak:** [NHS · Migraine](https://www.nhs.uk/conditions/migraine/) (kontrol: 2026-10-18)

### 64. Molluskum kontagiozum — `molluscum contagiosum`

Molluskum kontagiozum ciltte küçük, kubbemsi ve ortası çökük kabarıklıklar yapan viral enfeksiyondur. Görünüm tek başına bu sohbetle doğrulanamaz.

**Temel belirtiler:** Deride lezyon, Deride büyüyen oluşum, Ortası çökük küçük kubbemsi kabarıklıklar.
**Ayırt edici bilgiler:** Ortası çökük küçük kubbemsi kabarıklıklar.
**Takip soruları:** Ortası çökük küçük kubbemsi kabarıklıklar var mı? / Deride büyüyen oluşum var mı?
**Kaynak:** [NHS · Molluscum contagiosum](https://www.nhs.uk/conditions/molluscum-contagiosum/) (kontrol: 2026-10-18)

### 65. Kas spazmı — `muscle spasm`

Kas spazmı kasın istemsiz kasılmasıdır. Ani gerginlik, kramp ve ağrı olabilir; kasılmanın yeri, süresi ve tekrar edip etmediği sorulabilir.

**Temel belirtiler:** Kas spazmı, Kramplar, Bacakta kramp, Kas ağrısı.
**Ayırt edici bilgiler:** Kas spazmı, Kramplar, Bacakta kramp.
**Takip soruları:** Kasın istemsiz ve belirgin biçimde kasılması var mı? / Bacakta kramp var mı?
**Kaynak:** [Cleveland Clinic · Muscle spasms](https://my.clevelandclinic.org/health/diseases/muscle-spasms-muscle-cramps) (kontrol: 2026-10-18)

### 66. Nevralji — `neuralgia`

Nevralji sinir yolu boyunca keskin, batıcı veya elektrik çarpar gibi ağrıdır. Dokunma hassasiyeti olabilir; ağrının yeri ve dağılımı sorulur.

**Temel belirtiler:** Sinir yolu boyunca elektrik çarpar gibi ağrı, Yanma şeklinde ağrı, Hafif dokunmayla tetiklenen ağrı.
**Ayırt edici bilgiler:** Sinir yolu boyunca elektrik çarpar gibi ağrı.
**Takip soruları:** Hafif dokunmayla tetiklenen ağrı var mı? / Sinir yolu boyunca elektrik çarpar gibi ağrı var mı?
**Kapsam sınırı:** Genel sınıf trigeminal nevraljiyle kendiliğinden eşitlenmez.
**Kaynak:** [MedlinePlus · Neuralgia](https://medlineplus.gov/ency/article/001407.htm) (kontrol: 2026-10-18)

### 67. Enfeksiyon dışı gastroenterit — `noninfectious gastroenteritis`

Enfeksiyon dışı gastroenteritte bazı kimyasallar veya ilaçlarla ilişkili mide-bağırsak tahrişi olabilir. İshal, karın krampı, bulantı ve kusma enfeksiyonla da örtüşür.

**Temel belirtiler:** İshal, Karında kramp, Bulantı, Kusma.
**Ayırt edici bilgiler:** Yakınma öncesinde bildirilen ilaç veya kimyasal maruziyeti.
**Takip soruları:** Yakınmanızdan önce ilaç veya kimyasal maddeye maruz kalma oldu mu? / Kusma var mı?
**Kapsam sınırı:** Ateşin yokluğu enfeksiyon dışı neden kanıtı sayılmaz. İlaç veya kimyasal maruziyetinde güvenlik akışı önceliklidir.
**Kaynak:** [Cleveland Clinic · Gastroenteritis](https://my.clevelandclinic.org/health/articles/gastroenteritis) (kontrol: 2026-10-18)

### 68. Tırnak mantarı — `onychomycosis`

Tırnak mantarı tırnakta renk değişikliği, kalınlaşma, kırılganlık veya tırnak yatağından ayrılmayla görülebilir. Benzer değişikliklerin başka nedenleri de vardır.

**Temel belirtiler:** Tırnak görünümünde değişiklik, Tırnakta kalınlaşma ve renk değişikliği, Tırnakta kırılganlık.
**Ayırt edici bilgiler:** Tırnakta kalınlaşma ve renk değişikliği.
**Takip soruları:** Tırnakta kalınlaşma ve renk değişikliği var mı? / Tırnakta kırılganlık var mı?
**Kaynak:** [CDC · Ringworm nail infections](https://www.cdc.gov/ringworm/signs-symptoms/index.html) (kontrol: 2026-10-18)

### 69. Ağızda pamukçuk — `oral thrush (yeast infection)`

Ağızda pamukçuk Candida mantarıyla ilişkili bir enfeksiyondur. Ağız içinde beyaz plaklar ve ağrı, tat değişiklikleri veya yemek yemede güçlük görülebilir.

**Temel belirtiler:** Ağız içinde beyaz plaklar, Ağız içinde ağrı.
**Ayırt edici bilgiler:** Ağız içinde beyaz plaklar, Ağız içinde ağrı.
**Takip soruları:** Ağız içinde beyaz plaklar var mı?
**Kaynak:** [NHS · Oral thrush](https://www.nhs.uk/conditions/oral-thrush-mouth-thrush/) (kontrol: 2026-10-18)

### 70. Osteoartrit — `osteoarthritis`

Osteoartrit eklem ağrısı, hareketle artan yakınmalar ve sertlikle görülebilir. Etkilenen eklemde hareket kısıtlılığı veya şişlik olabilir.

**Temel belirtiler:** Eklem ağrısı, Eklemde sertlik ve tutukluk, Eklemlerde şişlik, Ağrının ilgili bölgeyi hareket ettirmekle artması.
**Ayırt edici bilgiler:** Eklem ağrısı, Eklemde sertlik ve tutukluk.
**Takip soruları:** Eklemde sertlik ve tutukluk var mı? / Ağrının ilgili bölgeyi hareket ettirmekle artması var mı?
**Kaynak:** [NHS · Osteoarthritis symptoms](https://www.nhs.uk/conditions/osteoarthritis/symptoms/) (kontrol: 2026-10-18)

### 71. Dış kulak iltihabı — `otitis externa (swimmer's ear)`

Dış kulak iltihabı kulak kanalını etkiler. Kulakta ağrı, kaşıntı, tahriş veya akıntı görülebilir; yerleşimi muayeneyle ayırt edilir.

**Temel belirtiler:** Kulak ağrısı, Kulakta kaşıntı, Kulak akıntısı, İşitme güçlüğü.
**Ayırt edici bilgiler:** Kulak ağrısı, Kulakta kaşıntı, Kulak akıntısı.
**Takip soruları:** Kulakta kaşıntı var mı? / Kulak akıntısı var mı?
**Kapsam sınırı:** Belirtiler tek başına dış ve orta kulağı kesin ayıramaz.
**Kaynak:** [NHS · Outer ear infections](https://www.nhs.uk/conditions/ear-infections/) (kontrol: 2026-10-18)

### 72. Orta kulak iltihabı — `otitis media`

Orta kulak iltihabı kulak zarının arkasındaki bölgeyle ilişkili enfeksiyondur. Kulak ağrısı, ateş, doluluk ve işitme değişikliği görülebilir.

**Temel belirtiler:** Kulak ağrısı, Ateş, Kulakta tıkanıklık hissi, İşitme güçlüğü, Kulak akıntısı.
**Ayırt edici bilgiler:** Kulak ağrısı, Kulakta tıkanıklık hissi, İşitme güçlüğü.
**Takip soruları:** Kulakta tıkanıklık hissi var mı? / İşitme güçlüğü var mı?
**Kapsam sınırı:** Genel sınıftır; akut veya kronik alt tür otomatik seçilmez.
**Kaynak:** [NHS · Middle ear infection](https://www.nhs.uk/conditions/ear-infections/) (kontrol: 2026-10-18)

### 73. Panik bozukluğu — `panic disorder`

Panik bozukluğunda tekrarlayan beklenmedik panik atakları ve yeni ataklarla ilgili sürekli endişe görülebilir. Çarpıntı, terleme ve baş dönmesi başka nedenlerle de oluşabilir; tek başına tanı koydurmaz.

**Temel belirtiler:** Çarpıntı, Baş dönmesi, Terleme, Bulantı, Titreme, Kaygı ve sinirlilik, Tekrarlayan ani korku atakları ve yeni ataklarla ilgili sürekli endişe.
**Ayırt edici bilgiler:** Tekrarlayan ani korku atakları ve yeni ataklarla ilgili sürekli endişe.
**Takip soruları:** Tekrarlayan ani korku atakları ve yeni ataklarla ilgili sürekli endişe var mı?
**Kaynak:** [NHS · Panic disorder](https://www.nhs.uk/mental-health/conditions/panic-disorder/) (kontrol: 2026-10-18)

### 74. Periferik sinir bozukluğu — `peripheral nerve disorder`

Periferik sinir bozukluklarında duyu, hareket veya otonom işlev belirtileri değişebilir. Karıncalanma, duyu kaybı, yanıcı ağrı veya kas güçsüzlüğü görülebilir.

**Temel belirtiler:** Karıncalanma, Duyu kaybı, Yanma şeklinde ağrı, Kas güçsüzlüğü.
**Ayırt edici bilgiler:** Karıncalanma, Duyu kaybı.
**Takip soruları:** Duyu kaybı var mı? / Kas güçsüzlüğü var mı?
**Kapsam sınırı:** Genel model sınıfından tek bir sinir, neden veya nöropati alt türü seçilmez.
**Kaynak:** [NHS · Peripheral neuropathy symptoms](https://www.nhs.uk/conditions/peripheral-neuropathy/symptoms/) (kontrol: 2026-10-18)

### 75. Zatürre — `pneumonia`

Zatürre akciğer enfeksiyonudur; öksürük, ateş, nefes darlığı veya göğüs ağrısıyla görülebilir. Muayene gerektirir ve bu sohbetle doğrulanamaz.

**Temel belirtiler:** Öksürük, Ateş, Soluk almada güçlük.
**Ayırt edici bilgiler:** Öksürük, Soluk almada güçlük.
**Takip soruları:** Soluk almada güçlük var mı?
**Kaynak:** [NHS · Pneumonia](https://www.nhs.uk/conditions/pneumonia/) (kontrol: 2026-10-18)

### 76. Prostatit — `prostatitis`

Prostatit prostat iltihabıdır. İdrarda yanma veya ağrı, sık ya da zor idrara çıkma, genital bölgede ağrı ve ateş olabilir.

**Temel belirtiler:** İdrar yaparken ağrı, İdrar yaparken yanma, Sık idrara çıkma, Testis ağrısı, Ateş.
**Ayırt edici bilgiler:** Prostat anatomisinin bulunması.
**Takip soruları:** Prostatınız var mı? Bilmiyorsanız emin değilim diyebilirsiniz. / Testis ağrısı var mı?
**Kapsam sınırı:** Prostat anatomisi kullanıcı adına varsayılmaz.
**Kaynak:** [NHS · Prostatitis](https://www.nhs.uk/conditions/prostatitis/) (kontrol: 2026-10-18)

### 77. Sedef hastalığı — `psoriasis`

Sedef hastalığında kuru, kaşıntılı ve bazen ağrılı pullu cilt yamaları olabilir. Gümüşi pullanma veya tırnak yüzeyinde çukurlaşma görülebilir.

**Temel belirtiler:** Ciltte kuruluk veya pullanma, Kaşıntı, Gümüşi beyaz pullanma, Tırnak yüzeyinde çukurlaşma.
**Ayırt edici bilgiler:** Gümüşi beyaz pullanma, Tırnak yüzeyinde çukurlaşma.
**Takip soruları:** Gümüşi beyaz pullanma var mı? / Tırnak yüzeyinde çukurlaşma var mı?
**Kaynak:** [NHS · Psoriasis](https://www.nhs.uk/conditions/psoriasis/) (kontrol: 2026-10-18)

### 78. Böbrek enfeksiyonu (piyelonefrit) — `pyelonephritis`

Piyelonefrit böbreği etkileyen enfeksiyondur. Ateş, yan veya bel ağrısı, bulantı-kusma ve idrar yakınmaları görülebilir; gecikmeden sağlık değerlendirmesi gerekebilir.

**Temel belirtiler:** Böğür ağrısı, Bel ağrısı, Ateş, Bulantı, Kusma, İdrar yaparken ağrı, Sık idrara çıkma.
**Ayırt edici bilgiler:** Böğür ağrısı, Bel ağrısı.
**Takip soruları:** Böğür ağrısı var mı? / Ateş var mı?
**Kapsam sınırı:** Belirtiler muayene ve idrar incelemesinin yerine geçmez.
**Kaynak:** [NHS · Kidney infection](https://www.nhs.uk/conditions/kidney-infection/) (kontrol: 2026-10-18)

### 79. Romatoid artrit — `rheumatoid arthritis`

Romatoid artrit eklemlerde ağrı, şişlik ve sertlik yapabilir. Sabah sertliği ve el-ayak küçük eklemlerinin iki taraflı etkilenmesi ayırt edici bilgiler arasındadır.

**Temel belirtiler:** Eklem ağrısı, Eklemlerde şişlik, El veya parmakta sertlik, Sabah belirgin eklem tutukluğu.
**Ayırt edici bilgiler:** Eklemlerde şişlik, Sabah belirgin eklem tutukluğu.
**Takip soruları:** Sabah belirgin eklem tutukluğu var mı? / El veya ayaktaki küçük eklemlerin iki taraflı etkilenmesi var mı?
**Kapsam sınırı:** Belirtiler romatoid artrit tanısını doğrulamaz.
**Kaynak:** [NHS · Rheumatoid arthritis symptoms](https://www.nhs.uk/conditions/rheumatoid-arthritis/symptoms/) (kontrol: 2026-10-18)

### 80. Rozasea — `rosacea`

Rozasea çoğunlukla yüzü etkileyen uzun süreli cilt durumudur. Tekrarlayan yüz kızarması, yanma veya batma ve bazen kabarıklıklar olabilir.

**Temel belirtiler:** Yüzde tekrarlayan kızarma ve sıcaklık hissi, Ciltte kızarıklık, Ciltte tahriş.
**Ayırt edici bilgiler:** Yüzde tekrarlayan kızarma ve sıcaklık hissi.
**Takip soruları:** Yüzde tekrarlayan kızarma ve sıcaklık hissi var mı? / Ciltte tahriş var mı?
**Kaynak:** [NHS · Rosacea](https://www.nhs.uk/conditions/rosacea/) (kontrol: 2026-10-18)

### 81. Siyatik — `sciatica`

Siyatikte kalçadan bacağın arkasına ve ayağa yayılan ağrı olabilir. Karıncalanma, uyuşma veya güçsüzlük eşlik edebilir; yalnız bel ağrısı siyatiği doğrulamaz.

**Temel belirtiler:** Bacak ağrısı, Karıncalanma, Duyu kaybı, Bacakta güçsüzlük, Kalçadan bacağın arkasına yayılan ağrı.
**Ayırt edici bilgiler:** Kalçadan bacağın arkasına yayılan ağrı.
**Takip soruları:** Kalçadan bacağın arkasına yayılan ağrı var mı? / Karıncalanma var mı?
**Kaynak:** [NHS · Sciatica](https://www.nhs.uk/conditions/sciatica/) (kontrol: 2026-10-18)

### 82. Mevsimsel alerji (saman nezlesi) — `seasonal allergies (hay fever)`

Saman nezlesi polenle ilişkili alerjik bir durumdur. Hapşırma, burun akıntısı veya tıkanıklığı ve gözlerde kaşıntı, kızarıklık, sulanma görülebilir.

**Temel belirtiler:** Gözlerde kaşıntı, Gözlerde kızarıklık, Gözlerden yaş gelmesi, Hapşırma, Burun akıntısı, Burun tıkanıklığı, Öksürük.
**Ayırt edici bilgiler:** Hapşırma, Burun akıntısı, Burun tıkanıklığı.
**Takip soruları:** Hapşırma var mı? / Burun tıkanıklığı var mı?
**Kaynak:** [NHS · Hay fever](https://www.nhs.uk/conditions/hay-fever/) (kontrol: 2026-10-18)

### 83. Sebase kist — `sebaceous cyst`

Sebase kist adı farklı cilt kistleri için kullanılabilir. Cilt altında yavaş büyüyen yuvarlak bir kitle ve bazen ortada koyu bir nokta görülebilir.

**Temel belirtiler:** Deride büyüyen oluşum, Kitlenin yavaş büyümesi, Cilt kitlesinin ortasında küçük koyu nokta.
**Ayırt edici bilgiler:** Deride büyüyen oluşum.
**Takip soruları:** Cilt kitlesinin ortasında küçük koyu nokta var mı? / Kitlenin yavaş büyümesi var mı?
**Kapsam sınırı:** Kaynak epidermoid ve pilar kist için bu adın kullanılabildiğini belirtir; histolojik alt tür seçilmez.
**Kaynak:** [NHS · Skin cyst types](https://www.nhs.uk/conditions/skin-cyst/) (kontrol: 2026-10-18)

### 84. Seboreik dermatit — `seborrheic dermatitis`

Seboreik dermatit saçlı deri ve yüz gibi yağlı bölgelerde pullanma, kepek ve kaşıntı yapabilir. Yağlı, beyaz veya sarı pullu alanlar görülebilir.

**Temel belirtiler:** Saçlı deride kuruluk veya kepek, Saçlı deride kaşıntı, Ciltte kuruluk veya pullanma, Ciltte yağlı beyaz veya sarı pullanma.
**Ayırt edici bilgiler:** Saçlı deride kuruluk veya kepek, Ciltte yağlı beyaz veya sarı pullanma.
**Takip soruları:** Ciltte yağlı beyaz veya sarı pullanma var mı? / Saçlı deride kuruluk veya kepek var mı?
**Kaynak:** [Mayo Clinic · Seborrheic dermatitis](https://www.mayoclinic.org/diseases-conditions/seborrheic-dermatitis/symptoms-causes/syc-20352710) (kontrol: 2026-10-18)

### 85. Seboreik keratoz — `seborrheic keratosis`

Seboreik keratoz cilt üzerinde yapışmış gibi görünen, mumsu veya pullu bir oluşumdur. Bazen kaşıntı veya tahriş olabilir; başka lezyonlarla karışabileceğinden muayene önemlidir.

**Temel belirtiler:** Deride büyüyen oluşum, Cilde yapışmış gibi duran mumsu veya pullu oluşum, Kaşıntı.
**Ayırt edici bilgiler:** Cilde yapışmış gibi duran mumsu veya pullu oluşum.
**Takip soruları:** Cilde yapışmış gibi duran mumsu veya pullu oluşum var mı? / Kaşıntı var mı?
**Kapsam sınırı:** Fotoğrafsız veya muayenesiz iyi huylu olduğu kesin söylenmez.
**Kaynak:** [Cleveland Clinic · Seborrheic keratosis](https://my.clevelandclinic.org/health/diseases/21721-seborrheic-keratosis) (kontrol: 2026-10-18)

### 86. Sinüs bradikardisi — `sinus bradycardia`

Sinüs bradikardisi kalp hızının yavaş olduğu bir ritimdir ve her zaman belirti vermez. Bazı kişilerde yorgunluk, baş dönmesi, çarpıntı veya nefes darlığı olabilir.

**Temel belirtiler:** Kalp hızında azalma, Baş dönmesi, Yorgunluk, Çarpıntı.
**Ayırt edici bilgiler:** Kalp hızında azalma.
**Takip soruları:** Kalp hızında azalma var mı? / Yorgunluk var mı?
**Kapsam sınırı:** Çarpıntı hızlı kalp atımıyla ya da ölçülmüş yavaş ritimle otomatik eşitlenmez; ritim değerlendirmesi gerekir.
**Kaynak:** [Cleveland Clinic · Sinus bradycardia](https://my.clevelandclinic.org/health/diseases/22473-sinus-bradycardia) (kontrol: 2026-10-18)

### 87. Omurga kanalında daralma — `spinal stenosis`

Omurga kanalındaki daralma sinirleri etkileyebilir. Boyun veya bel ağrısı, kol veya bacaklarda karıncalanma ve güçsüzlük olabilir; yerleşim ve yürümeyle ilişki sorulur.

**Temel belirtiler:** Boyun ağrısı, Bel ağrısı, Karıncalanma, Bacakta güçsüzlük.
**Ayırt edici bilgiler:** Boyun ağrısı, Bel ağrısı, Karıncalanma.
**Takip soruları:** Bacak yakınmanız yürürken artıp oturunca hafifliyor mu? / Karıncalanma var mı?
**Kapsam sınırı:** Kanal daralması metinle doğrulanmaz.
**Kaynak:** [Cleveland Clinic · Spinal stenosis](https://my.clevelandclinic.org/health/diseases/17499-spinal-stenosis) (kontrol: 2026-10-18)

### 88. Spondiloz — `spondylosis`

Spondiloz omurgada yaşla ilişkili yıpranma değişikliklerini anlatır. Boyun bölgesinde olduğunda boyun-omuz ağrısı veya sertlik ve baş ağrısı görülebilir.

**Temel belirtiler:** Boyun ağrısı, Omuz ağrısı, Boyunda gerginlik, Baş ağrısı.
**Ayırt edici bilgiler:** Boyun ağrısı, Boyunda gerginlik.
**Takip soruları:** Omuz ağrısı var mı? / Boyunda gerginlik var mı?
**Kapsam sınırı:** Kaynak boyun alt türünü açıklar; model etiketinden omurga seviyesi kesin atanmaz.
**Kaynak:** [NHS · Cervical spondylosis](https://www.nhs.uk/conditions/cervical-spondylosis/) (kontrol: 2026-10-18)

### 89. Burkulma veya zorlanma — `sprain or strain`

Burkulma veya zorlanmada ağrı, hassasiyet, şişlik, morarma veya kas spazmı olabilir. Yakınmanın yaralanma veya zorlanma sonrasında başlaması önemli bağlamdır.

**Temel belirtiler:** Eklem ağrısı, Kas ağrısı, Morarma, Eklemlerde şişlik, Kas spazmı.
**Ayırt edici bilgiler:** Yakınma öncesinde yaralanma veya zorlanma.
**Takip soruları:** Yakınmanızdan önce o bölgede yaralanma veya zorlanma oldu mu? / Morarma var mı?
**Kapsam sınırı:** Kırık ya da ciddi yaralanma bu sohbetle dışlanmaz.
**Kaynak:** [NHS · Sprains and strains](https://www.nhs.uk/conditions/sprains-and-strains/) (kontrol: 2026-10-18)

### 90. Streptokokal boğaz enfeksiyonu — `strep throat`

Streptokokal boğaz enfeksiyonu boğaz ve bademciklerde bakteriyel enfeksiyondur. Ateş, yutarken ağrı ve şiş bademcikler görülebilir; doğrulama için sağlık değerlendirmesi ve test gerekebilir.

**Temel belirtiler:** Boğaz ağrısı, Ateş, Yutarken ağrı, Bademciklerde şişlik veya kızarıklık, Lenf bezlerinde şişme.
**Ayırt edici bilgiler:** Boğaz ağrısı, Yutarken ağrı, Bademciklerde şişlik veya kızarıklık.
**Takip soruları:** Bademciklerde şişlik veya kızarıklık var mı? / Yutarken ağrı var mı?
**Kaynak:** [CDC · About Strep Throat](https://www.cdc.gov/group-a-strep/about/strep-throat.html) (kontrol: 2026-10-18)

### 91. Arpacık — `stye`

Arpacık göz kapağında gelişen küçük ve ağrılı bir şişliktir. Kapağın çevresinde kızarıklık, şişlik ve sulanma görülebilir.

**Temel belirtiler:** Göz kapağında kitle, Göz kapağında ağrı, Göz kapağında şişlik, Göz yaşarması.
**Ayırt edici bilgiler:** Göz kapağında kitle.
**Takip soruları:** Göz kapağında ağrı var mı? / Göz kapağında şişlik var mı?
**Kaynak:** [NHS · Stye](https://www.nhs.uk/conditions/stye/) (kontrol: 2026-10-18)

### 92. Tendinit — `tendinitis`

Tendinit kası kemiğe bağlayan tendonda tahriş ve şişmedir. Hareketle artan ağrı, şişlik ve bazen gıcırtı hissi olabilir.

**Temel belirtiler:** Eklem ağrısı, Ağrının ilgili bölgeyi hareket ettirmekle artması, Eklemlerde şişlik, Hareket sırasında tendon boyunca gıcırtı hissi.
**Ayırt edici bilgiler:** Ağrının ilgili bölgeyi hareket ettirmekle artması, Hareket sırasında tendon boyunca gıcırtı hissi.
**Takip soruları:** Hareket sırasında tendon boyunca gıcırtı hissi var mı? / Ağrının ilgili bölgeyi hareket ettirmekle artması var mı?
**Kapsam sınırı:** Ağrının yeri ve muayene olmadan belirli tendon tanısı konmaz.
**Kaynak:** [NHS · Tendonitis](https://www.nhs.uk/conditions/tendonitis/) (kontrol: 2026-10-18)

### 93. Gerilim tipi baş ağrısı — `tension headache`

Gerilim tipi baş ağrısında başın iki tarafında, yüzde veya boyunda baskı ve sıkışma hissi olabilir. Hassasiyet eşlik edebilir.

**Temel belirtiler:** Baş ağrısı, Boyunda gerginlik.
**Ayırt edici bilgiler:** Baş ağrısı.
**Takip soruları:** Boyunda gerginlik var mı?
**Kaynak:** [NHS · Tension headaches](https://www.nhs.uk/conditions/tension-headaches/) (kontrol: 2026-10-18)

### 94. Diş apsesi — `tooth abscess`

Diş apsesi diş veya diş etinde enfeksiyona bağlı irin birikmesidir. Şiddetli diş ağrısı, yüz veya çenede şişlik, kötü tat, hassasiyet ve ateş olabilir; acil diş hekimi değerlendirmesi gerekir.

**Temel belirtiler:** Diş ağrısı, Diş eti ağrısı, Yüz veya çenede şişlik, Ateş, Sıcak, soğuk veya tatlıyla diş hassasiyeti.
**Ayırt edici bilgiler:** Diş ağrısı, Diş eti ağrısı.
**Takip soruları:** Yüz veya çenede şişlik var mı? / Ağızda kötü tat var mı?
**Kapsam sınırı:** Nefes alma veya yutma güçlüğü gibi acil bulgular ayrıca önceliklendirilir.
**Kaynak:** [NHS · Dental abscess](https://www.nhs.uk/conditions/dental-abscess/) (kontrol: 2026-10-18)

### 95. Diş hastalığı — `tooth disorder`

Diş hastalığı çürük, apse, gömülü diş ve diş yaralanmaları gibi farklı durumları kapsayan genel bir addır. Diş ağrısı, dişin renginde veya biçiminde değişiklik ve aşınma görülebilir.

**Temel belirtiler:** Diş ağrısı, Dişte renk değişikliği, Dişin biçiminde değişiklik.
**Ayırt edici bilgiler:** Diş ağrısı, Dişte renk değişikliği, Dişin biçiminde değişiklik.
**Takip soruları:** Dişte renk değişikliği var mı? / Dişin biçiminde değişiklik var mı?
**Kapsam sınırı:** Genel sınıftan belirli bir diş hastalığı sonucu çıkarılmaz.
**Kaynak:** [MedlinePlus · Tooth disorders](https://medlineplus.gov/toothdisorders.html) (kontrol: 2026-10-18)

### 96. İdrar yolu enfeksiyonu — `urinary tract infection`

İdrar yolu enfeksiyonu farklı idrar yolu bölgelerini etkileyebilir. İdrarda yanma veya ağrı, sık idrara çıkma, kanlı idrar ve alt karın yakınmaları görülebilir.

**Temel belirtiler:** İdrar yaparken ağrı, İdrar yaparken yanma, Sık idrara çıkma, İdrarda kan, Alt karın ağrısı.
**Ayırt edici bilgiler:** İdrar yaparken ağrı, İdrar yaparken yanma, Sık idrara çıkma.
**Takip soruları:** Ateş var mı? / İdrarda kan var mı?
**Kapsam sınırı:** Genel sınıftan enfeksiyon bölgesi veya etkeni kesin seçilmez.
**Kaynak:** [NHS · Urinary tract infections](https://www.nhs.uk/conditions/urinary-tract-infections-utis/) (kontrol: 2026-10-18)

### 97. İdrar yolu tıkanıklığı — `urinary tract obstruction`

İdrar yolunda tıkanma mesanenin boşalmasını güçleştirebilir. Zayıf akım, idrara başlama güçlüğü, az idrar ve alt karın yakınmaları olabilir. İdrar yapamama acil değerlendirme gerektirir.

**Temel belirtiler:** İdrara başlamada güçlük, İdrar akımında zayıflama, İdrar yapamama, Alt karın ağrısı.
**Ayırt edici bilgiler:** İdrara başlamada güçlük, İdrar akımında zayıflama, İdrar yapamama.
**Takip soruları:** İdrar akımında zayıflama var mı? / İdrar yapamama var mı?
**Kapsam sınırı:** Kaynak idrar retansiyonunu açıklar; her retansiyon tıkanıklık değildir ve neden muayenesiz seçilmez.
**Kaynak:** [NIDDK · Urinary retention symptoms and causes](https://www.niddk.nih.gov/health-information/urologic-diseases/urinary-retention/symptoms-causes) (kontrol: 2026-10-18)

### 98. Vajinal mantar enfeksiyonu — `vaginal yeast infection`

Vajinal mantar enfeksiyonunda kaşıntı, tahriş, beyaz yoğun akıntı ve idrar yaparken veya cinsel ilişkide sızlama olabilir. Bu yakınmalar tek başına mantar tanısı koydurmaz.

**Temel belirtiler:** Vajinada kaşıntı, Yoğun beyaz vajinal akıntı, İdrar yaparken ağrı, Cinsel ilişkide ağrı.
**Ayırt edici bilgiler:** Vajinada kaşıntı, Yoğun beyaz vajinal akıntı.
**Takip soruları:** Yoğun beyaz vajinal akıntı var mı? / Vajinada kaşıntı var mı?
**Kapsam sınırı:** Diğer vajinit nedenleri değerlendirilmelidir.
**Kaynak:** [NHS · Thrush](https://www.nhs.uk/conditions/thrush-in-men-and-women/) (kontrol: 2026-10-18)

### 99. Vajinit — `vaginitis`

Vajinit vajinanın iltihaplanmasıdır; kaşıntı, ağrı, kuruluk, değişen akıntı ve idrar veya ilişki sırasında ağrı olabilir. Enfeksiyon veya tahriş gibi farklı nedenleri vardır.

**Temel belirtiler:** Vajinada kaşıntı, Vajinal akıntı, Vajinada kuruluk, Cinsel ilişkide ağrı.
**Ayırt edici bilgiler:** Vajinada kaşıntı, Vajinal akıntı, Vajinada kuruluk.
**Takip soruları:** Vajinal akıntı var mı? / Vajinada kuruluk var mı?
**Kapsam sınırı:** Neden veya etken yalnız belirtilerden seçilmez.
**Kaynak:** [NHS · Vaginitis](https://www.nhs.uk/conditions/vaginitis/) (kontrol: 2026-10-18)

### 100. Varikosel — `varicocele of the testicles`

Varikosel testis torbasındaki toplardamarların genişlemesidir. Sıklıkla belirti vermez; künt ağrı, şişlik veya damarların belirginleşmesi olabilir. Ağrı yatınca hafifleyebilir.

**Temel belirtiler:** Testis ağrısı, Testis torbasında şişlik, Testis torbasında kitle.
**Ayırt edici bilgiler:** Testis ağrısı, Testis torbasında şişlik, Testis torbasında kitle.
**Takip soruları:** Testis torbasında şişlik var mı? / Ağrınız yatınca hafifliyor mu?
**Kapsam sınırı:** Ani şiddetli testis ağrısı bu kayda dayanarak açıklanamaz.
**Kaynak:** [Cleveland Clinic · Varicocele](https://my.clevelandclinic.org/health/diseases/15239-varicocele of the testicles) (kontrol: 2026-10-18)

### 101. Viral döküntü — `viral exanthem`

Viral ekzantem viral enfeksiyonla birlikte görülen yaygın döküntüdür. Ateş, yorgunluk veya vücut ağrısı eşlik edebilir; ilaç ve diğer döküntü nedenlerinden ayırmak gerekir.

**Temel belirtiler:** Deri döküntüsü, Ateş, Yorgunluk, Kas ağrısı.
**Ayırt edici bilgiler:** Deri döküntüsü.
**Takip soruları:** Deri döküntüsü var mı? / Ateş var mı?
**Kapsam sınırı:** Her döküntü viral kabul edilmez.
**Kaynak:** [Cleveland Clinic · Viral exanthem rash](https://my.clevelandclinic.org/health/diseases/22510-viral-exanthem-rash) (kontrol: 2026-10-18)

### 102. Vulvodini — `vulvodynia`

Vulvodini dış genital bölgede en az üç ay süren, belirli bir nedeni saptanamayan ağrıdır. Yanma, batma veya dokunmayla ve cinsel ilişkiyle ağrı olabilir; diğer nedenlerin dışlanması gerekir.

**Temel belirtiler:** Dış genital bölgede ağrı, Cinsel ilişkide ağrı, Dış genital bölgede tahriş.
**Ayırt edici bilgiler:** Dış genital bölge ağrısının en az üç aydır sürmesi.
**Takip soruları:** Dış genital bölgedeki ağrınız en az üç aydır sürüyor mu? / Dış genital bölgeye dokununca ağrı oluyor mu?
**Kapsam sınırı:** Süre ve nedenin bilinmemesi otomatik kabul edilmez.
**Kaynak:** [NHS · Vulvodynia](https://www.nhs.uk/conditions/vulvodynia/) (kontrol: 2026-10-18)

## Değiştirilen veya eklenen dosyalar

- `conditions_102.json`, `condition_catalog.py`: 102 kaydın ayrı kaynak kataloğu; özgün `symptom_compatibility.json` korunur.
- `turkish_nlp.py`, `labels.py`, `web_safety.py`: günlük Türkçe, ayrı bağlam gözlemleri, ek kaynaklı acil kontroller.
- `symptom_compatibility.py`, `followup_prompts.py`, `model_102.py`: kayıtlı LR korunarak kaynak katmanı ve adayla ilişkili soru seçimi.
- `conversation.py`, `health_scope.py`: kaynaklı açıklama ve genel bilgi yönlendirmesi, acil önceliği.
- `test_expansion_102.py`, `test_followup_expansion.py`, `test_symptom_compatibility.py`, `test_backend_102.py`: yeni testler ve kapsam genişlemesine uygun beklentiler.
- `run_expansion_checks.py`, `record_condition_batch.py`, `reviewed_batches/batch_01.py`–`batch_18.py`: küçük grup kaynak kayıtları ve test günlükleri. Sunucu çalışırken araştırma veya eğitim yapılmaz.
- `check_expansion_conversations.py`, `validate_migration_102.py`, `smoke_chat.py`: sohbet, HTTP ve bütünlük denetimi; yerelleştirilmiş karın ağrısının yeni kaynak kapsamı dikkate alınır.
- `build_expansion_report.py`, `EXPANSION_102_REPORT.md`, `README.md`, `migration_reports/expansion_102/` ve doğrulama çıktıları: yeniden üretilebilir raporlama.

## Yeniden çalıştırma

```powershell
python -B health_web/run_expansion_checks.py latest
python -B health_web/check_expansion_conversations.py
python -B health_web/validate_migration_102.py
python -B health_web/build_expansion_report.py
python -B health_web/app.py
```

Uygulama: http://127.0.0.1:5000. Yeni katalog önbelleği için çalışan Flask sürecini yeniden başlatın.
