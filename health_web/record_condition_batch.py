"""Offline authoring helper; accepts manually source-reviewed rows, never fetches/fits."""
import json
from pathlib import Path
import re
from urllib.parse import urlparse

HERE=Path(__file__).resolve().parent
ALLOWED={'www.nhs.uk','www.cdc.gov','medlineplus.gov','www.niddk.nih.gov',
         'www.niams.nih.gov','www.nimh.nih.gov','www.nei.nih.gov','www.ninds.nih.gov',
         'www.ncbi.nlm.nih.gov','my.clevelandclinic.org','www.mayoclinic.org','www.msdmanuals.com'}

def record(rows,group,labels=None):
    path=HERE/'conditions_102.json';data=json.loads(path.read_text(encoding='utf-8'))
    existing=json.loads((HERE/'symptom_compatibility.json').read_text(encoding='utf-8'))
    original={r['disease']:r for r in existing['rules']}
    byid={r['disease']:r for r in data['conditions']}
    for row in rows:
        # disease | final URL | source title | Turkish paraphrase | support | questions | distinctive | scope
        disease,url,title,summary,support,questions,anchors,scope=row.split('|')
        if disease not in byid:raise ValueError('Unknown class: '+disease)
        if urlparse(url).hostname not in ALLOWED:raise ValueError('Unreviewed source host')
        ident='condition102_'+re.sub('[^a-z0-9]+','_',disease).strip('_')
        ref=dict(id=ident,title=title,url=url,checked_on='2026-10-18',
                 sections=['Overview and symptom statements reviewed'],verification='Content opened and reviewed; not clinician approval')
        entry=byid[disease]
        entry.update(description=summary,verification_status='verified',checked_on='2026-10-18',
                     references=[ref],evidence_paraphrase=summary,group=group,scope_note=scope,
                     uses_existing_rule=disease in original)
        entry.pop('missing_reason',None)
        if disease not in original:
            entry.update(support=support.split(','),questions=questions.split(','),
                         anchor_any=anchors.split(',') if anchors else [])
        entry['distinctive_symptoms']=(original[disease].get('anchor_any',[])+original[disease].get('anchor_all',[])
                                       or original[disease]['questions']) if disease in original else (anchors.split(',') if anchors else questions.split(','))
        entry['relation_sources']={key:[ident] for key in ('description','support','distinctive_symptoms','questions')}
    if labels:data['context_labels'].update(labels)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(group+': '+str(sum(r['verification_status']=='verified' for r in byid.values()))+'/102 source-reviewed records',flush=True)
