# Aciliyet düzeyleri: NHS → Türkiye çevirisi

**Tarih:** 2026-12-08 (6. tur, kullanıcı kararı)
**Kod:** `health_web/red_flags.py` (`NHS_TO_TURKIYE` sabiti ve modül açıklaması)

Kaynakların çoğu NHS (Birleşik Krallık) sayfalarıdır. NHS'nin yönlendirme düzeyleri
Türkiye'deki sağlık sistemine şöyle çevrilir:

| NHS düzeyi | Türkiye'de uygulamanın söylediği | Koddaki karşılığı |
|---|---|---|
| "Call 999" / "Go to A&E" | **112'yi arayın** | `emergency` (`'112'`) |
| "Ask for an urgent GP appointment" / "Call NHS 111" | **Bugün acil servise veya doktora başvurun** | `urgent_today` (`'today'`) |
| "See a GP" (acil olmayan) | **Doktor randevusu alın** | `'appointment'` |

Bu tabloda olmayan bir düzey uydurulmaz. Bir kaynakta düzey belirtilmemişse en yakın
yüksek düzey seçilmez; kural yazılmaz.

## Siyah (koyu) dışkı

- Tek başına: **bugün acil servise veya doktora başvurun** (`urgent_today`).
- Baş dönmesi, bayılma/bilinç bulanıklığı veya kan kusma ile birlikte: **112** (`emergency`).
- Kaynak: NHS Bleeding from the bottom ve NHS Vomiting blood sayfaları. Ayrıca acil
  durum metni (`web_safety.py`).
- İshal/kusma güvenlik sorusu (`gi_red_flags`) değiştirilmedi.

## Bilinç bulanıklığı

Bu kural kaldırılmadı; kaynağı düzeltildi. Kaynakların ikisi de 2026-12-08'de açılıp
karşılaştırıldı:

- NHS Fainting: 999, eğer kişi "cannot be woken up within 1 minute".
- NHS Sepsis (yetişkin, 999 listesi): "is confused, has slurred speech, or is not making sense".

## Baş dönmesi sayfası

NHS Dizziness sayfası (2026-12-08'de açıldı) bu belirtileri yalnız "See a GP" altında
sayar. Bu yüzden 112 kurallarının hiçbiri bu sayfaya dayanmaz. Acil ifadeler NHS Fainting,
Stroke ve Chest pain sayfalarından gelir. Bu turda yalnız belgeleme güncellendi;
davranış değişmedi.

## Kaynak tarihi kuralı

`checked_on` tarihi yalnız gerçekten açılıp içeriği kodla karşılaştırılan sayfaya yazılır.
Açılamayan sayfanın tarihi silinir ve `verification='doğrulanmadı'` diye işaretlenir.
Örnek: Royal Free cauda equina sayfası (HTTP 403).

## Ekim tarihli kayıtlardan rastgele 20 örnek (2026-12-08)

**Havuz:** `conditions_102.json` içinde açıklama metni (claim) olan ve 2026-10-18
tarihli 102 katalog kaynağı.
**Seçim:** tohum 20261208 ile rastgele seçildi.
**Doğrulama:** her sayfa açıldı ve açıklama metniyle karşılaştırıldı.

Açıklama metni olmayan Ekim kayıtları havuza alınmadı (ilaçlar vb., yaklaşık 2.000 kayıt).
Bunlarda karşılaştırılacak bir iddia yoktur.

| # | Hastalık | Kaynak | Sonuç | Not |
|---|---|---|---|---|
| 1 | neuralgia | MedlinePlus Neuralgia | doğrulandı | |
| 2 | conjunctivitis | NHS Conjunctivitis | doğrulandı | Sayfada "pus that sticks to lashes" ifadesi var |
| 3 | spinal stenosis | Cleveland Clinic Spinal stenosis | doğrulandı | |
| 4 | acute otitis media | NHS Ear infections | doğrulandı | Sayfa belirtileri genel olarak veriyor |
| 5 | oral thrush | NHS Oral thrush | doğrulandı | |
| 6 | gum disease | NHS Gum disease | doğrulandı | |
| 7 | fungal infection of the skin | CDC Ringworm | doğrulandı | |
| 8 | chronic back pain | NHS Back pain | doğrulandı | Etkenler dolaylı anlatılıyor |
| 9 | rheumatoid arthritis | NHS RA symptoms | doğrulandı | |
| 10 | itching of unknown cause | NHS Itchy skin | doğrulandı | |
| 11 | diaper rash | NHS Nappy rash | doğrulandı | |
| 12 | psoriasis | NHS Psoriasis | doğrulandı | |
| 13 | noninfectious gastroenteritis | Cleveland Clinic Gastroenteritis | doğrulandı | |
| 14 | onychomycosis | CDC Ringworm (nail) | doğrulandı | Sayfada "brittle" değil "fragile" deniyor |
| 15 | sebaceous cyst | NHS Skin cyst | doğrulandı | |
| 16 | seborrheic dermatitis | Mayo Clinic | **açılamadı** | HTTP 403 |
| 17 | rosacea | NHS Rosacea | doğrulandı | |
| 18 | ear wax impaction | NHS Earwax build-up | doğrulandı | |
| 19 | peripheral nerve disorder | NHS Peripheral neuropathy symptoms | doğrulandı | "Pins and needles" birebir geçmiyor |
| 20 | irritable bowel syndrome | NHS IBS symptoms | doğrulandı | "Bowel habit" ifadesi başka sözcüklerle anlatılıyor |

**Toplam:** 19 doğrulandı, 0 uyuşmuyor, 1 açılamadı.

Açılamayan Mayo Clinic kaydının Ekim tarihi henüz değiştirilmedi. Kaynak tarihi kuralına
göre bu tarih silinip kayıt "doğrulanmadı" diye işaretlenmeli. Bu kayıt bir katalog
kaydı olduğu için karar kullanıcıya bırakıldı.
