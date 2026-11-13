from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = DATA / 'processed'
OUT.mkdir(parents=True, exist_ok=True)

old_desc = pd.read_csv(DATA / 'symptom_Description.csv', dtype=str).fillna('')
old_prec = pd.read_csv(DATA / 'symptom_precaution.csv', dtype=str).fillna('')
new = pd.read_csv(DATA / 'disease_knowledge_candidates_v5.csv', dtype=str).fillna('')

columns = ['disease','description','symptoms','distinguishing_features','emergency_warning','precautions','source_url','category','review_status','data_origin']
old_prec['key'] = old_prec['Disease'].str.strip().str.casefold().replace({'dimorphic hemorrhoids(piles)':'dimorphic hemmorhoids(piles)'})
prec_map = {row['key']: ' | '.join(str(row[c]).strip() for c in ['Precaution_1','Precaution_2','Precaution_3','Precaution_4'] if str(row[c]).strip()) for _,row in old_prec.iterrows()}
old_rows = []
for _, row in old_desc.iterrows():
    disease = row['Disease'].strip()
    key = disease.casefold().replace('dimorphic hemorrhoids(piles)','dimorphic hemmorhoids(piles)')
    old_rows.append({'disease':disease, 'description':row['Description'].strip(), 'symptoms':'', 'distinguishing_features':'', 'emergency_warning':'', 'precautions':prec_map.get(key,''), 'source_url':'', 'category':'', 'review_status':'legacy_unverified', 'data_origin':'legacy_41'})
old = pd.DataFrame(old_rows, columns=columns)
new = new.copy()
new['data_origin'] = 'candidate_39'
new = new.reindex(columns=columns, fill_value='')
merged = pd.concat([old,new], ignore_index=True)
merged['normalized_name'] = merged['disease'].str.strip().str.casefold()
duplicates = merged.loc[merged['normalized_name'].duplicated(keep=False),'disease'].tolist()
merged = merged.drop(columns='normalized_name')
merged.to_csv(OUT / 'disease_knowledge_merged.csv',index=False,encoding='utf-8-sig')
report = [f'Toplam kayit: {len(merged)}', f'Eski kayit: {len(old)}',f'Yeni kayit: {len(new)}',f'Birebir isim cakismasi: {duplicates}',f'Kaynak URL bos: {(merged.source_url.str.strip()=="").sum()}',f'Belirti alani bos: {(merged.symptoms.str.strip()=="").sum()}',f'Acil uyari alani bos: {(merged.emergency_warning.str.strip()=="").sum()}',f'Eski kayitlarda kaynak/klinik dogrulama yoktur.',f'Yeni kayitlar da klinik uzman tarafindan onaylanmamistir.',f'Bu bilgi tabani model egitim verisi degildir.']
(OUT / 'knowledge_merge_report.txt').write_text('\n'.join(report)+'\n',encoding='utf-8')
print('\n'.join(report))
print('Kaydedildi:', OUT / 'disease_knowledge_merged.csv')
