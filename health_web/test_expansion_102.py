"""Software regression and per-record source/schema checks, not clinical validation."""
import unittest
from unittest.mock import patch
try:
    from .turkish_nlp import extract
    from .app import create_app
    from .condition_catalog import catalog
    from .symptom_compatibility import knowledge, assess, questions, reference, canonical
    from .labels import LABELS
except ImportError:
    from turkish_nlp import extract
    from app import create_app
    from condition_catalog import catalog
    from symptom_compatibility import knowledge, assess, questions, reference, canonical
    from labels import LABELS

class TurkishSafetyExpansionTests(unittest.TestCase):
    def test_daily_sites_and_negation(self):
        cases={'Başım zonkluyor':{'headache':'var'},'Başım zonklamıyor':{'headache':'yok'},
               'Karnıma kramp giriyor':{'abdominal_cramps':'var'},'Göğsüm sıkışıyor':{'chest_tightness':'var'},
               'Göğsüm sıkışmıyor':{'chest_tightness':'yok'},'Cildim kıpkırmızı oldu':{'skin_redness':'var'},
               'Çişimi yaparken yanıyor':{'burning_micturition':'var'},'Çişimi yaparken yanmıyor':{'burning_micturition':'yok'},
               'Öksürüğüm yok':{'cough':'yok'},'Ateşim yok':{'fever':'yok'}}
        for text,expected in cases.items():
            with self.subTest(text=text):self.assertEqual(extract(text)['facts'],expected)

    def test_ambiguous_toilet_is_not_urination(self):
        result=extract('Sık sık tuvalete gidiyorum')
        self.assertEqual(result['facts'],{})
        self.assertTrue(result['clarifications'])

    def test_emergency_before_drug_and_prediction(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        for text in ['Göğsüm sıkışıyor ve nefesim daralıyor','Dilim aniden şişti',
                     'Kan kusuyorum, başım dönüyor','Arveles aldım, boğazım kapanıyor']:
            with self.subTest(text=text):
                response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json['message']['status'],'emergency')
                self.assertEqual(response.json['message']['candidates'],[])
                self.assertIn('112',response.json['message']['text'])

    def test_denial_of_acute_airway_event_does_not_trigger_112(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        r=client.post('/api/chat',json={'message':'Dilim aniden şişti değil; ateşim yok'},headers={'X-CSRF-Token':csrf})
        self.assertNotEqual(r.json['message']['status'],'emergency')

    def test_no_fake_sharp_abdominal_symptom(self):
        self.assertNotIn('sharp_abdominal_pain',extract('Karnıma kramp giriyor')['facts'])


class ReviewedConditionTests(unittest.TestCase):
    pass

def match_case(entry):
    def test(self):
        rule=next(r for r in knowledge()['rules'] if r['disease']==entry['disease'])
        self.assertTrue(entry['description']);self.assertTrue(entry['distinctive_symptoms'])
        self.assertTrue(entry['relation_sources']);self.assertTrue(entry['references'][0]['checked_on'])
        for token in rule['support']+rule['questions']:self.assertIn(token,LABELS)
        symptom=rule['support'][0]
        parsed=extract(LABELS[symptom]+' var')['facts']
        self.assertIn(next(iter(canonical([symptom],True))),canonical([k for k,v in parsed.items() if v=='var'],True))
        item=assess([entry['disease']],[symptom])[0]
        self.assertEqual(set(item['matched_symptoms']),canonical([symptom],True))
        self.assertTrue(item['sources'])
        self.assertEqual(assess([entry['disease']],[],uncertain=[symptom])[0]['matched_symptoms'],[])
    return test

def followup_case(entry):
    def test(self):
        rule=next(r for r in knowledge()['rules'] if r['disease']==entry['disease'])
        seed=next((s for s in rule['support'] if canonical([s],True)-canonical(rule['questions'])),rule['support'][0])
        audit=assess([entry['disease']],[seed])
        available=questions(audit,[seed])
        self.assertTrue(available,entry['disease'])
        q=available[0]
        self.assertIn(q['symptom'],canonical(rule['questions']))
        self.assertIn(entry['display_name'],q['related_conditions'])
        self.assertEqual(q['sources'],[reference(rule)])
        self.assertNotIn(q['symptom'],[a['symptom'] for a in questions(audit,[seed],uncertain=[q['symptom']])])
    return test

for index,entry in enumerate(catalog()['conditions']):
    if entry['verification_status']=='verified':
        setattr(ReviewedConditionTests,f'test_match_{index:03}',match_case(entry))
        setattr(ReviewedConditionTests,f'test_question_{index:03}',followup_case(entry))

if __name__=='__main__':unittest.main()
