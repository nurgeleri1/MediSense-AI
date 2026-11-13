
from assistant import suggest

# Kullanıcının başlangıçta girdiği belirtiler
belirtiler = ["cough", "sore_throat", "runny_nose"]

# Cevapları saklayacağımız listeler
pozitif = belirtiler.copy()
negatif = []
bilinmeyen = []

print("YAPAY ZEKA DESTEKLI SAGLIK ASISTANI")
print("----------------------------------")
print("Girilen belirtiler:", ", ".join(belirtiler))

# En fazla 3 tur değerlendirme yap
for tur in range(3):

    print(f"\n--- {tur + 1}. DEGERLENDIRME ---")

    # Eğitilmiş modeli kullanarak değerlendirme yap
    sonuc = suggest(
        positive=pozitif,
        negative=negatif,
        uncertain=bilinmeyen,
        model_name="logistic_regression"
    )

    print("\nSistemin durumu:", sonuc["status"])
    print("Aciklama:", sonuc["message"])

    # Acil durum varsa değerlendirmeyi durdur
    if sonuc["status"] == "emergency":
        break

    # Olası hastalıkları göster
    adaylar = sonuc.get("candidates", [])

    if adaylar:
        print("\nOlası hastalıklar:")

        for sira, aday in enumerate(adaylar, start=1):
            print(f"{sira}. {aday['display_name']}")
            print("   Eşleşen belirtiler:",
                  ", ".join(aday["matched_symptoms"]))

        print("\nNot: Bunlar kesin tanı değildir.")

    else:
        print("\nHenüz yeterli bilgiyle hastalık sıralanamadı.")

    # Modelin oluşturduğu ek sorular
    sorular = sonuc.get("questions", [])

    if not sorular:
        print("\nSorulacak başka soru bulunamadı.")
        break

    # Son turda yeni soru sorma
    if tur == 2:
        break

    print("\nDaha iyi değerlendirme için birkaç soru:")

    yeni_cevap = False

    for soru in sorular:

        belirti = soru["symptom"]

        # Serbest metin sorularını bu testte işlemiyoruz
        if belirti is None:
            print(soru["text"])
            continue

        while True:
            cevap = input(
                f"{soru['text']} (var/yok/bilmiyorum): "
            ).strip().lower()

            if cevap in ["var", "yok", "bilmiyorum"]:
                break

            print("Lütfen var, yok veya bilmiyorum yazın.")

        if cevap == "var":
            pozitif.append(belirti)

        elif cevap == "yok":
            negatif.append(belirti)

        else:
            bilinmeyen.append(belirti)

        yeni_cevap = True

    if not yeni_cevap:
        break


print("\n----------------------------------")
print("DEGERLENDIRME TAMAMLANDI")

print("\nVar olan belirtiler:", pozitif)
print("Olmayan belirtiler:", negatif)
print("Bilinmeyen belirtiler:", bilinmeyen)

print("\nBu sistem tıbbi tanı koymaz.")
print("Şikâyetleriniz için sağlık uzmanına başvurabilirsiniz.")
