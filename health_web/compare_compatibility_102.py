"""Replay the preserved pre-change inputs; never retrain or overwrite baseline."""
import json
from pathlib import Path
try:
    from .app import create_app
    from .model_102 import suggest
    from .symptom_compatibility import knowledge
    from .turkish_nlp import extract
except ImportError:
    from app import create_app
    from model_102 import suggest
    from symptom_compatibility import knowledge
    from turkish_nlp import extract

REPORTS=Path(__file__).resolve().parent/'migration_reports/compatibility_102'


def compare():
    before=json.loads((REPORTS/'before.json').read_text(encoding='utf-8'))
    results=[]
    for scenario in before:
        client=create_app().test_client()
        csrf=client.get('/api/bootstrap').json['csrf_token']
        def send(text):
            response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
            assert response.status_code==200,response.get_json()
            return response.json
        after=send(scenario['input'])
        entry=dict(scenario=scenario['scenario'],input=scenario['input'],
                   before=scenario['response']['message'],after=after['message'])
        if after['message']['status']=='safety_clarification':
            followup=send('Hayır')
            entry['after_safety_denied']=followup['message']
            facts=followup['chat']['observations']
        else:facts=after['chat']['observations']
        positive=[f['id'] for f in facts if f['value']=='var']
        negative=[f['id'] for f in facts if f['value']=='yok']
        uncertain=[f['id'] for f in facts if f['value']=='bilmiyorum']
        result=suggest(positive,negative,uncertain)
        entry['audit']=result.get('candidate_audit',[])
        assert len(entry['audit'])==102
        entry['raw_model_top3']=[r['disease'] for r in sorted(entry['audit'],key=lambda r:r['model_rank'])[:3]]
        results.append(entry)
    data=dict(checked_on=knowledge()['checked_on'],rule_count=len(knowledge()['rules']),
              candidate_pool=102,synthetic_examples=True,training_performed=False,
              scores_are_not_clinical_probabilities=True,comparisons=results)
    (REPORTS/'comparison.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for entry in results:
        old=[c['disease'] for c in entry['before']['candidates']]
        new=[c['disease'] for c in entry['after']['candidates']]
        print(entry['scenario'],old,'->',entry['after']['status'],new)
        if 'after_safety_denied' in entry:
            print('  After safety denied:',[c['disease'] for c in entry['after_safety_denied']['candidates']])
    return data


if __name__=='__main__':compare()
