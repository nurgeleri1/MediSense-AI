"""MediSense AI - 102 hastalikli model icin bagimsiz senaryo testi.

Yalnizca yerel modelleri okur; Flask uygulamasini veya veri dosyalarini degistirmez.
Model puanlari klinik olasilik ya da tani degildir.
"""
from pathlib import Path
import json
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent  # health_web/ (script lives in health_web/scripts/)
MODEL_DIR = ROOT / 'models_102'
MODEL_NAME = 'logistic_regression'  # 'random_forest' veya 'extra_trees' de olabilir

TESTLER = [
    ('Oksuruk, ates, bogaz agrisi', ['cough', 'fever', 'sore throat']),
    ('Bas agrisi, mide bulantisi', ['headache', 'nausea']),
    ('Karin agrisi, ishal', ['sharp abdominal pain', 'diarrhea']),
    ('Goz kizarikligi, goz kasintisi', ['eye redness', 'itchiness of eye']),
    ('Carpinti, bas donmesi, terleme', ['palpitations', 'dizziness', 'sweating']),
    ('Gogus agrisi, nefes darligi', ['sharp chest pain', 'shortness of breath']),
]

# Ornek senaryolar icin ihtiyatli engel. Mevcut uygulamanin guvenlik kurallarinin yerine gecmez.
ACIL_KOMBINASYONLAR = [
    {'sharp chest pain', 'shortness of breath'},
]


def main():
    meta_path = MODEL_DIR / 'metadata.json'
    model_path = MODEL_DIR / f'{MODEL_NAME}.joblib'
    if not meta_path.is_file() or not model_path.is_file():
        raise FileNotFoundError(f'Model/metadata bulunamadi: {MODEL_DIR}. Once egitimi tamamlayin.')

    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    features = meta.get('feature_names', meta.get('features'))
    if not features:
        raise ValueError('metadata.json icinde feature_names veya features yok.')
    model = joblib.load(model_path)  # Sadece kendi olusturdugunuz guvenilir dosyalari yukleyin.
    if len(features) != model.n_features_in_:
        raise ValueError('Metadata ile modelin belirti sutunu sayisi farkli.')
    feature_index = {name: i for i, name in enumerate(features)}
    print(f'Model: {MODEL_NAME} | Hastalik sayisi: {len(model.classes_)} | Belirti sayisi: {len(features)}', flush=True)

    for title, symptoms in TESTLER:
        print('\n' + '=' * 65)
        print('TEST:', title)
        missing = [s for s in symptoms if s not in feature_index]
        if missing:
            print('ATLANDI - modelde bulunmayan belirtiler:', ', '.join(missing))
            continue
        print('Girdiler:', ', '.join(symptoms))
        if any(block.issubset(set(symptoms)) for block in ACIL_KOMBINASYONLAR):
            print('ACIL UYARI: Gogus agrisi ve nefes darligi birlikte bildirildi.')
            print('Yeni/ani veya siddetli sikayetlerde 112; hastalik siralamasi gosterilmiyor.')
            continue
        x = np.zeros((1, len(features)), dtype=np.uint8)
        for symptom in symptoms:
            x[0, feature_index[symptom]] = 1
        scores = model.predict_proba(x)[0]
        top = np.argsort(scores)[::-1][:5]
        print('Ilk 5 model sinifi (tani degildir):')
        for rank, idx in enumerate(top, 1):
            print(f'  {rank}. {model.classes_[idx]} | skor: {scores[idx]:.4f}')
        if len(symptoms) <= 2:
            print('UYARI: Yalnizca 2 belirti var; tahmin guvenilirligi sinirlidir.')
        print('Skorlar gercek hastalik olasiligi degildir.')

    print('\nBitti. Web uygulamasi, veriler ve modeller degistirilmedi.')


if __name__ == '__main__':
    main() 