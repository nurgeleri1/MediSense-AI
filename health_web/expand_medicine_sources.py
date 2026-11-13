"""Maintenance only: snapshot official indexes separately from existing documents."""
from pathlib import Path
import json
import re
import requests
import sys
import hashlib
from io import BytesIO

HERE=Path(__file__).resolve().parent
DEST=HERE/'drug_sources/expansion_20261019'
BRANDS=['CALPOL','VERMIDON','DOLOREX','BRUFEN','KLAMOKS','AMOKLAVIN','ZINNAT','CIPRO',
        'FLAGYL','MONODOKS','PANTPAS','XYZAL','TELFAST','PULMICORT','SINGULAIR','GLIFOR','NORVASC']
SELECTED={'CALPOL':1,'VERMIDON':2,'DOLOREX':0,'BRUFEN':1,'KLAMOKS':2,'AMOKLAVIN':2,
          'ZINNAT':0,'CIPRO':6,'FLAGYL':1,'MONODOKS':0,'PANTPAS':1,'TELFAST':0,
          'PULMICORT':1,'SINGULAIR':2,'GLIFOR':4,'NORVASC':4}

def documents():
    sys.path.insert(0,str(HERE/'.source_tools'))
    from pypdf import PdfReader
    from urllib.parse import urlparse
    manifest=[]
    for brand,index in SELECTED.items():
        row=json.loads((DEST/(brand+'.json')).read_text(encoding='utf-8'))['data'][index]
        ident=brand.lower()+'_'+str(index)
        item=dict(id=ident,registry=row,checked_on='2026-10-19',index_file='expansion_20261019/'+brand+'.json',documents=[])
        for kind in ('Kt','Kub'):
            url=re.search(r'href="([^"]+)"',row['documentPath'+kind]).group(1)
            if urlparse(url).hostname not in {'titck.gov.tr','www.titck.gov.tr'}:raise ValueError('Non-official source')
            path=DEST/(ident+'_'+kind.lower()+'.pdf')
            if path.exists():content=path.read_bytes()
            else:
                response=requests.get(url,timeout=45);response.raise_for_status();content=response.content
            if not content.startswith(b'%PDF'):raise ValueError('Not PDF')
            pdf=PdfReader(BytesIO(content));text='\n\n'.join(page.extract_text() or '' for page in pdf.pages)
            if len(text)<1000:raise ValueError('Manual OCR required: '+ident)
            path.write_bytes(content);path.with_suffix('.txt').write_text(text,encoding='utf-8')
            item['documents'].append(dict(kind=kind.upper(),url=url,file='expansion_20261019/'+path.name,
                sha256=hashlib.sha256(content).hexdigest(),pages=len(pdf.pages),approval_date=row['confirmationDate'+kind]))
        manifest.append(item)
        (DEST/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(ident,ascii(row['name']),flush=True)


def current_vermidon():
    """Retain the old snapshot; fetch the newly approved exact manufacturing variant."""
    sys.path.insert(0,str(HERE/'.source_tools'))
    from pypdf import PdfReader
    from urllib.parse import urlparse
    row=json.loads((DEST/'refresh_20261026/VERMIDON.json').read_text(encoding='utf-8'))['data'][0]
    item=dict(id='vermidon_20261026_genveon',registry=row,checked_on='2026-10-26',
              index_file='expansion_20261019/refresh_20261026/VERMIDON.json',documents=[])
    for kind in ('Kt','Kub'):
        url=re.search(r'href="([^"]+)"',row['documentPath'+kind]).group(1)
        assert urlparse(url).hostname in {'titck.gov.tr','www.titck.gov.tr'}
        response=requests.get(url,timeout=45);response.raise_for_status()
        content=response.content
        assert content.startswith(b'%PDF')
        pdf=PdfReader(BytesIO(content));text='\n\n'.join(page.extract_text() or '' for page in pdf.pages)
        assert len(text)>1000
        path=DEST/(item['id']+'_'+kind.lower()+'.pdf')
        path.write_bytes(content);path.with_suffix('.txt').write_text(text,encoding='utf-8')
        item['documents'].append(dict(kind=kind.upper(),url=url,file='expansion_20261019/'+path.name,
            sha256=hashlib.sha256(content).hexdigest(),pages=len(pdf.pages),approval_date=row['confirmationDate'+kind]))
    (DEST/'vermidon_current_manifest.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(item['id'],flush=True)

def main():
    DEST.mkdir(exist_ok=True)
    target=DEST/'refresh_20261026' if '--refresh' in sys.argv else DEST
    target.mkdir(exist_ok=True)
    with requests.Session() as session:
        response=session.get('https://www.titck.gov.tr/kubkt',timeout=40);response.raise_for_status()
        token=re.search(r'_token:\s*"([^"]+)"',response.text).group(1)
        for brand in BRANDS:
            path=target/(brand+'.json')
            if path.exists():continue
            params={'_token':token,'draw':1,'start':0,'length':100,'search[value]':brand,
                    'order[0][column]':4,'order[0][dir]':'desc'}
            for i,name in enumerate(['name','element','firmName','confirmationDateKub','confirmationDateKt','documentPathKub','documentPathKt']):
                params[f'columns[{i}][data]']=name
                params[f'columns[{i}][searchable]']='true';params[f'columns[{i}][orderable]']='true'
            try:
                response=session.post('https://www.titck.gov.tr/getkubktviewdatatable',data=params,timeout=40)
                response.raise_for_status();data=response.json()
                path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                print(brand,len(data.get('data',[])),flush=True)
            except Exception as error:print(brand,type(error).__name__,str(error)[:120],flush=True)

def verify():
    from concurrent.futures import ThreadPoolExecutor
    items=json.loads((DEST/'manifest.json').read_text(encoding='utf-8'))
    def check(item):
        family=item['id'].split('_')[0].upper()
        rows=json.loads((DEST/'refresh_20261026'/(family+'.json')).read_text(encoding='utf-8'))['data']
        saved=' '.join(item['registry']['name'].split())
        match=next((r for r in rows if ' '.join(r['name'].split())==saved),None)
        result=dict(id=item['id'],checked_on='2026-10-26',current_registry_match=bool(match),documents=[])
        for doc in item['documents']:
            try:
                kind='Kt' if doc['kind']=='KT' else 'Kub'
                current=re.search(r'href="([^"]+)"',match['documentPath'+kind]).group(1) if match else ''
                response=requests.get(doc['url'],timeout=40);response.raise_for_status()
                same=hashlib.sha256(response.content).hexdigest()==doc['sha256']
                result['documents'].append(dict(kind=doc['kind'],url=doc['url'],unchanged=same,current_link_match=current==doc['url']))
            except Exception as error:result['documents'].append(dict(kind=doc['kind'],error=type(error).__name__))
        print(item['id'],all(d.get('unchanged') and d.get('current_link_match') for d in result['documents']),flush=True)
        return result
    with ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(check,items))
    (DEST/'recheck_20261026.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    if '--vermidon-current' in sys.argv:current_vermidon()
    elif '--documents' in sys.argv:documents()
    elif '--verify' in sys.argv:verify()
    else:main()
