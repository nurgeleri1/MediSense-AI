"""Build the offline, reviewed medicine catalog from saved official documents.

Downloading alone is not clinical verification. Review drug_profiles.json against
the corresponding KT/KUB before running this utility after a source refresh.
"""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent


def build():
    folder=HERE/'drug_sources'
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    profiles=json.loads((HERE/'drug_profiles.json').read_text(encoding='utf-8'))
    assert set(profiles)=={item['id'] for item in manifest}
    products=[]
    for item in manifest:
        for doc in item['documents']:
            assert hashlib.sha256((folder/doc['file']).read_bytes()).hexdigest()==doc['sha256']
        profile=profiles[item['id']]
        sources=[dict(id=item['id']+'_'+doc['kind'].lower(),
                      title='TİTCK · '+profile['name']+' · '+doc['kind'],
                      url=doc['url'],checked_on=item['checked_on'],
                      approval_date=doc['approval_date'],sha256=doc['sha256'],
                      sections=['Etkin madde ve form','1. Kullanım alanları','2. Uyarılar ve etkileşimler','4. Yan etkiler']
                          if doc['kind']=='KT' else ['2. Bileşim','3. Form','4.1 Endikasyonlar','4.3–4.5 Uyarılar ve etkileşimler','4.8 İstenmeyen etkiler'])
                 for doc in item['documents']]
        products.append(dict(profile,id=item['id'],checked_on=item['checked_on'],
                             verification='official_documents_reviewed',sources=sources))
    families={}
    for family in sorted({key.split('_')[0].upper() for key in profiles}):
        index=next((item['index_file'] for item in manifest
                    if item['id'].startswith(family.lower()+'_') and 'index_file' in item),family+'.json')
        rows=json.loads((folder/index).read_text(encoding='utf-8'))['data']
        if family=='PANTO': rows=[r for r in rows if r['name'].startswith('PANTO ')]
        if family=='CIPRO': rows=[r for r in rows if r['name'].replace('İ','I').upper().startswith('CIPRO ')]
        if index!=family+'.json':
            # Some official index labels omit the pharmaceutical form. Enrich
            # only the exact reviewed row from its own KT/KUB, not other variants.
            names={item['registry']['name']:profiles[item['id']]['name'] for item in manifest
                   if item['id'].startswith(family.lower()+'_') and 'index_file' in item}
            rows=[dict(row,name=names.get(row['name'],row['name'])) for row in rows]
        # Identity only: unreviewed variants are used to ask for clarification,
        # never as medical information or as a substitute for a verified product.
        families[next(p['brand'] for p in products if p['id'].startswith(family.lower()+'_'))]=[
            dict(name=r['name'],element=r['element']) for r in rows]
    data=dict(version=1,checked_on=max(p['checked_on'] for p in products),registry_url='https://www.titck.gov.tr/kubkt',
              review_note='Türkçe editoryal özet; klinisyen onayı veya kişisel tedavi önerisi değildir. Kapsamlı etkileşim denetleyicisi değildir.',
              products=products,families=families)
    (HERE/'drug_knowledge.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Reviewed products:',len(products),'brand families:',len(families))


if __name__=='__main__':build()
