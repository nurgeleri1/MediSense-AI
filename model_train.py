
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, classification_report

df = pd.read_csv("data/cleaned_dataset.csv")

symptom_cols = [c for c in df.columns if c.startswith("Symptom_")]

# Belirtileri listeye dönüştür
symptoms = df[symptom_cols].apply(
    lambda row: sorted(set(
        str(x).strip() for x in row.dropna()
        if str(x).strip()
    )),
    axis=1
)

# Belirti var/yok matrisi
mlb = MultiLabelBinarizer()
X = mlb.fit_transform(symptoms)
y = df["Disease"]

# Aynı belirti kümesinin farklı sıralamalarını kontrol et
features = pd.DataFrame(X, columns=mlb.classes_)
features["Disease"] = y.values

conflicts = features.groupby(list(mlb.classes_))["Disease"].nunique()
print("Çelişkili belirti kümeleri:", (conflicts > 1).sum())

# Aynı belirti kümelerini tekilleştir
unique_mask = ~pd.DataFrame(X).duplicated()
X = X[unique_mask.values]
y = y[unique_mask.values]

print("Eğitim için benzersiz örnek:", len(y))

# Her sınıfta en az 2 örnek bulunmalı
counts = y.value_counts()
if counts.min() < 2:
    raise ValueError("Bazı hastalıklarda yeterli örnek yok.")

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.30,
    random_state=42,
    stratify=y
)

models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=200, random_state=42
    ),
    "Logistic Regression": LogisticRegression(
        max_iter=2000
    ),
    "Decision Tree": DecisionTreeClassifier(
        random_state=42
    )
}

for name, model in models.items():
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    print("\n", "=" * 40)
    print(name)
    print("Accuracy:", round(
        accuracy_score(y_test, predictions), 4
    ))
    print(classification_report(
        y_test, predictions, zero_division=0
    ))
