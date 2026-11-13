# 102 adayda kaynaklı belirti uyumluluğu

18 Ekim 2026. İnceleme raporu kullanıcıya sunulduktan ve uygulama onayı alındıktan
sonra yalnız `health_web/` içerisinde yapılmıştır. Eğitim yapılmadı; dosya silinmedi
ve bu çalışma sırasında dosya taşınmadı.

## Neden ilgisiz sonuçlar çıkıyordu?

Boğaz ağrısı, ateş ve halsizlik doğru özelliklere eşleşiyordu. Ancak sentetik
konjonktivit kayıtlarında boğaz ağrısı sıklığı yaklaşık %67,5, ateş %52,3 idi.
LR'nin bu sınıf için boğaz ağrısı katsayısı 2,941 ve ateş katsayısı 1,822;
halsizlik katsayısı yaklaşık -0,013 idi. Bu örüntüler klinik kanıt değildir.

Önceki kod LR'nin ilk üç sınıfını doğrudan alıyor, sentetik frekansın sıfırdan
büyük olmasını açıklamada “ilişkili belirti” için yeterli görüyordu. Soru seçimi
de bu frekansları kullanıyordu; öksürük/ateş/boğaz ağrısında kabızlık sorulabiliyordu.
Göz ifadelerinde ayrıca dil kapsamı hatası vardı: “Göz kızarıklığı ve kaşıntı”
yalnız genel kaşıntı olarak, “Gözlerim kızarık ve kaşınıyor” sağlık dışı algılanıyordu.

## Yeni yöntem

1. Acil durum kuralları model ve uyumluluktan önce çalışır. Çarpıntıda NHS'nin
   göğüs ağrısı, nefes darlığı ve bayılacak gibi olma uyarıları için önce bir
   güvenlik sorusu sorulur. Evet 112 akışına gider; bilinmeyen hayır sayılmaz.
2. Aynı kayıtlı LR ve aynı 263 özellik sırası kullanılır. `predict_proba` değerleri
   değiştirilmez. **102 sınıfın tamamı** denetim havuzunda tutulur.
3. `symptom_compatibility.json`, 18 hastalık için elle belirlenen, kaynaklı
   ilişkileri içerir. Her kural NHS bilgi tabanındaki kaynağa veya açık NHS/CDC
   bağlantısına, bölüme ve kontrol tarihine bağlıdır. Sentetik frekans kullanılmaz.
4. Her adayda kaynakla desteklenen **bildirilmiş** belirtiler, eksik ayırt edici
   bilgiler, açıkça reddedilenler ve kaynak kapsamı ayrı kaydedilir. Durumlar:
   `supported`, `needs_clarification`, `no_reported_support`, `not_covered`.
   Son iki durum hastalığın imkânsız olduğu anlamına gelmez.
5. Gösterilebilir adaylarda önce kaynakla ilişkilendirilen farklı bildirilmiş
   belirti sayısı, eşitlikte özgün LR sırası kullanılır. Bu sayı klinik ağırlık
   veya olasılık değildir. Skora hastalığa özel bonus eklenmez; belirli hastalık
   adlarını çıkaran eski filtre bu akışta kullanılmaz.
6. Örneğin larenjitte ses kısıklığı bilinmiyorsa adayın ayırt edici bilgisi eksik
   tutulur ve soru sorulur. Panik bozukluğu da aynı genel mekanizmayla tekrarlayan
   atak/endişe bağlamını bekler. Bu bağlam olumluysa aday destekli olabilir;
   koşulsuz hastalık kara listesi yoktur. Eksik belirti modele eklenmez.
7. Ek sorular kaynaklı tablodan gelir; güvenlik önce, destekli adayın bağlam
   soruları ardından, eksik ayırt edici bilgiler ve diğer kaynaklı sorular gelir.
   Soru gerekçesi ve ilgili adaylar gösterilir. Beş normal soru sınırı korunur.
8. Her belirti değerlendirmesi yanıtında en fazla üç aday ve kaynaklı ilişkisi
   gösterilir. Sonuç değişmediyse tam açıklama tekrar edilmez. Kaynaklı açıklama
   bulunmayan hastalıklar için metin üretilmez; eksiklik açıkça belirtilir.

Model skoru yalnız iç denetim kaydında `model_score`, özgün sırası `model_rank`
olarak durur. API'de sayısal klinik yüzde veya bu skorlardan türetilen güven puanı
sunulmaz; eklenen `compatibility_status` metinsel durumdur.

## Gerçek önce/sonra karşılaştırması

Önceki sürüm çalışırken aynı girdilerle `before.json` kaydedildi; sonradan
yeniden üretilmedi. `comparison.json` yeni API yanıtlarını, kaynaklarını,
bildirilmiş belirtileri ve 102 adayın ayrı denetim kayıtlarını içerir.

| Girdi | Önce | Sonra |
| --- | --- | --- |
| Boğaz ağrısı + ateş + halsizlik | Konjonktivit; Ağızda pamukçuk; Larenjit | Grip; Soğuk algınlığı; Streptokokal boğaz enfeksiyonu |
| Öksürük + ateş + boğaz ağrısı | Konjonktivit; Grip; Ağızda pamukçuk | Grip; Soğuk algınlığı; Zatürre |
| Göz kızarıklığı ve kaşıntı | Vajinal mantar enfeksiyonu; Nedeni belirlenmemiş kaşıntı; Viral döküntü | Konjonktivit; Alerjik konjonktivit |
| Çarpıntı + baş dönmesi + terleme | Labirentit; Kan şekeri düşüklüğü; Sinüs bradikardisi | Önce acil eşlikçi belirti sorusu; hayır yanıtından sonra Kan şekeri düşüklüğü ve Demir eksikliği anemisi |

Bunlar sentetik örneklerde ölçülen yazılım davranışıdır; tanı doğruluğu veya
klinik iyileşme ölçümü değildir. Sonuçlar istenen hastalık adlarını zorlayan
bir ek puanla değil, genel kaynak desteği/sıra kuralıyla elde edilir.

## Kaynaklar ve kapsam sınırı

Mevcut `medical_information.json` ve `medical_information.py` değiştirilmedi.
Grip, soğuk algınlığı, migren, gerilim tipi baş ağrısı, bronşit, zatürre, astım,
sinüzit ve panik için mevcut kaynaklar kullanılır. Ek eşleştirmeler:

- [NHS: Konjonktivit](https://www.nhs.uk/conditions/conjunctivitis/)
- [NHS: Ağızda pamukçuk](https://www.nhs.uk/conditions/oral-thrush-mouth-thrush/)
- [NHS: Larenjit](https://www.nhs.uk/conditions/laryngitis/)
- [CDC: Streptokokal boğaz enfeksiyonu](https://www.cdc.gov/group-a-strep/about/strep-throat.html)
- [NHS: Kan şekeri düşüklüğü](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/)
- [NHS: Labirentit](https://www.nhs.uk/conditions/labyrinthitis/)
- [NHS: Saman nezlesi](https://www.nhs.uk/conditions/hay-fever/)
- [NHS: Demir eksikliği anemisi](https://www.nhs.uk/conditions/iron-deficiency-anaemia/)
- [NHS: Çarpıntı ve acil uyarılar](https://www.nhs.uk/symptoms/heart-palpitations/)

**Kapsam sınırlıdır: 18/102 sınıf için açık eşleştirme vardır.** Diğer 84 sınıf
havuzda `not_covered` olarak tutulur; kaynak olmadığı için güvenilir destek
gerekçesi verilmez veya üçlü listeyi doldurmak için gösterilmez. Bu politika
bazı geçerli hastalıkların sunulmamasına yol açabilir. Tek başına alt karın ağrısı
gibi kapsanmayan yakınmalarda hastalık listesi yerine bilgi eksikliği belirtilir.
Yeni kurallar kaynak incelenerek eklenmelidir; otomatik tıbbi kural türetilmez.

Ayırt edici belirtiler tanı için zorunlu klinik kriter olarak ilan edilmez.
LR hâlâ ikili modeldir: bildirilmemiş ve açık olumsuz belirtiler sayısal olarak
0'dır. Sohbette Hayır/Bilinmeyen ayrı tutulur; 0 kesin klinik yokluk sayılmaz.
Eşdeğer ifadeler aynı kanıtı iki kez saydırmaz. Göz bölgesi yalnız aynı cümlede
açıkça bağlanan “... ve kaşıntı” parçasına taşınır; kola veya yeni cümleye yayılmaz.

## Değişen dosyalar

- Yeni: `symptom_compatibility.json`, `symptom_compatibility.py`,
  `test_symptom_compatibility.py`, `compare_compatibility_102.py`, bu rapor.
- Güncellenen uygulama: `model_102.py`, `assessment_policy.py`, `conversation.py`,
  `turkish_nlp.py`, `labels.py`, `app.py`.
- Güncellenen doğrulama/belge: `test_backend_102.py`, `test_drug_conditions.py`,
  `smoke_chat.py`, `validate_migration_102.py`, `README.md`,
  `example_conversations.json`, `migration_reports/` doğrulama çıktıları.
- Korunanlar: tüm kayıtlı modeller ve veri setleri, `prototype_ml/`, arşiv,
  `templates/`, `static/`, NHS açıklamaları ve ilaç bilgi/kaynak dosyaları.

Eski testlerden sentetik soru gerekçesi, zorunlu üç aday ve aynı listelerin
gizlenmesi beklentileri yeni gereksinimlere uyarlandı. Güvenlik testleri kaldırılmadı.

## Doğrulama

```powershell
python -B health_web/compare_compatibility_102.py
python -B health_web/validate_migration_102.py
python -B health_web/smoke_chat.py
```

- 166 otomatik test: 0 başarısızlık, 0 hata; 20 yeni uyumluluk testi dahil.
- Gerçek HTTP denetimi: 6 senaryo, 21 kullanıcı mesajı.
- Mevcut HTTP smoke denetimi: ayrıca 6 konuşma, 21 kullanıcı mesajı.
- LR skorlarının aynılığı; 102 adayın incelenmesi; aynı kanıt düzeyinde LR
  sırasının korunması; sentetik frekans değişiminin sonuçları etkilememesi test edildi.
- Evet/Hayır/Bilinmeyen, eksik kaynak, tekrar eden sorular, kaynaklı gerekçeler,
  doz/ilaç konuşmasına geçerken güvenlik bağlamı ve acil durumda liste verilmemesi test edildi.
- Önceki koruma manifestosuyla 79 benzersiz dosyanın içerik/boyut kontrolü yapıldı.

Kanıtlar: `migration_reports/compatibility_102/before.json`, `comparison.json`,
`test_results.txt`, `validation.json`; genel doğrulama için
`migration_reports/validation_102.json` ve `after_manifest.json`.

Uygulamayı yeni kodla çalıştırmak için eski Flask sürecini kapatıp
`python -B health_web/app.py` komutuyla yeniden başlatın.
