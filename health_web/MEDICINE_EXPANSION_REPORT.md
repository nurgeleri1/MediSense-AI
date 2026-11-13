# MediSense AI — ilaç bilgi sistemi tamamlama raporu

Kontrol tarihi: **26 Ekim 2026**.

İncelenen 17 eksik markanın **15’i için birer kesin ürün varyantı doğrulandı**. Xyzal ve Zinnat taslak bırakıldı. Mevcut 28 ürünün tüm alanları, kaynakları, kontrol tarihleri ve marka-varyant listeleri aynen korundu. Sonuç: **43 ürün, 39 marka ailesi**. CSV’deki 35 marka korunuyor; **33 satır belirli bir doğrulanmış ürünle eşleşiyor, 2 satır taslak**. Bir markanın tek ürününün doğrulanması diğer dozlarını, formlarını veya bileşimlerini doğrulamaz.

## Kaynak incelemesi

[Resmî TİTCK KT/KÜB dizini](https://www.titck.gov.tr/kubkt) sorgulandı. 17 markanın güncel dizin yanıtları yerelde saklandı. Eklenen 15 ürünün 30 resmî PDF belgesi ürün kimliği, bileşim, form, endikasyon, uyarı ve istenmeyen etkiler açısından incelendi. Dosya SHA-256 değerleri, belge onay tarihleri ve kaynak URL’leri manifestte kayıtlıdır. Onay tarihi ile bu çalışmadaki kontrol tarihi birbirinden ayrıdır. Eski 28 ürün için yeni inceleme yapılmış gibi tarih değiştirilmedi.

14 ürünün önceki indirmeleri güncel dizin bağlantıları ve yeniden indirilen belgelerin hash değerleriyle karşılaştırıldı. Vermidon’un 21/10/2026 tarihli yeni belgeleri ayrıca indirildi ve incelendi; eski belgeler güncel sayılmadı.

| Eklenen kesin ürün | Etken madde ve ürün gücü | Kontrol | Resmî belgeler |
| --- | --- | --- | --- |
| Calpol 120 mg/5 ml süspansiyon | Parasetamol 120 mg/5 ml | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/kttemiz_94c2e549-fcd0-43b3-a044-7b236c233893.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/kubtemiz_65075bb4-040b-48e0-86f1-932205ce52d2.pdf) |
| Dolorex 50 mg kaplı tablet | Diklofenak potasyum 50 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/ONAYLIKT_20_01_2026.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/ONAYLIKB_20_01_2026.pdf) |
| Brufen 400 mg film tablet | İbuprofen 400 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/400kt_05_05_2025.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/400kub_05_05_2025.pdf) |
| Klamoks 500 mg/125 mg film tablet | Amoksisilin 500 mg/tablet; Klavulanik asit 125 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/KLAMOKSUYGUNKT_6b4207fe-f13f-4c9d-87a8-0e11dbcc3b6a.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/KLAMOKSUYGUNKB_697571d8-7214-467f-87f5-55b380e507db.pdf) |
| Amoklavin 875 mg/125 mg film tablet | Amoksisilin 875 mg/tablet; Klavulanik asit 125 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/UYGUNKTAMOKLAVNBID1000_28_04_2025.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/UYGUNKBAMOKLAVNBID1000_28_04_2025.pdf) |
| Cipro 500 mg film kaplı tablet | Siprofloksasin 500 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2023/kubKtAttachments/kttemizcipro500_0291af2b-d834-451f-b726-596b2ca549ef.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2023/kubKtAttachments/kubtemizcipro500_fd8c2b56-6c17-4c20-9bcb-ccb089dbb42b.pdf) |
| Flagyl 500 mg film kaplı tablet | Metronidazol 500 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/flagy500ek3kt_15_04_2026.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/flagy500ek2kub_15_04_2026.pdf) |
| Monodoks 100 mg kapsül | Doksisiklin 100 mg/kapsül | 2026-10-26 | [KT](https://titck.gov.tr/storage/kubKtAttachments/yGhHPLLfCREuo5.pdf) · [KUB](https://titck.gov.tr/storage/kubKtAttachments/fJ6by4WWDn99v.pdf) |
| Pantpas 40 mg enterik kaplı tablet | Pantoprazol 40 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/KTPantpastablet_d224a33e-62ba-4090-86b8-226e104818a7.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/KUBPantpastablet_2ffae829-8bd3-4bd8-bfc5-4aaedf2de5ea.pdf) |
| Telfast 120 mg film tablet | Feksofenadin hidroklorür 120 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/kubKtAttachments/5f22ca6537457.pdf) · [KUB](https://titck.gov.tr/storage/kubKtAttachments/4c93e25b36952.pdf) |
| Pulmicort Turbuhaler 200 mikrogram/doz inhalasyon tozu | Budesonid 200 mikrogram/doz | 2026-10-26 | [KT](https://titck.gov.tr/storage/kubKtAttachments/Zi0pmNMhFXpGW9.pdf) · [KUB](https://titck.gov.tr/storage/kubKtAttachments/Rz3dw4TxNGS1D.pdf) |
| Singulair 10 mg film kaplı tablet | Montelukast 10 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/10mgkt_29_05_2025.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2025/kubKtAttachments/10mgkb_29_05_2025.pdf) |
| Glifor 1000 mg film tablet | Metformin hidroklorür 1000 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/kubKtAttachments/LflbSKQYEZOIcS.pdf) · [KUB](https://titck.gov.tr/storage/kubKtAttachments/dJZO1IGfwwHJz.pdf) |
| Norvasc 5 mg tablet | Amlodipin 5 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/NORVASC5KT_55487c81-16a5-45e1-9cdc-c2964ede47ed.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/NORVASC5KB_b26a49b7-e543-4308-a5db-761fa5a03af0.pdf) |
| Vermidon 500 mg/30 mg tablet | Parasetamol 500 mg/tablet; Kafein 30 mg/tablet | 2026-10-26 | [KT](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/EkVermidonKTgebze1temiz_ceeb7bbe-9137-4c4b-ae95-d605ea81119f.pdf) · [KUB](https://titck.gov.tr/storage/Archive/2026/kubKtAttachments/EkVermidonKUBtemiz_fdd7bc4f-55f8-4aa5-851d-8a8c245dbb95.pdf) |

## Taslak kalanlar ve sınırlamalar

- **Xyzal:** Resmî dizinin bu marka sorgusu sıfır kayıt döndürdü. Bu, ürünün bulunmadığı veya ruhsat durumuna ilişkin bir hüküm değildir; bu çalışmada resmî ürün belgesi doğrulanamadı. CSV’deki taslak klinik metinler kullanıcı yanıtlarında kullanılmaz.
- **Zinnat:** Dizin yalnız 250 mg IM/IV ve 1,5 g IV enjeksiyon formlarını döndürdü. İncelenen 250 mg IM/IV belgesinin bileşimi sefuroksim sodyum iken 4.8 bölümünde sefuroksim aksetile atıf var. Bu ürün-form tutarlılığı çözülemediği için kayıt doğrulanmış bilgi tabanına alınmadı. Oral ürün bilgisi enjeksiyon ürününden türetilmedi.
- **Telfast:** Yan etkiler belgede kayıtlı. Ancak sıklık etiketleri ve yüzdeler tutarsız olduğundan yaygınlık sınıfı sunulmadı.
- **Flagyl ve Monodoks:** Kaynakta sıklığı bilinmeyen sindirim sistemi etkileri “yaygın” olarak yeniden etiketlenmedi.
- **Pantpas:** Doğrulanan yan etkiler sunulur; bu özet sıklık sınıfı iddiası içermez.
- Diğer güçler/formlar ve kombinasyon ürünleri yalnız kimlik veya açıklama isteme amacıyla dizinde bulunabilir; klinik olarak doğrulanmış ürünün yerine kullanılmaz. Eksik etkileşim kaydı güvenli kullanım anlamına gelmez.

## Uygulama değişiklikleri

- CSV ile JSON tam ürün adı, etken madde/güç, kullanım alanı, yan etki, uyarı, kaynak ve kontrol tarihi üzerinden eşleştirildi. İki CSV kopyası eşitlendi. CSV’nin kendi doğrulama etiketi tek başına güvenilir kabul edilmez.
- Cipro aramasındaki Cipronatin gibi farklı markalar Cipro ailesine alınmadı. Kısa dizin adında formu eksik olan kayıt, yalnız kendi incelenmiş ürün belgesiyle tamamlandı.
- Yeni etken madde adları ilaç akışına eklendi. İnhaler etiketindeki “200 mikrogram/doz” bir ürün gücü olarak işlenir; kişisel doz sorusu sayılmaz. “Dozu ne kadar olmalı?” gibi sorular reddedilmeye devam eder.
- İlaç soruları hastalık modelini çalıştırmaz. Kişisel reçete, başlama, bırakma veya doz planı üretilmez. Etkileşim tabanı kapsamlı hale getirilmiş gibi gösterilmez; mevcut 6 kural korunur.

## Değiştirilen ve eklenen dosyalar

- `health_web/data/medicines.csv`, `health_web/medicines.csv`: 35 marka korunarak doğrulanmış kesin ürünlerle senkronizasyon.
- `health_web/drug_profiles.json`, `health_web/drug_knowledge.json`, `health_web/drug_sources/manifest.json`: 15 ürün ve belge kökeni eklendi.
- `health_web/medicine_catalog.py`, `health_web/medicine_catalog_audit.json`: CSV–ürün tutarlılığı ve doğrulama durumu.
- `health_web/medicines.py`, `health_web/build_drug_knowledge.py`: yeni etken maddeler, ürün birimi ve kesin marka/form eşleştirmesi.
- `health_web/expand_medicine_sources.py`, `health_web/complete_medicine_expansion.py`: çalıştırıldığında kaynak indiren veya gözden geçirilmiş özetleri uygulayan bakım araçları; Flask isteklerinde çalıştırılmaz.
- `health_web/test_medicine_expansion.py`, `health_web/test_medicines.py`, `health_web/test_medicine_csv_flow.py`: yeni kapsam ve güvenlik testleri.
- `health_web/validate_migration_102.py`: yalnız izin verilen iki ilaç veri dosyasının değişikliğini ayrı izleyen bütünlük kontrolü.
- `health_web/drug_sources/expansion_20261019/`: ham dizin sonuçları, PDF/metin kopyaları ve 26 Ekim yeniden kontrol kanıtları. Bu klasörde indirilmiş olması bir belgenin doğrulandığı anlamına gelmez; klinik kapsamı ana manifest ve `drug_knowledge.json` belirler.
- `health_web/migration_reports/medicine_expansion_before.json`, `medicine_data_changes.json`, `medicine_expansion_http.json`: önceki 28 kaydın karşılaştırma tabanı, açık değişiklik listesi ve HTTP kanıtı. Mevcut doğrulama çıktıları da yenilendi.

## Test sonuçları

1. İlaç odaklı kontroller: **59 test başarılı** (48 mevcut/güncellenen + 11 yeni test). Ürün döngülerinde 43 ürünün tamamı kontrol edildi.
2. Tam proje doğrulaması: **436 test; 0 hata, 0 çalıştırma hatası**.
3. Yeni gerçek Flask HTTP senaryosu: aynı çerez/CSRF oturumunda “Calpol nedir?” → “120 mg/5 ml süspansiyon” → “Yan etkileri nelerdir?”; üç yanıt da HTTP 200, formdan sonra doğru ürün ve iki resmî kaynak, hastalık modeli çağrısı sıfır.
4. Mevcut gerçek HTTP doğrulaması: **6 senaryo, 21 kullanıcı turu**; ayrıca gerçek Chrome form/fetch/oturum testi başarılı.
5. Bütünlük kontrolü: **79 korunan/arşivlenmiş dosya doğrulandı**. Yalnız bu görevde izin verilen iki ilaç veri dosyası ayrı değişiklik kaydıyla kontrol edildi; önceki arayüz değişikliklerinin kayıt zinciri korundu.
6. Orijinal 28 ürünün tüm JSON alanları, profilleri, belge manifestleri ve marka-varyant listeleri bire bir karşılaştırıldı. Logistic Regression modeli, eğitim veri setleri, 102 hastalık bilgisi, NHS/güvenlik akışı, Flask API sözleşmesi, arayüz ve eski arşivler değiştirilmedi.

Testler yazılım yönlendirmesini, veri tutarlılığını ve belge kökenini doğrular; klinik etkinlik veya hasta özelinde uygunluk testi değildir.

Çalıştırma: `python -B health_web/validate_migration_102.py`. Ayrıntılar: `migration_reports/test_results_102.txt`, `validation_102.json`, `medicine_expansion_http.json` ve `followup_browser.json`. Açık Flask süreci varsa yeni bilgi tabanının önbelleğe yüklenmesi için yeniden başlatılmalıdır.
