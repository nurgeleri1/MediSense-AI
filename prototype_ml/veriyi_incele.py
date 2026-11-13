import pandas as pd
from pathlib import Path

# Eğitim verisinin konumu
dosya = Path(__file__).parent / "artifacts" / "synthetic_train.csv"

# CSV dosyasını oku
veri = pd.read_csv(dosya)

# İlk 5 satırı göster
print(veri.head())

# Toplam örnek sayısı
print("\nToplam örnek:", len(veri))

# Hastalık sayısı
print("Hastalık sayısı:", veri["disease"].nunique())

# Her hastalığın örnek sayısı
print("\nHastalık başına örnek sayıları:")
print(veri["disease"].value_counts())
# Her hastalığın kaç eğitim örneği var?
ornek_sayilari = veri["disease"].value_counts()

print("\nEn az eğitim örneği olan 10 hastalık:")
print(ornek_sayilari.tail(10))

# Tek örneği olan hastalıklar
tek_ornekli = ornek_sayilari[ornek_sayilari == 1]

print("\nSadece 1 eğitim örneği olan hastalık sayısı:")
print(len(tek_ornekli))

# Örnek bir hastalığın belirtilerini göster
print("\nÜrtiker eğitim örneği:")
print(
    veri.loc[
        veri["disease"] == "Urticaria",
        ["disease", "observed_positive"]
    ].to_string(index=False)
)
import json

# Hastalık profillerini oku
profil_dosyasi = Path(__file__).parent / "artifacts" / "disease_profiles.json"

with open(profil_dosyasi, "r", encoding="utf-8") as f:
    profiller = json.load(f)

# Her hastalığın belirti sayısını hesapla
sonuclar = []

for profil in profiller:
    hastalik = profil["disease"]
    belirtiler = profil["symptoms"]

    sonuclar.append({
        "Hastalık": hastalik,
        "Belirti Sayısı": len(belirtiler)
    })

tablo = pd.DataFrame(sonuclar)

print("\nEn az belirtisi olan 15 hastalık:")
print(
    tablo.sort_values("Belirti Sayısı")
         .head(15)
         .to_string(index=False)
)

print("\nEn fazla belirtisi olan 10 hastalık:")
print(
    tablo.sort_values("Belirti Sayısı", ascending=False)
         .head(10)
         .to_string(index=False)
)