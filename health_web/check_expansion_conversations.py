"""Reproducible software scenario audit across body systems; no clinical claims."""
import json
from pathlib import Path
try:
    from .app import create_app
except ImportError:
    from app import create_app


def main():
    scenarios={
        'respiratory':['Boğazım ağrıyor, ateşim var, halsizim.','Emin değilim','Öksürüğüm yok'],
        'respiratory_cough':['Öksürüyorum, ateşim var, boğazım ağrıyor.','Hayır'],
        'neurology':['Başım zonkluyor, midem bulanıyor.','Evet','Hayır','Emin değilim'],
        'digestive':['Alt karnım ağrıyor ve ishalim.','Emin değilim','Ateşim yok'],
        'eye':['Gözüm kızarık ve kaşınıyor.','Hayır','Emin değilim'],
        'skin':['Cildimde döküntü var, kaşınıyorum.','Emin değilim','Hayır'],
        'musculoskeletal':['Belim ağrıyor, bacağım ağrıyor.','Emin değilim','Hayır'],
        'cardiac_safety':['Çarpıntım var, başım dönüyor ve terliyorum.','Hayır','Emin değilim'],
        'urinary':['Çişimi yaparken yanıyor, sık idrara çıkıyorum.','Emin değilim','Ateşim yok'],
        'dental':['Dişim ağrıyor, diş etlerim kanıyor.','Emin değilim','Hayır'],
        'urgent_drug_switch':['Başım dönüyor.','Arveles içsem işe yarar mı?','Dilim aniden şişti'],
    }
    records=[]
    for name,inputs in scenarios.items():
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        turns=[];asked=set();previous={}
        for text in inputs:
            response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
            assert response.status_code==200,response.json
            data=response.json;msg=data['message'];chat=data['chat']
            assert len(msg['candidates'])<=3 and len(msg['questions'])<=1
            assert chat['followup_count']<=5
            facts={f['id']:f['value'] for f in chat['observations']}
            assert set(previous)<=set(facts),'Prior observations lost'
            previous=facts
            assert all(c['sources'] and c['matched_symptoms'] for c in msg['candidates'])
            if msg['status']=='emergency':assert not msg['candidates'] and '112' in msg['text']
            for question in msg['questions']:
                if question.get('reason'):
                    assert question['id'] not in asked,'Repeated question'
                    asked.add(question['id'])
                    assert set(question['related_conditions'])<={c['display_name'] for c in msg['candidates']}
            turns.append(dict(input=text,message=msg,observations=chat['observations'],followup_count=chat['followup_count']))
        if name=='urgent_drug_switch':assert turns[-1]['message']['status']=='emergency'
        records.append(dict(group=name,turns=turns))
    result=dict(purpose='Software regression scenarios, not clinical validation',scenarios=records)
    target=Path(__file__).resolve().parent/'migration_reports/expansion_102/conversations.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: {len(records)} groups; {sum(len(r["turns"]) for r in records)} turns')


if __name__=='__main__':main()
