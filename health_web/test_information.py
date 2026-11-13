"""Source integrity and context-sensitive educational conversation tests."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlparse
from unittest.mock import Mock
try:
    from .app import create_app, catalog
    from .turkish_nlp import extract
    from .medical_information import knowledge, guidance
except ImportError:
    from app import create_app, catalog
    from turkish_nlp import extract
    from medical_information import knowledge, guidance


def candidate(disease='Influenza',name='Grip',matched=None):
    return {'disease':disease,'display_name':name,'matched_symptoms':matched or ['cough','fatigue']}


class InformationTests(unittest.TestCase):
    def setUp(self):
        self.engine=Mock(return_value={'status':'possible_conditions','questions':[],
                                      'candidates':[candidate()]})
        self.client=create_app(self.engine).test_client()
        self.token=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        response=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.token})
        self.assertEqual(response.status_code,200,response.get_json())
        return response.json['message']

    def test_daily_phrases_and_negation(self):
        cases=[('Başım da ağrıyor.',{'headache':'var'}),
            ('Başım da ağrımıyor.',{'headache':'yok'}),
            ('Boğazım ağrıyor.',{'sore_throat':'var'}),
            ('Boğazım ağrıyor. Bu hastalık nedir?',{'sore_throat':'var'}),
            ('Boğazım da ağrımıyor.',{'sore_throat':'yok'}),
            ('Yutkunmakta zorlanıyorum.',{'difficulty_swallowing':'var'}),
            ('Yutkunmakta zorlanmıyorum.',{'difficulty_swallowing':'yok'}),
            ('Yutkunurken boğazım acıyor.',{'painful_swallowing':'var'})]
        valid={i['id'] for i in catalog()}
        for text,expected in cases:
            with self.subTest(text=text):
                parsed=extract(text)
                self.assertEqual(parsed['facts'],expected)
                self.assertLessEqual(set(parsed['facts']),valid)
        self.assertEqual(extract('Boğazımda tarif edemediğim tuhaf bir his var.')['facts'],{})
        self.assertEqual(extract('Öksürük ilacı kullanıyorum.')['facts'],{})

    def test_initial_result_is_narrative_with_sourced_care(self):
        message=self.send('Öksürüyorum ve halsizim.')
        self.assertIn('Grip:',message['text'])
        self.assertIn('viral bir enfeksiyondur',message['text'])
        self.assertIn('Neler yapabilirsiniz?',message['text'])
        self.assertIn('Ne zaman doktora başvurmalı?',message['text'])
        self.assertIn('kesin tanı',message['text'])
        self.assertTrue(message['narrative_candidates'])
        self.assertTrue(message['sources'])

    def test_care_question_does_not_repeat_conditions_or_guess_symptoms(self):
        self.send('Öksürüyorum ve halsizim.')
        message=self.send('Ne yapmalıyım?')
        self.assertEqual(message['candidates'],[])
        self.assertNotIn('Grip:',message['text'])
        self.assertIn('Neler yapabilirsiniz?',message['text'])
        self.assertNotIn('kastediyorsunuz',message['text'])
        self.engine.assert_called_with(['cough','fatigue'],negative=[],uncertain=[],model_name='logistic_regression')

    def test_single_condition_definition_uses_context(self):
        self.send('Öksürüyorum ve halsizim.')
        message=self.send('Bu hastalık nedir?')
        self.assertIn('Grip:',message['text'])
        self.assertIn('genel bilgi',message['text'])
        self.assertEqual(message['candidates'],[])
        self.assertEqual(self.engine.call_args.args[0],['cough','fatigue'])

    def test_multiple_conditions_need_definition_target(self):
        self.engine.return_value['candidates'].append(candidate('Common Cold','Soğuk algınlığı'))
        self.send('Öksürüyorum ve halsizim.')
        a=self.send('Bu hastalık nedir?')
        self.assertIn('hangisini',a['text'])
        self.assertLessEqual(len(a['questions']),1)
        b=self.send('Grip nedir?')
        self.assertIn('viral bir enfeksiyondur',b['text'])
        self.assertNotIn('Soğuk algınlığı:',b['text'])

    def test_repeated_symptoms_do_not_repeat_results(self):
        first=self.send('Öksürüyorum ve halsizim.')
        second=self.send('Öksürüyorum ve halsizim.')
        third=self.send('Peki başka ne olabilir?')
        self.assertTrue(first['result_updated'])
        self.assertFalse(second['result_updated'])
        self.assertFalse(third['result_updated'])
        self.assertEqual(second['candidates'],[])
        self.assertEqual(third['candidates'],[])
        self.assertNotIn('Grip:',third['text'])

    def test_new_evidence_changes_assessment(self):
        self.send('Öksürüyorum ve halsizim.')
        self.engine.return_value['candidates'][0]['matched_symptoms'].append('headache')
        message=self.send('Başım da ağrıyor.')
        self.assertTrue(message['result_updated'])
        self.assertEqual(message['candidates'][0]['matched_symptoms'],['Öksürük','Yorgunluk','Baş ağrısı'])
        self.assertEqual(self.engine.call_args.args[0],['cough','fatigue','headache'])

    def test_missing_medical_entry_never_uses_training_text(self):
        self.engine.return_value['candidates']=[candidate('Vitamin B12 deficiency','B12 vitamini eksikliği')]
        message=self.send('Halsizim ve öksürüyorum.')
        self.assertIn('açıklama henüz kayıtlı değil',message['text'])
        definition=self.send('Bu hastalık nedir?')
        self.assertIn('açıklama uydurmayacağım',definition['text'])
        self.assertNotIn('vitamin alın',definition['text'].lower())

    def test_negative_or_uncertain_signs_do_not_enable_care(self):
        care,doctors,refs=guidance([],[],True)
        self.assertEqual(care,[])
        self.assertEqual(refs,[])
        message=self.send('Öksürüğüm yok, baş ağrım var mı bilmiyorum.')
        self.assertNotIn('Neler yapabilirsiniz?',message['text'])

    def test_reported_fluid_restriction_is_preserved_outside_model(self):
        self.send('Öksürüyorum ve halsizim.')
        message=self.send('Sıvı kısıtlamam var. Ne yapmalıyım?')
        self.assertNotIn('su için',message['text'])
        self.assertNotIn('su içmeyi',message['text'])
        self.assertIn('Dinlenmeye',message['text'])
        again=self.send('Ne yapmalıyım?')
        self.assertNotIn('su içmeyi',again['text'])
        self.engine.assert_called_with(['cough','fatigue'],negative=[],uncertain=[],model_name='logistic_regression')

    def test_swallow_safety_precedes_advice_and_stays_outside_model(self):
        first=self.send('Boğazım ağrıyor, yutkunmakta zorlanıyorum.')
        self.assertEqual(first['status'],'safety_clarification')
        self.assertEqual(first['questions'][0]['id'],'unable_to_swallow')
        self.assertNotIn('Neler yapabilirsiniz?',first['text'])
        self.assertEqual(self.engine.call_args.args[0],['difficulty_swallowing','sore_throat'])
        second=self.send('Bilmiyorum')
        self.assertEqual(second['status'],'safety_clarification')
        self.assertEqual(second['questions'],[])
        self.assertNotIn('unable_to_swallow',self.engine.call_args.kwargs['uncertain'])
        third=self.send('Tükürüğümü yutabiliyorum.')
        self.assertNotIn('su için',third['text'])
        self.assertNotIn('yudum',third['text'])
        self.assertIn('Yutma güçlüğü için',third['text'])

    def test_unable_to_swallow_emergency_even_when_model_unavailable(self):
        self.engine.side_effect=OSError('unavailable')
        message=self.send('Yutkunamıyorum.')
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        self.assertEqual(message['candidates'],[])
        self.assertNotIn('Neler yapabilirsiniz?',message['text'])
        self.engine.assert_not_called()
        again=self.send('Ne yapmalıyım?')
        self.assertEqual(again['status'],'emergency')

    def test_information_question_cannot_erase_existing_emergency_statement(self):
        client=create_app().test_client()
        token=client.get('/api/bootstrap').json['csrf_token']
        response=client.post('/api/chat',json={'message':'Ciddi nefes darlığım var. Bu hastalık nedir?'},headers={'X-CSRF-Token':token})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json['message']['status'],'emergency')
        self.assertIn('112',response.json['message']['text'])
        self.assertNotIn('Neler yapabilirsiniz?',response.json['message']['text'])

    def test_source_integrity_and_no_drug_doses(self):
        data=knowledge()
        for entry in data['sources'].values():
            self.assertEqual(urlparse(entry['url']).scheme,'https')
            self.assertIn(urlparse(entry['url']).hostname,('www.nhs.uk','medlineplus.gov'))
            self.assertTrue(entry['sections'])
        for entry in list(data['conditions'].values())+data['care_rules']+data['doctor_rules']:
            self.assertIn(entry['source'],data['sources'])
        self.assertIsNone(re.search(r'\b\d+\s*(?:mg|ml|tablet)\b',json.dumps(data,ensure_ascii=False)))
        self.assertIn('Not clinician approval',data['verification'])


if __name__=='__main__': unittest.main()
