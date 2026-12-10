"""Software behavior tests; not clinical validation."""
import unittest
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
try:
    from .app import create_app
    from .health_recommendations import recommend, knowledge
    from .turkish_nlp import extract
except ImportError:
    from app import create_app
    from health_recommendations import recommend, knowledge
    from turkish_nlp import extract


class RecommendationTests(unittest.TestCase):
    def test_eight_requested_scenarios(self):
        scenarios=[('Boğazım ağrıyor, ateşim var, halsizim.','nhs_throat_smoke'),
                   ('Başım ağrıyor ve midem bulanıyor.','nhs_headache_relax'),
                   ('Karnım ağrıyor ve ishalim.','nhs_gut_rest'),
                   ('Gözlerim kızarıyor ve kaşınıyor.','eye_cool'),
                   ('Öksürüyorum ve burnum akıyor.','nhs_resp_rest'),
                   ('Başım dönüyor.','dizzy_rest'),
                   ('İdrar yaparken yanıyor.','urinary_fluids'),
                   ('Göğsüm ağrıyor ve nefesim daralıyor.',None)]
        for text,expected in scenarios:
            with self.subTest(text=text):
                client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
                r=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
                self.assertEqual(r.status_code,200,r.json)
                m=r.json['message'];rec=m['recommendations']
                ids={i['id'] for key in ('care','avoid') for i in rec[key]}
                if expected:
                    self.assertIn(expected,ids);self.assertIn('Size Önerilerim',m['text'])
                    for key in ('care','avoid','doctor','warnings'):
                        for item in rec[key]:
                            self.assertTrue(item['sources']);self.assertTrue(item['checked_on'])
                else:
                    self.assertEqual(m['status'],'emergency');self.assertEqual(ids,set())
                    self.assertEqual(m['candidates'],[]);self.assertIn('112',m['text'])

    def test_negatives_unknowns_and_unverified_rules_do_not_enable_care(self):
        self.assertFalse(recommend({'dizziness':'bilmiyorum','itchy_eyes':'yok'})['care'])
        data={'sources':{},'rules':[{'id':'draft','verification_status':'draft','source':'unknown'}]}
        with patch(recommend.__module__+'.knowledge',return_value=data):
            result=recommend({'dizziness':'var'})
        self.assertTrue(result['missing_care']);self.assertFalse(result['care'])

    def test_updates_without_candidate_rank_change_and_keeps_prior_facts(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        def send(text):return client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf}).json
        first=send('Gözlerim kızarıyor ve kaşınıyor.')
        second=send('Başım dönüyor.')
        self.assertIn('dizzy_avoid',{i['id'] for i in second['message']['recommendations']['avoid']})
        self.assertIn('eye_cool',{i['id'] for i in second['message']['recommendations']['care']})
        third=send('Başım dönmüyor, gözlerim kızarıyor.')
        self.assertNotIn('dizzy_avoid',{i['id'] for i in third['message']['recommendations']['avoid']})
        again=send('Başka ne olabilir?')
        self.assertIn('eye_cool',{i['id'] for i in again['message']['recommendations']['care']})
        self.assertNotIn('önceki bakım ve başvuru önerileri',again['message']['text'])
        facts={i['id']:i['value'] for i in again['chat']['observations']}
        self.assertEqual(facts['itchy_eyes'],'var');self.assertEqual(facts['dizziness'],'yok')

    def test_restrictions_and_safety_override_everything(self):
        facts={'cough':'var','burning_micturition':'var','difficulty_swallowing':'bilmiyorum'}
        for context in ({},{'fluid_restriction':True}):
            result=recommend(facts,context=context)
            self.assertFalse(any('fluids' in i['id'] for i in result['care']))
        for status in ('emergency','safety_clarification','assessment_finished'):
            result=recommend({'itchy_eyes':'var'},status=status)
            self.assertFalse(any(result[k] for k in ('care','avoid','doctor','warnings')))

    def test_irrelevant_advice_is_absent(self):
        result=recommend({'itchy_eyes':'var','redness_of_eyes':'var'})
        self.assertFalse(any(i['id'].startswith(('dizzy','urinary','nhs_gut')) for k in ('care','avoid','doctor') for i in result[k]))

    def test_every_new_rule_has_traceable_source_and_reported_trigger(self):
        try:
            from .mapping_102 import DISEASE_LABELS
            from .labels import LABELS
        except ImportError:
            from mapping_102 import DISEASE_LABELS
            from labels import LABELS
        data=knowledge()
        for rule in data['rules']:
            with self.subTest(rule=rule['id']):
                self.assertEqual(rule['verification_status'],'verified')
                self.assertTrue(data['sources'][rule['source']]['checked_on'])
                self.assertTrue(data['sources'][rule['source']]['url'].startswith('https://www.nhs.uk/'))
                self.assertTrue(set(rule['conditions'])<=set(DISEASE_LABELS))
                self.assertTrue(set(rule['any'])<=set(LABELS))
                candidate=[{'disease':d} for d in rule['conditions']]
                # Candidate names without reported symptoms never enable care.
                empty=recommend({},candidate)
                self.assertFalse(any(empty[k] for k in ('care','avoid','doctor','warnings')))
                positive={t:'var' for t in rule['any']}
                result=recommend(positive,candidate)
                self.assertIn(rule['id'],{i['id'] for i in result[rule['category']]})
                denied=recommend({t:'yok' for t in rule['any']},candidate)
                self.assertNotIn(rule['id'],{i['id'] for i in denied[rule['category']]})

    def test_condition_specific_care_needs_compatible_context(self):
        self.assertNotIn('back_active',{i['id'] for i in recommend({'lower_back_pain':'var'})['care']})
        candidate=[{'disease':'chronic back pain'}]
        result=recommend({'lower_back_pain':'var','fever':'bilmiyorum'},candidate)
        self.assertNotIn('back_active',{i['id'] for i in result['care']})
        result=recommend({'redness_of_eyes':'var','sensitivity_to_light':'bilmiyorum'})
        self.assertNotIn('eye_cool',{i['id'] for i in result['care']})

    def test_followup_answer_recomputes_even_when_candidate_list_is_stable(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        client.post('/api/chat',json={'message':'Boğazım ağrıyor, ateşim var, halsizim.'},headers={'X-CSRF-Token':csrf})
        # Grouped fever red-flag question first (step C); the follow-up question comes after it.
        first=client.post('/api/chat',json={'message':'Hayır'},headers={'X-CSRF-Token':csrf}).json
        self.assertTrue(first['message']['questions'])
        q=first['chat']['active_question']
        second=client.post('/api/chat',json={'message':'Emin değilim'},headers={'X-CSRF-Token':csrf}).json
        self.assertTrue(second['message']['recommendations']['care'])
        self.assertNotIn('önceki bakım ve başvuru önerileri',second['message']['text'])
        facts={i['id']:i['value'] for i in second['chat']['observations']}
        self.assertEqual(facts[q],'bilmiyorum');self.assertEqual(facts['sore_throat'],'var')
        self.assertNotIn(q,[x['id'] for x in second['message']['questions']])

    def test_new_symptom_is_not_hidden_behind_old_advice_limit(self):
        facts={k:'var' for k in ('cough','sore_throat','headache','diarrhoea','itchy_eyes','dizziness')}
        result=recommend(facts,focus=['dizziness'])
        self.assertEqual(result['care'][0]['id'],'dizzy_rest')
        self.assertLessEqual(len(result['care']),5)

    def test_missing_care_is_explicit_without_using_illness_guess(self):
        result=recommend({'scrotal_mass':'var'},[{'disease':'varicocele of the testicles'}])
        self.assertTrue(result['missing_care']);self.assertEqual(result['care'],[])

    def test_original_catalog_and_nhs_safety_content_are_unchanged(self):
        here=Path(__file__).resolve().parent
        before=json.loads((here/'migration_reports/recommendations_before.json').read_text(encoding='utf-8'))
        for name in ('conditions_102.json','medical_information.json','medical_information.py','web_safety.py','static/style.css'):
            self.assertEqual(hashlib.sha256((here/name).read_bytes()).hexdigest(),before[name],name)

if __name__=='__main__':unittest.main()
