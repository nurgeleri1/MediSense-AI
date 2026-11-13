"""Offline statistics only; never train or overwrite a model or dataset."""
from pathlib import Path
import hashlib
import json
import pandas as pd

HERE=Path(__file__).resolve().parent

def prepare():
    path=HERE/'data/medisense_secili_hastaliklar.csv'
    meta_path=HERE/'models_102/metadata.json'
    model_path=HERE/'models_102/logistic_regression.joblib'
    meta=json.loads(meta_path.read_text(encoding='utf-8'))
    df=pd.read_csv(path)
    features=[key for key in df if key!='diseases']
    if features!=meta['feature_names'] or len(features)!=len(set(features)):
        raise ValueError('Dataset/metadata feature order mismatch')
    if df['diseases'].isna().any() or not df[features].isin([0,1]).all().all():
        raise ValueError('Invalid dataset values')
    df['diseases']=df['diseases'].str.strip()
    if sorted(df['diseases'].unique())!=meta['disease_names']:
        raise ValueError('Class labels mismatch')
    frequencies=df.groupby('diseases')[features].mean().reindex(meta['disease_names'])
    data=dict(dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
              metadata_sha256=hashlib.sha256(meta_path.read_bytes()).hexdigest(),
              model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),
              feature_names=features,disease_names=meta['disease_names'],
              rows=len(df),class_counts=df['diseases'].value_counts().to_dict(),
              frequencies=frequencies.round(6).values.tolist(),
              note='Synthetic training-data frequencies for question selection only; not clinical evidence.')
    (HERE/'model_support_102.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    print('Support prepared:',len(df),'rows,',len(features),'features,',len(meta['disease_names']),'classes. No training.')

if __name__=='__main__':prepare()
