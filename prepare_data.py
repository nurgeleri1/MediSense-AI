from pathlib import Path
import re
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
OUT = DATA / 'processed'
OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    'training': 'dataset.csv',
    'descriptions': 'symptom_Description.csv',
    'precautions': 'symptom_precaution.csv',
    'weights': 'Symptom-severity.csv',
}


def normalize_symptom(value):
    if pd.isna(value):
        return pd.NA
    value = str(value).strip().lower().replace('-', '_')
    value = re.sub(r'\s+', '_', value)
    value = re.sub(r'_+', '_', value).strip('_')
    return value if value else pd.NA


def normalize_disease(value):
    if pd.isna(value):
        return pd.NA
    value = re.sub(r'\s+', ' ', str(value).strip())
    return value if value else pd.NA


def main():
    missing = [name for name in FILES.values() if not (DATA / name).exists()]
    if missing:
        raise FileNotFoundError(f'Eksik dosyalar: {missing}. CSV dosyalarini data/ klasorune koyun.')

    tables = {key: pd.read_csv(DATA / name) for key, name in FILES.items()}
    training = tables['training'].copy()
    symptom_cols = [c for c in training if re.fullmatch(r'Symptom_\d+', c)]
    training['Disease'] = training['Disease'].map(normalize_disease)
    for col in symptom_cols:
        training[col] = training[col].map(normalize_symptom)

    # Original row duplicates; symptom order can differ, so also check unordered sets.
    exact_duplicates = int(training.duplicated().sum())
    training = training.drop_duplicates().copy()
    signatures = training[symptom_cols].apply(
        lambda row: tuple(sorted(set(row.dropna().tolist()))), axis=1
    )
    training['_signature'] = signatures
    conflicting = training.groupby('_signature')['Disease'].nunique(dropna=True)
    conflicting_signatures = set(conflicting[conflicting > 1].index)
    conflict_rows = training[training['_signature'].isin(conflicting_signatures)].copy()
    conflict_rows.drop(columns=['_signature']).to_csv(OUT / 'conflicting_records.csv', index=False)
    unordered_duplicates = int(training.duplicated(subset=['Disease', '_signature']).sum())
    training = training.drop_duplicates(subset=['Disease', '_signature']).drop(columns=['_signature'])
    training.to_csv(OUT / 'cleaned_dataset.csv', index=False)

    for key in ('descriptions', 'precautions'):
        table = tables[key].copy()
        table['Disease'] = table['Disease'].map(normalize_disease)
        table.to_csv(OUT / f'cleaned_{key}.csv', index=False)
        tables[key] = table

    weights = tables['weights'].copy()
    weights['Symptom'] = weights['Symptom'].map(normalize_symptom)
    weights.to_csv(OUT / 'cleaned_weights.csv', index=False)

    training_diseases = set(training['Disease'].dropna())
    training_symptoms = set().union(*(set(training[c].dropna()) for c in symptom_cols))
    weight_symptoms = set(weights['Symptom'].dropna())

    lines = [
        'VERI KALITESI RAPORU',
        f'Orijinal kayit: {len(tables["training"])}',
        f'Ayni satir tekrar sayisi: {exact_duplicates}',
        f'Belirti sirasi goz ardi edilince ek tekrar: {unordered_duplicates}',
        f'Temizlenmis kayit: {len(training)}',
        f'Hastalik sayisi: {len(training_diseases)}',
        f'Belirti sayisi: {len(training_symptoms)}',
        f'Farkli hastaliklara atanmis ayni belirti kumeleri: {len(conflicting_signatures)}',
        '',
        'Agirlik dosyasinda eksik belirtiler:',
        *[f' - {s}' for s in sorted(training_symptoms - weight_symptoms)],
        '',
        'Egitim verisinde bulunmayan agirlik kayitlari:',
        *[f' - {s}' for s in sorted(weight_symptoms - training_symptoms)],
    ]
    for key in ('descriptions', 'precautions'):
        other = set(tables[key]['Disease'].dropna())
        lines += ['', f'{key} dosyasinda eksik hastalik adlari:',
                  *[f' - {s}' for s in sorted(training_diseases - other)],
                  f'{key} dosyasinda egitimde olmayan hastalik adlari:',
                  *[f' - {s}' for s in sorted(other - training_diseases)]]
    for key in ('descriptions', 'precautions'):
        table = tables[key]
        content_cols = [c for c in table if c != 'Disease']
        lines.append(f'{key} bos icerik hucresi: {int(table[content_cols].isna().sum().sum())}')
    (OUT / 'quality_report.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    print('\nDosyalar kaydedildi:', OUT)
    print('Not: Bu kontrol tibbi dogrulama yapmaz; yalnizca veri tutarliligini inceler.')


if __name__ == '__main__':
    main()