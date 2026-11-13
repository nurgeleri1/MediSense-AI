# Kararlı sürüm hazırlığı: yedek ve regresyon testleri

Tarih: 30 Ekim 2026. Yeni özellik veya üretim kodu değişikliği yapılmadı.
Testler **henüz çalıştırılmadı**; bu belge başarılı test veya kararlı sürüm
onayı anlamına gelmez.

## İncelenen yapı

- `health_web/`: Flask uygulaması, Türkçe belirti çözümleme, konuşma/güvenlik,
  sonuç sunumu, bakım ve bölüm bilgileri; ilaç bilgi sistemi.
- `health_web/models_102/`: mevcut yerel model dosyaları ve metadata.
- `health_web/data/`: hastalık veri seti ve ilaç CSV'si.
- `health_web/templates/`, `static/`: mevcut arayüz.
- `prototype_ml/`, kök `data/`: önceki model ve güvenlik bileşenleri/verileri.
- `health_web/test_*.py`: `unittest`, Flask `test_client`, gerçek yerel adaptör
  ve gerektiğinde mock kullanan mevcut testler.

Bazı eski testler tam beş takip sorusu, ilk mesajda üç hastalık açıklaması gibi
önceki davranışları bekliyor. Dosyalar değiştirilmedi. Tam test keşfi bu eski
beklentiler nedeniyle başarısız olabilir; yeni paket ayrı komutla çalıştırılır.

## Yedek

Konum: `../medisense_backup/` (proje kökünün altında).
Başlangıçta bu adın mevcut olmadığı kontrol edilerek yeni klasör oluşturuldu.
İlk kopyalama yardımcı paket klasörlerinde erişim engeline takıldı. İzinli
devam işlemi yalnız eksik dosyaları tamamladı; var olan kopyaların üzerine
yazılmadı. Kaynak dosyalarda değişiklik yapılmadı.

Yedek, yeni test/rapor dosyaları eklenmeden önceki durumu içerir:
**698 dosya, 7.511.401.739 bayt** (yaklaşık 7,51 GB / 7,00 GiB).
Her kopya kaynak dosyayla SHA-256 üzerinden karşılaştırıldı.
`medisense_backup/BACKUP_SHA256_MANIFEST.json` göreli dosya yolları, boyutlar
ve SHA-256 değerlerini içerir. Kök `health_web.zip` dahil mevcut dosyalar
kopyalandı. Çalışan bir sunucunun bellekteki sohbet oturumları dosya yedeğine
dahil değildir. Yedek aynı disktedir; disk arızasına karşı bağımsız kopya değildir.

## Eklenen test dosyası

`test_stable_regressions.py`: **17 test metodu**, ayrıca ifade varyantları için
`subTest` örnekleri. Senaryolar sentetik Türkçe metinlerden oluşur:

1. Soğuk algınlığı benzeri yakınmaların algılanması ve destekli değerlendirmelerin korunması.
2. Karın ağrısı, ishal, bulantı ve kusmanın adaptöre birlikte iletilmesi;
   gastroenteritin değerlendirmede bulunması, tek hastalık seçiminin zorlanmaması.
3. Açık kimyasal maruziyette doğrudan acil akış; belirsiz maruziyette güvenlik
   sorusunun korunması, olumlu/olumsuz yanıtların ayrılması.
4. Üç nefes ifadesinde göğüs ağrısıyla birlikte ilk turda 112; hastalık
   değerlendirmesi, rutin bakım ve bölüm önerilerinin devreye girmemesi.
5. Açıklamalı evet/hayır/belirsiz yanıtlar ve önceki güvenlik sorusuyla eşleşme.
6. Olumsuz ve belirsiz belirtilerin pozitif girdilerden ayrılması; düzeltmeler.
7. Tekrarlanan şikâyetlerin çoğaltılmaması, cevaplanan soruların yeniden
   sorulmaması, bekleyen sorunun farklı belirtiyle yanlış cevaplanmaması.
8. Kısa akışta 0–2 soru hedefi ve beş soru sınırı; bakım, doktora başvuru,
   kaynaklar ve en fazla iki bölüm önerisinin korunması.
9. Son değerlendirmeden sonra yeni acil belirtinin önceliği.

Gerçek yerel `suggest()` adaptörü, gözlem amaçlı `Mock(wraps=suggest)` ile
kullanılır; tahminler sahte bir hastalık çıktısıyla değiştirilmez. Bazı testler
bekleyen güvenlik sorusunu izole etmek için sentetik konuşma durumu hazırlar.
Hiçbir test belirli bir hastalığın mutlaka lider seçilmesini istemez.
Gastroenteritin ilgili belirtilerle değerlendirme kaydında yer alması ayrıca
kontrol edilir; bu bir klinik doğrulama değildir.

Flask'ın süreç içi test istemcisi kullanılır: port açılmaz, canlı sunucu veya
tarayıcı gerekmez. Test modülü çalışırken DNS ve dış bağlantı girişimleri
`socket` seviyesinde engellenir. Kaynak URL'leri yalnız kayıt olarak okunur.
Mevcut yerel model, CSV ve bilgi JSON dosyaları gerekir; yeni hasta verisi,
eğitim veya internetten indirme gerekmez. `-B` Python önbellek yazımını engeller.

## Daha sonra çalıştırma

Proje kökünde, uygulamanın mevcut bağımlılıklarının kurulu olduğu Python
ortamında (bağımlılıklar `health_web/requirements.txt` içinde):

```powershell
python -B -m unittest health_web.test_stable_regressions -v
```

Bu komut yalnız yeni paketi çalıştırır. `discover` kullanmak eski testleri de
toplayacağından ilk değerlendirme için önerilmez. Testlerin çalıştırılması
ayrıca yetkilendirilene kadar bu görevde uygulanmadı.

Eklenenler yalnız yeni test dosyası, bu rapor ve yedek klasörüdür. Mevcut testler,
üretim kodu, modeller, veri setleri, ilaç sistemi ve arayüz değiştirilmedi.
