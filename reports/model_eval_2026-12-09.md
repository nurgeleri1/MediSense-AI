# model_102 değerlendirmesi (2026-12-09)

Komut: `python -m health_web.model_eval`. Ölçülen model: `health_web/models_102/logistic_regression.joblib` (uygulamanın kullandığı model; yükleme sırasında model, metadata ve CSV SHA-256 değerleri doğrulandı).

> **Önemli:** Bütün sayılar sentetik veri setine aittir. Gerçek hastalarda doğruluk ölçülmemiştir; ayrıntı "Sınırlamalar" bölümünde.

## Veri ve bölme

| Öğe | Değer |
|---|---|
| Veri | `health_web/data/medisense_secili_hastaliklar.csv` |
| Satır | 66,831 |
| Hastalık (sınıf) | 102 |
| Belirti (özellik, 0/1) | 263 |
| Satır başına belirti | ort. 5.93, en az 1, en çok 12 |
| Hastalık başına örnek | en az 155 (tension headache), medyan 619, en çok 1203 (hypoglycemia) |
| Bölme | `train_medisense_102.group_split` aynen kullanıldı: GroupShuffleSplit, test %20, seed 42; aynı belirti vektörleri aynı tarafta tutulur. Veride tekrar eden vektör olmadığı için bu pratikte basit rastgele bölmedir; katmanlı (stratified) değildir. |
| Eğitim / test | 53,464 / 13,367 (metadata.json ile aynı) |
| Testte eğitimde olmayan sınıf | 0 |

### Sızıntı (leakage) kontrolü

| Kontrol | Sonuç |
|---|---|
| Tam aynı satır (belirtiler + etiket) | 0 |
| Aynı belirti vektörü (veri setinin tamamında) | 0 |
| Hem eğitimde hem testte bulunan vektör | 0 |
| Test satırının en yakın eğitim satırına uzaklığı 1 belirti | 13,044 (97.58%) |
| Uzaklık 2 | 323 (2.42%) |
| Uzaklık 3 | 0 (0.00%) |
| Uzaklık 4 ve üstü | 0 (0.00%) |
| En yakın eğitim satırı aynı hastalık (1-NN) | 89.38% |

Birebir kopya sızıntısı yoktur. Ancak test satırlarının çoğu, eğitimdeki bir satırdan yalnız bir-iki belirtiyle ayrılır; bu, sentetik üretimin doğal sonucudur ve test sonucunun neden bu kadar yüksek olduğunu açıklar.

## Test sonuçları (ayrılmış test seti)

| Ölçüt | Değer |
|---|---|
| Doğruluk (accuracy) | 96.12% |
| Makro F1 | 0.9595 |
| Ağırlıklı F1 | 0.9614 |
| İlk 3 doğruluğu (top-3) | 99.85% |
| Taban çizgisi: hep en sık sınıf (gout) | 1.59% |
| Rastgele tahmin (1/102) | 0.98% |

## 5 katlı çapraz doğrulama

Tüm veri üzerinde StratifiedKFold (5 kat, karıştırmalı, seed 42). Her katta eğitim betiğindeki ayarlarla (LogisticRegression, lbfgs, max_iter=1200) yeni bir model eğitilir; kayıtlı model değişmez.

| Ölçüt | Ortalama | Std. sapma | Katlar |
|---|---|---|---|
| Doğruluk | 95.70% | 0.09% | 95.59, 95.71, 95.80, 95.80, 95.59 |
| Makro F1 | 0.9544 | 0.0014 | 0.9525, 0.9546, 0.9557, 0.9561, 0.9530 |

## Az belirtiyle test (gerçek kullanıma daha yakın)

Eğitim betiğinin yöntemi: test satırlarından rastgele yalnız k belirti bırakılır (her k için en çok 5.000 satır, seed 242). Sohbette kullanıcılar çoğu zaman 2-3 belirti yazar.

| Kalan belirti | Örnek | Doğruluk | Makro F1 | İlk 3 |
|---|---|---|---|---|
| 2 | 5000 | 53.10% | 0.5095 | 81.56% |
| 3 | 5000 | 71.92% | 0.7054 | 93.72% |
| 4 | 5000 | 85.80% | 0.8488 | 97.96% |

## En kötü 15 hastalık (F1'e göre)

| # | Hastalık | Precision | Recall | F1 | Test örneği | Eğitim örneği |
|---|---|---|---|---|---|---|
| 1 | Böbrek taşı (kidney stone) | 0.735 | 0.765 | 0.750 | 98 | 406 |
| 2 | Böbrek enfeksiyonu (piyelonefrit) (pyelonephritis) | 0.764 | 0.786 | 0.775 | 103 | 441 |
| 3 | Enfeksiyöz gastroenterit (infectious gastroenteritis) | 0.866 | 0.791 | 0.827 | 172 | 724 |
| 4 | KOAH (chronic obstructive pulmonary disease (copd)) | 0.785 | 0.911 | 0.843 | 112 | 446 |
| 5 | Enfeksiyon dışı gastroenterit (noninfectious gastroenteritis) | 0.834 | 0.877 | 0.855 | 195 | 679 |
| 6 | Safra taşı (gallstone) | 0.825 | 0.897 | 0.859 | 126 | 512 |
| 7 | Nevralji (neuralgia) | 0.821 | 0.902 | 0.860 | 51 | 223 |
| 8 | Akut orta kulak iltihabı (acute otitis media) | 0.848 | 0.933 | 0.889 | 90 | 297 |
| 9 | İdrar yolu enfeksiyonu (urinary tract infection) | 0.908 | 0.881 | 0.895 | 135 | 493 |
| 10 | Seboreik keratoz (seborrheic keratosis) | 0.934 | 0.877 | 0.904 | 81 | 252 |
| 11 | Saç mantarı enfeksiyonu (fungal infection of the hair) | 0.919 | 0.895 | 0.907 | 153 | 777 |
| 12 | Akut bronşit (acute bronchitis) | 0.948 | 0.872 | 0.909 | 188 | 768 |
| 13 | Dejeneratif disk hastalığı (degenerative disc disease) | 0.895 | 0.925 | 0.910 | 120 | 427 |
| 14 | Deri mantarı enfeksiyonu (fungal infection of the skin) | 0.880 | 0.957 | 0.917 | 69 | 268 |
| 15 | Safra kesesi iltihabı (cholecystitis) | 0.948 | 0.893 | 0.920 | 206 | 842 |

## En çok karıştırılan 10 hastalık çifti

| # | Hastalık A | Hastalık B | Toplam hata | A → B | B → A |
|---|---|---|---|---|---|
| 1 | Enfeksiyöz gastroenterit (infectious gastroenteritis) | Enfeksiyon dışı gastroenterit (noninfectious gastroenteritis) | 53 | 33 | 20 |
| 2 | Safra kesesi iltihabı (cholecystitis) | Safra taşı (gallstone) | 32 | 22 | 10 |
| 3 | Böbrek taşı (kidney stone) | Böbrek enfeksiyonu (piyelonefrit) (pyelonephritis) | 31 | 17 | 14 |
| 4 | Akut bronşit (acute bronchitis) | KOAH (chronic obstructive pulmonary disease (copd)) | 26 | 20 | 6 |
| 5 | Böbrek enfeksiyonu (piyelonefrit) (pyelonephritis) | İdrar yolu enfeksiyonu (urinary tract infection) | 13 | 8 | 5 |
| 6 | Temas dermatiti (contact dermatitis) | Egzama (eczema) | 12 | 0 | 12 |
| 7 | Saç mantarı enfeksiyonu (fungal infection of the hair) | Sedef hastalığı (psoriasis) | 12 | 9 | 3 |
| 8 | Diş eti hastalığı (gum disease) | Diş hastalığı (tooth disorder) | 12 | 10 | 2 |
| 9 | Dejeneratif disk hastalığı (degenerative disc disease) | Spondiloz (spondylosis) | 10 | 4 | 6 |
| 10 | Böbrek taşı (kidney stone) | İdrar yolu enfeksiyonu (urinary tract infection) | 10 | 2 | 8 |

"A → B": gerçek hastalık A iken model B dedi.

## Karışıklık matrisi

- `reports/model_eval_2026-12-09_confusion.png`: satırlar gerçek hastalık, sütunlar tahmin; her satır 1'e normalleştirildi. Koyu köşegen = doğru tahmin.
- `reports/model_eval_2026-12-09_confusion_errors.png`: köşegen gizli, renk ölçeği yalnız hatalara göre; köşegen dışındaki koyu hücreler sistematik karışıklıklardır.

## Sınırlamalar

- **Veri sentetiktir.** Eğitim betiğinin metadata notu: "Synthetic-dataset evaluation only; not clinical accuracy or validation." Satırlar gerçek hasta kayıtları değildir; hastalık-belirti listelerinden üretilmiş örneklerdir. Depoda veri setinin özgün kaynağı ve üretim yöntemi kayıtlı değildir (doğrulanmadı).
- **Yüksek test doğruluğu gerçek kullanımdaki başarıyı göstermez.** Test satırları eğitimle aynı üretim sürecinden gelir; %97.58 test satırı eğitimdeki bir satırdan yalnız bir belirtiyle ayrılır. Model bu sentetik örüntüyü öğrenir; gerçek hastaların belirti dağılımı ölçülmedi.
- **Az belirtide başarı belirgin düşer:** 2 belirtiyle doğruluk %53.10. Sohbette kullanıcıların yazdığı belirti sayısı bu duruma daha yakındır.
- **Etiketler tek hastalıktır.** Gerçekte bir kişide birden çok durum, yaş, cinsiyet, süre, şiddet ve risk etkenleri bulunur; veri setinde bunlar yoktur. Belirtiler yalnız var/yok (0/1) bilgisidir.
- **Sınıf dağılımı gerçek sıklığı yansıtmaz.** Örneğin migren ve gerilim tipi baş ağrısı en az örneğe sahiptir; toplumda en sık durumlardandır. Sınıf oranları önsel olasılık olarak yorumlanamaz.
- **Uygulamadaki ek katmanlar ölçülmedi.** Bu rapor yalnız modelin ham tahminini ölçer; Türkçe metin anlama, acil durum kuralları ve aday filtreleri ayrı testlerle değerlendirilir.
- Bu sonuç klinik doğrulama değildir; uygulama tanı koymaz.

Çalışma süresi: 143 sn.

## Ek: tüm hastalıklar (F1'e göre artan)

| Hastalık | Precision | Recall | F1 | Test | Eğitim |
|---|---|---|---|---|---|
| Böbrek taşı (kidney stone) | 0.735 | 0.765 | 0.750 | 98 | 406 |
| Böbrek enfeksiyonu (piyelonefrit) (pyelonephritis) | 0.764 | 0.786 | 0.775 | 103 | 441 |
| Enfeksiyöz gastroenterit (infectious gastroenteritis) | 0.866 | 0.791 | 0.827 | 172 | 724 |
| KOAH (chronic obstructive pulmonary disease (copd)) | 0.785 | 0.911 | 0.843 | 112 | 446 |
| Enfeksiyon dışı gastroenterit (noninfectious gastroenteritis) | 0.834 | 0.877 | 0.855 | 195 | 679 |
| Safra taşı (gallstone) | 0.825 | 0.897 | 0.859 | 126 | 512 |
| Nevralji (neuralgia) | 0.821 | 0.902 | 0.860 | 51 | 223 |
| Akut orta kulak iltihabı (acute otitis media) | 0.848 | 0.933 | 0.889 | 90 | 297 |
| İdrar yolu enfeksiyonu (urinary tract infection) | 0.908 | 0.881 | 0.895 | 135 | 493 |
| Seboreik keratoz (seborrheic keratosis) | 0.934 | 0.877 | 0.904 | 81 | 252 |
| Saç mantarı enfeksiyonu (fungal infection of the hair) | 0.919 | 0.895 | 0.907 | 153 | 777 |
| Akut bronşit (acute bronchitis) | 0.948 | 0.872 | 0.909 | 188 | 768 |
| Dejeneratif disk hastalığı (degenerative disc disease) | 0.895 | 0.925 | 0.910 | 120 | 427 |
| Deri mantarı enfeksiyonu (fungal infection of the skin) | 0.880 | 0.957 | 0.917 | 69 | 268 |
| Safra kesesi iltihabı (cholecystitis) | 0.948 | 0.893 | 0.920 | 206 | 842 |
| Diş hastalığı (tooth disorder) | 0.875 | 0.972 | 0.921 | 72 | 305 |
| Sedef hastalığı (psoriasis) | 0.896 | 0.950 | 0.922 | 100 | 497 |
| Spondiloz (spondylosis) | 0.956 | 0.899 | 0.926 | 168 | 738 |
| Temas dermatiti (contact dermatitis) | 0.878 | 0.983 | 0.927 | 117 | 541 |
| Omurga kanalında daralma (spinal stenosis) | 0.952 | 0.908 | 0.929 | 173 | 719 |
| Diş eti hastalığı (gum disease) | 0.983 | 0.885 | 0.931 | 130 | 537 |
| Egzama (eczema) | 0.957 | 0.912 | 0.934 | 194 | 779 |
| Kas spazmı (muscle spasm) | 0.947 | 0.935 | 0.941 | 77 | 360 |
| Fibromiyalji (fibromyalgia) | 0.917 | 0.971 | 0.943 | 68 | 314 |
| Molluskum kontagiozum (molluscum contagiosum) | 0.977 | 0.913 | 0.944 | 46 | 158 |
| Kronik sinüzit (chronic sinusitis) | 0.940 | 0.951 | 0.945 | 82 | 336 |
| Astım (asthma) | 0.945 | 0.952 | 0.949 | 126 | 523 |
| Kulak kiri tıkanıklığı (ear wax impaction) | 0.987 | 0.918 | 0.951 | 85 | 342 |
| Soğuk algınlığı (common cold) | 0.957 | 0.950 | 0.953 | 140 | 563 |
| Disk fıtığı (herniated disk) | 0.945 | 0.963 | 0.954 | 108 | 502 |
| Diş apsesi (tooth abscess) | 0.922 | 0.990 | 0.955 | 96 | 334 |
| Tendinit (tendinitis) | 0.946 | 0.967 | 0.957 | 91 | 394 |
| Seboreik dermatit (seborrheic dermatitis) | 0.986 | 0.932 | 0.958 | 148 | 527 |
| İdrar yolu tıkanıklığı (urinary tract obstruction) | 0.965 | 0.954 | 0.960 | 87 | 351 |
| Zatürre (pneumonia) | 0.969 | 0.954 | 0.961 | 194 | 774 |
| Orta kulak iltihabı (otitis media) | 0.977 | 0.947 | 0.962 | 132 | 516 |
| Divertiküloz (diverticulosis) | 0.941 | 0.985 | 0.962 | 65 | 362 |
| Aktinik keratoz (actinic keratosis) | 0.959 | 0.967 | 0.963 | 120 | 459 |
| Viral konjonktivit (conjunctivitis due to virus) | 0.976 | 0.952 | 0.964 | 84 | 304 |
| Akut sinüzit (acute sinusitis) | 0.984 | 0.948 | 0.966 | 134 | 557 |
| Vajinal mantar enfeksiyonu (vaginal yeast infection) | 0.971 | 0.962 | 0.966 | 104 | 333 |
| Konjonktivit (conjunctivitis) | 0.962 | 0.974 | 0.968 | 155 | 595 |
| Sistit (cystitis) | 0.980 | 0.956 | 0.968 | 206 | 764 |
| Viral döküntü (viral exanthem) | 0.979 | 0.959 | 0.969 | 97 | 346 |
| Dış kulak iltihabı (otitis externa (swimmer's ear)) | 0.973 | 0.966 | 0.969 | 148 | 585 |
| Mide fıtığı (hiatal hernia) | 0.978 | 0.967 | 0.972 | 180 | 588 |
| Burkulma veya zorlanma (sprain or strain) | 0.975 | 0.971 | 0.973 | 239 | 885 |
| Mevsimsel alerji (saman nezlesi) (seasonal allergies (hay fever)) | 0.967 | 0.980 | 0.974 | 151 | 630 |
| Yemek borusu iltihabı (esophagitis) | 0.963 | 0.986 | 0.974 | 211 | 934 |
| İmpetigo (impetigo) | 0.970 | 0.980 | 0.975 | 99 | 379 |
| Alerjik konjonktivit (conjunctivitis due to allergy) | 0.970 | 0.982 | 0.976 | 227 | 888 |
| Osteoartrit (osteoarthritis) | 0.974 | 0.981 | 0.977 | 155 | 623 |
| Vajinit (vaginitis) | 0.987 | 0.969 | 0.978 | 160 | 586 |
| Gastroözofageal reflü (gastroesophageal reflux disease (gerd)) | 0.978 | 0.978 | 0.978 | 46 | 226 |
| Streptokokal boğaz enfeksiyonu (strep throat) | 0.967 | 0.990 | 0.979 | 207 | 928 |
| Göz kapağı iltihabı (blepharitis) | 0.983 | 0.975 | 0.979 | 120 | 470 |
| Kronik kabızlık (chronic constipation) | 0.982 | 0.976 | 0.979 | 170 | 601 |
| Divertikülit (diverticulitis) | 0.973 | 0.986 | 0.979 | 217 | 859 |
| Rozasea (rosacea) | 0.974 | 0.987 | 0.980 | 75 | 337 |
| Gastrit (gastritis) | 0.963 | 1.000 | 0.981 | 77 | 352 |
| Tırnak mantarı (onychomycosis) | 0.964 | 1.000 | 0.981 | 53 | 208 |
| Grip (flu) | 1.000 | 0.964 | 0.982 | 84 | 378 |
| Vulvodini (vulvodynia) | 0.975 | 0.991 | 0.983 | 233 | 915 |
| Kronik orta kulak iltihabı (chronic otitis media) | 0.967 | 1.000 | 0.983 | 87 | 372 |
| Lipom (lipoma) | 0.989 | 0.978 | 0.984 | 92 | 406 |
| Siyatik (sciatica) | 0.979 | 0.989 | 0.984 | 94 | 380 |
| Şalazyon (chalazion) | 0.980 | 0.990 | 0.985 | 98 | 360 |
| Panik bozukluğu (panic disorder) | 0.982 | 0.988 | 0.985 | 166 | 596 |
| Periferik sinir bozukluğu (peripheral nerve disorder) | 0.991 | 0.982 | 0.986 | 221 | 925 |
| Kronik sırt ağrısı (chronic back pain) | 0.987 | 0.987 | 0.987 | 150 | 625 |
| Östaki tüpü işlev bozukluğu (eustachian tube dysfunction (ear disorder)) | 0.987 | 0.987 | 0.987 | 151 | 619 |
| Kaygı bozukluğu (anxiety) | 0.991 | 0.983 | 0.987 | 231 | 914 |
| Tırnak batması (ingrown toe nail) | 1.000 | 0.976 | 0.988 | 84 | 373 |
| Diş çürüğü (dental caries) | 0.996 | 0.983 | 0.990 | 242 | 836 |
| Sebase kist (sebaceous cyst) | 0.986 | 0.993 | 0.990 | 146 | 613 |
| Prostatit (prostatitis) | 0.981 | 1.000 | 0.990 | 102 | 356 |
| Akut bronşiolit (acute bronchiolitis) | 0.991 | 0.991 | 0.991 | 218 | 899 |
| Alerji (allergy) | 0.982 | 1.000 | 0.991 | 163 | 604 |
| Ağızda pamukçuk (oral thrush (yeast infection)) | 1.000 | 0.983 | 0.992 | 121 | 394 |
| Demir eksikliği anemisi (iron deficiency anemia) | 0.992 | 0.992 | 0.992 | 121 | 406 |
| Nedeni belirlenmemiş kaşıntı (itching of unknown cause) | 1.000 | 0.984 | 0.992 | 63 | 235 |
| Pişik (diaper rash) | 1.000 | 0.986 | 0.993 | 142 | 653 |
| Gut (gout) | 0.986 | 1.000 | 0.993 | 212 | 976 |
| Kasık fıtığı (inguinal hernia) | 1.000 | 0.986 | 0.993 | 74 | 296 |
| Hemoroid (hemorrhoids) | 1.000 | 0.988 | 0.994 | 162 | 594 |
| Nedeni belirlenmemiş göz kuruluğu (dry eye of unknown cause) | 1.000 | 0.988 | 0.994 | 86 | 368 |
| Larenjit (laryngitis) | 0.989 | 1.000 | 0.995 | 93 | 409 |
| Varikosel (varicocele of the testicles) | 0.989 | 1.000 | 0.995 | 93 | 431 |
| Arpacık (stye) | 1.000 | 0.994 | 0.997 | 167 | 629 |
| İyi huylu prostat büyümesi (benign prostatic hyperplasia (bph)) | 0.996 | 1.000 | 0.998 | 261 | 898 |
| Akne (acne) | 1.000 | 1.000 | 1.000 | 44 | 148 |
| Bursit (bursitis) | 1.000 | 1.000 | 1.000 | 259 | 938 |
| Karpal tünel sendromu (carpal tunnel syndrome) | 1.000 | 1.000 | 1.000 | 144 | 658 |
| Depresyon (depression) | 1.000 | 1.000 | 1.000 | 144 | 519 |
| Ganglion kisti (ganglion cyst) | 1.000 | 1.000 | 1.000 | 95 | 428 |
| Kan şekeri düşüklüğü (hypoglycemia) | 1.000 | 1.000 | 1.000 | 240 | 963 |
| İrritabl bağırsak sendromu (irritable bowel syndrome) | 1.000 | 1.000 | 1.000 | 67 | 234 |
| İç kulak iltihabı (labirentit) (labyrinthitis) | 1.000 | 1.000 | 1.000 | 81 | 413 |
| Migren (migraine) | 1.000 | 1.000 | 1.000 | 29 | 151 |
| Romatoid artrit (rheumatoid arthritis) | 1.000 | 1.000 | 1.000 | 106 | 402 |
| Sinüs bradikardisi (sinus bradycardia) | 1.000 | 1.000 | 1.000 | 150 | 549 |
| Gerilim tipi baş ağrısı (tension headache) | 1.000 | 1.000 | 1.000 | 18 | 137 |
