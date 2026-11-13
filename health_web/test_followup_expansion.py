"""Source relationship and conversation regressions, not clinical accuracy tests."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
try:
    from .app import create_app
    from .turkish_nlp import extract
    from .symptom_compatibility import assess, questions, knowledge, canonical
    from .condition_catalog import description, catalog
    from .mapping_102 import DISEASE_LABELS
except ImportError:
    from app import create_app
    from turkish_nlp import extract
    from symptom_compatibility import assess, questions, knowledge, canonical
    from condition_catalog import description, catalog
    from mapping_102 import DISEASE_LABELS


class FollowupExpansionTests(unittest.TestCase):
    def test_all_102_source_records_and_original_18_preserved(self):
        here=Path(__file__).resolve().parent
        original=(here/'symptom_compatibility.json').read_bytes()
        self.assertEqual(original,(here/'migration_reports/expansion_102/original_18.json').read_bytes())
        old=json.loads(original)
        current={r['disease']:r for r in knowledge()['rules']}
        for rule in old['rules']:
            for key in ('support','questions','anchor_any','anchor_all','less_support_if_present'):
                self.assertEqual(rule.get(key),current[rule['disease']].get(key))
        self.assertEqual(set(current),set(DISEASE_LABELS))
        self.assertTrue(all(r['verification_status']=='verified' for r in catalog()['conditions']))

    def test_questions_belong_to_displayed_candidates_and_actual_source_owners(self):
        rules={r['disease']:r for r in knowledge()['rules']}
        scenarios=[['sore_throat','fever','fatigue'],['cough','fever','sore_throat'],
                   ['itchy_eyes','redness_of_eyes'],['headache','nausea'],
                   ['lower_abdominal_pain','diarrhoea'],['skin_rash','itching'],
                   ['joint_pain','swelling'],['palpitations','dizziness','sweating'],
                   ['burning_micturition','frequent_urination']]
        for pos in scenarios:
            with self.subTest(pos=pos):
                audit=assess(list(DISEASE_LABELS),pos)
                pool=[r for r in audit if r['compatibility']=='supported'][:3]
                if not pool:pool=[r for r in audit if r['matched_symptoms'] and r['compatibility']=='needs_clarification'][:3]
                available=questions(audit,pos)
                self.assertTrue(available)
                self.assertEqual(len({q['symptom'] for q in available}),len(available))
                for q in available:
                    self.assertTrue(q['related_conditions']);self.assertTrue(q['sources'])
                    self.assertLessEqual(set(q['related_conditions']),{r['display_name'] for r in pool})
                    for name in q['related_conditions']:
                        rule=rules[next(r['disease'] for r in pool if r['display_name']==name)]
                        self.assertIn(q['symptom'],canonical(sum((rule.get(k,[]) for k in ('support','questions','anchor_any','anchor_all')),[])))
                q=available[0]['symptom']
                for state in ('negative','uncertain'):
                    remaining=questions(audit,pos,**{state:[q]})
                    self.assertNotIn(q,[r['symptom'] for r in remaining])

    def test_unverified_description_is_never_used(self):
        with patch(description.__module__+'.entries',return_value={'flu':{'verification_status':'draft','description':'invented'}}):
            self.assertEqual(description('flu'),(None,[]))

    def test_daily_localization_and_negation(self):
        cases=[('Gözüm kaşınıyor',{'itchy_eyes':'var'}),('Gözlerim kaşınmıyor',{'itchy_eyes':'yok'}),
               ('Karnım ağrımıyor',{'abdominal_pain':'yok'}),('Göğsüm ağrımıyor',{'chest_pain':'yok'}),
               ('Dişlerim ağrımıyor',{'toothache':'yok'}),('İdrar yaparken yanmıyor',{'burning_micturition':'yok'}),
               ('Karnımın sağ üstünde ağrı var',{'right_upper_abdominal_pain':'var'}),
               ('Karnımın sol altında ağrı var',{'left_lower_abdominal_pain':'var'}),
               ('Boğazım ağrımıyor, ateşim yok',{'sore_throat':'yok','fever':'yok'}),
               ('Çok sık idrara çıkıyorum',{'frequent_urination':'var'}),
               ('Elektrik çarpar gibi ağrı var',{'electric_shock_pain':'var'}),
               ('Galiba elektrik çarpar gibi ağrı var',{'electric_shock_pain':'bilmiyorum'})]
        for text,facts in cases:
            with self.subTest(text=text):self.assertEqual(extract(text)['facts'],facts)

    def test_new_emergency_before_medicine_and_denial(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        for text,status in [('İdrar yapamıyorum, Arveles alayım mı?','emergency'),
                            ('İdrar yapamıyorum değil, idrara başlamakta zorlanıyorum','possible_conditions')]:
            r=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf}).json['message']
            if status=='emergency':
                self.assertEqual(r['status'],status);self.assertEqual(r['candidates'],[]);self.assertIn('112',r['text'])
            else:self.assertNotEqual(r['status'],'emergency')

    def test_new_catalog_educational_question_does_not_predict(self):
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
        for text in ['Diş apsesi nedir?','Varikosel nedir?','Vajinit nedir?']:
            with self.subTest(text=text):
                result=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf}).json['message']
                self.assertEqual(result['status'],'information');self.assertEqual(result['candidates'],[])
                self.assertTrue(result['sources']);self.assertIn('genel bilgi',result['text'])


if __name__=='__main__':unittest.main()
