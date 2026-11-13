"""Explicit maintenance utility: snapshot public TİTCK records, never run at request time."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import requests
import sys
from io import BytesIO
from datetime import datetime, timezone, timedelta

sys.path.insert(0,str(Path(__file__).with_name('.source_tools')))

# Index positions refer to the saved regulator response, not to future live queries.
SELECTED={'PAROL':[7,2], 'MAJEZ':[0,1], 'AUGMENT':[1,2], 'ARVELES':[2],
          'APRANAX':[1], 'DOLVEN':[2,0], 'NUROFEN':[0], 'MINOSET':[0],
          'ASPIRIN':[1], 'CORASPIN':[1], 'VOLTAREN':[0], 'BUSCOPAN':[0],
          'RENNIE':[0], 'GAVISCON':[1], 'NEXIUM':[1], 'PANTO':[34],
          'LANSOR':[1], 'ZYRTEC':[1], 'AERIUS':[1], 'CLARITINE':[0],
          'VENTOLIN':[1], 'EUTHYROX':[2], 'BELOC':[0], 'CIPRALEX':[0]}

BASE='https://www.titck.gov.tr'
DEST=Path(__file__).with_name('drug_sources')
BRANDS=['PAROL','MAJEZ','AUGMENT','ARVELES','APRANAX','DOLVEN','NUROFEN',
        'MINOSET','ASPIRIN','CORASPIN','VOLTAREN','BUSCOPAN','RENNIE',
        'GAVISCON','NEXIUM','PANTO','LANSOR','ZYRTEC','AERIUS','CLARITINE',
        'VENTOLIN','GLUCOPHAGE','EUTHYROX','BELOC','CIPRALEX']


def fetch_index(brands):
    DEST.mkdir(exist_ok=True)
    with requests.Session() as session:
        response=session.get(BASE+'/kubkt',timeout=45)
        response.raise_for_status()
        token=re.search(r'_token:\s*"([^"]+)"',response.text).group(1)
        for brand in brands:
            params={'_token':token,'draw':1,'start':0,'length':100,
                    'search[value]':brand,'order[0][column]':4,'order[0][dir]':'desc'}
            for i,name in enumerate(['name','element','firmName','confirmationDateKub',
                                      'confirmationDateKt','documentPathKub','documentPathKt']):
                params[f'columns[{i}][data]']=name
                params[f'columns[{i}][searchable]']='true'
                params[f'columns[{i}][orderable]']='true'
            response=session.post(BASE+'/getkubktviewdatatable',data=params,timeout=45)
            response.raise_for_status()
            data=response.json()
            (DEST/(brand+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
            print(brand,len(data.get('data',[])),flush=True)


def fetch_documents(checked_on):
    from pypdf import PdfReader
    manifest=[]
    for brand,indices in SELECTED.items():
        rows=json.loads((DEST/(brand+'.json')).read_text(encoding='utf-8'))['data']
        for index in indices:
            row=rows[index]
            item=dict(id=f'{brand.lower()}_{index}',registry=row,checked_on=checked_on,documents=[])
            for kind in ['Kt','Kub']:
                url=re.search(r'href="([^"]+)"',row['documentPath'+kind]).group(1)
                path=DEST/(item['id']+'_'+kind.lower()+'.pdf')
                if path.exists():
                    content=path.read_bytes()
                else:
                    response=requests.get(url,timeout=45)
                    response.raise_for_status()
                    content=response.content
                if not content.startswith(b'%PDF'):
                    raise ValueError('Not a PDF: '+url)
                reader=PdfReader(BytesIO(content))
                text='\n\n'.join(page.extract_text() or '' for page in reader.pages)
                if len(text)<1000:
                    raise ValueError('PDF requires manual OCR: '+url)
                path.write_bytes(content)
                path.with_suffix('.txt').write_text(text,encoding='utf-8')
                item['documents'].append(dict(kind=kind.upper(),url=url,file=path.name,
                    sha256=hashlib.sha256(content).hexdigest(),pages=len(reader.pages),
                    approval_date=row['confirmationDate'+kind]))
            manifest.append(item)
            print(item['id'],ascii(row['name']),flush=True)
            (DEST/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brands',nargs='*')
    parser.add_argument('--documents',action='store_true')
    parser.add_argument('--checked-on',default=datetime.now(timezone(timedelta(hours=3))).date().isoformat())
    args=parser.parse_args()
    if args.documents:
        fetch_documents(args.checked_on)
    else:
        fetch_index(args.brands or BRANDS)
