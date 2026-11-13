
import pandas as pd
import numpy as np

from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

# Veri setini oku
df = pd.read_csv("data/cleaned_dataset.csv")

symptom_cols = [
    c for c in df.columns
    if c.startswith("Symptom_")
]

# Belirtileri hazırla
symptoms = df[symptom_cols].apply(
    lambda row: sorted(set(
        str(x).strip()
        for x in row.dropna()
        if str(x).strip()
    )),
    axis=1
)

mlb = MultiLabelBinarizer()
X = mlb.fit_transform(symptoms)
y = df["Disease"]

# Modelleri eğit
models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        random_state=42
    ),
    "Logistic Regression": LogisticRegression(
        max_iter=2000
    )
}

for model in models.values():
    model.fit(X, y)

# Deneme senaryoları
test_cases = {
    "Senaryo 1 - Baş ağrısı": [
        "headache",
        "nausea",
        "dizziness"
    ],
    "Senaryo 2 - Soğuk algınlığı": [
        "cough",
        "high_fever",
        "runny_nose"
    ],
    "Senaryo 3 - Göğüs ağrısı": [
        "chest_pain",
        "breathlessness",
        "sweating"
    ],
    "Senaryo 4 - Mide şikayetleri": [
        "stomach_pain",
        "vomiting",
        "nausea"
    ],
    "Senaryo 5 - Tek belirti": [
        "headache"
    ]
}

for scenario, selected_symptoms in test_cases.items():

    print("\n" + "=" * 50)
    print(scenario)
    print("Belirtiler:", selected_symptoms)

    unknown = [
        s for s in selected_symptoms
        if s not in mlb.classes_
    ]

    if unknown:
        print("Veri setinde olmayan belirtiler:", unknown)

    if len(unknown) == len(selected_symptoms):
        print("Test atlandı: Tanınan belirti yok.")
        continue

    # Belirtileri sayısal hale getir
    test_input = mlb.transform([selected_symptoms])

    for name, model in models.items():

        probabilities = model.predict_proba(test_input)[0]

        top_indices = np.argsort(probabilities)[::-1][:3]

        print("\nModel:", name)

        for idx in top_indices:
            disease = model.classes_[idx]
            score = probabilities[idx] * 100

            print(f"{disease}: {score:.2f}%")
