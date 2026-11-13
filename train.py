
import pandas as pd

df = pd.read_csv("data/dataset.csv")

# Belirti sütunlarını belirle
symptom_cols = [col for col in df.columns if col.startswith("Symptom_")]

# Hastalık isimlerini temizle
df["Disease"] = df["Disease"].str.strip()

# Belirti isimlerini temizle
for col in symptom_cols:
    df[col] = df[col].astype("string").str.strip()
    df[col] = df[col].replace("", pd.NA)

# Tekrarlanan satırları temizle
df = df.drop_duplicates().reset_index(drop=True)

print("Temizlenmiş veri sayısı:", len(df))

print("\nToplam hastalık sayısı:")
print(df["Disease"].nunique())

print("\nHastalıklar:")
print(df["Disease"].value_counts().to_string())

# Farklı belirtileri bul
symptoms = set()

for col in symptom_cols:
    symptoms.update(df[col].dropna().tolist())

print("\nToplam farklı belirti sayısı:", len(symptoms))

# Temizlenmiş veriyi kaydet
df.to_csv("data/cleaned_dataset.csv", index=False)

print("\nTemizlenmiş veri kaydedildi!")
