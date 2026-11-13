"""Model artifact, feature semantics and modern Flask migration regressions."""
import csv
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import joblib
import numpy as np
try:
    from .model_102 import load_bundle, suggest, map_tokens
    from .mapping_102 import FEATURES, NHS_KEYS, DISEASE_LABELS
    from .app import create_app
    from .turkish_nlp import extract
except ImportError:
    from model_102 import load_bundle, suggest, map_tokens
    from mapping_102 import FEATURES, NHS_KEYS, DISEASE_LABELS
    from app import create_app
    from turkish_nlp import extract

HERE=Path(__file__).resolve().parent


class Model102Tests(unittest.TestCase):
    def test_model_and_exact_csv_metadata_order(self):
        model,meta,freq=load_bundle()
        with (HERE/'data/medisense_secili_hastaliklar.csv').open(encoding='utf-8-sig',newline='') as stream:
            columns=next(csv.reader(stream))
        self.assertEqual([c for c in columns if c!='diseases'],meta['feature_names'])
        self.assertEqual(model.n_features_in_,263)
        self.assertEqual(list(model.classes_),meta['disease_names'])
        self.assertEqual(set(model.classes_),set(DISEASE_LABELS))
        self.assertEqual(freq.shape,(102,263))

    def test_only_lr_is_loaded_once_without_fit(self):
        load_bundle.cache_clear()
        original=joblib.load
        with patch.object(joblib,'load',wraps=original) as loader:
            with patch('sklearn.linear_model.LogisticRegression.fit',side_effect=AssertionError('No training allowed')):
                for tokens in [['headache'],['cough','fever'],['cough','fever','sore_throat']]:
                    self.assertEqual(suggest(tokens)['status'],'possible_conditions')
        loader.assert_called_once_with(HERE/'models_102/logistic_regression.joblib')

    def test_unknown_and_negative_do_not_change_binary_vector_or_claim_clinical_absence(self):
        model,meta,_=load_bundle()
        with patch.object(model,'predict_proba',wraps=model.predict_proba) as predict:
            a=suggest(['headache'])
            b=suggest(['headache'],negative=['cough'])
            c=suggest(['headache'],uncertain=['cough'])
        vectors=[call.args[0] for call in predict.call_args_list]
        self.assertTrue(np.array_equal(vectors[0],vectors[1]))
        self.assertTrue(np.array_equal(vectors[0],vectors[2]))
        for result in [a,b,c]:
            self.assertFalse(result['unanswered_are_absent'])
            self.assertFalse(result['clinical_probability'])
            self.assertFalse(result['negative_scoring_applied'])
        self.assertNotIn('cough',[q['symptom'] for q in b['questions']])
        self.assertNotIn('cough',[q['symptom'] for q in c['questions']])

    def test_ambiguous_abdominal_pain_is_not_sharp_abdominal_pain(self):
        self.assertEqual(map_tokens(['abdominal_pain']),set())
        result=suggest(['abdominal_pain'])
        self.assertEqual(result['candidates'],[])
        self.assertTrue(result['mapping_clarifications'])
        self.assertEqual(map_tokens(['sharp_abdominal_pain']),{'sharp abdominal pain'})

    def test_high_fever_denial_does_not_deny_all_fever(self):
        self.assertEqual(map_tokens(['high_fever'],positive=True),{'fever'})
        self.assertEqual(map_tokens(['high_fever']),set())

    def test_positive_response_changes_model_input(self):
        model,meta,_=load_bundle()
        with patch.object(model,'predict_proba',wraps=model.predict_proba) as predict:
            suggest(['cough','fever'])
            suggest(['cough','fever','sore_throat'])
        a,b=[call.args[0] for call in predict.call_args_list]
        self.assertEqual(a[0,meta['feature_names'].index('sore throat')],0)
        self.assertEqual(b[0,meta['feature_names'].index('sore throat')],1)

    def test_two_symptoms_offer_discriminating_question_and_candidates(self):
        result=suggest(['headache','nausea'])
        self.assertEqual(len(result['candidates']),3)
        question=result['questions'][0]
        self.assertTrue(question['related_conditions'])
        self.assertLessEqual(set(question['related_conditions']),{c['display_name'] for c in result['candidates']})
        self.assertIn('kaynakta',question['reason'])
        self.assertTrue(question['sources'])
        self.assertNotIn(question['symptom'],['headache','nausea'])

    def test_legacy_and_new_chest_pain_aliases_preempt_model_loading(self):
        for tokens in [['chest_pain','breathlessness'],['sharp_chest_pain','shortness_of_breath']]:
            with self.subTest(tokens=tokens),patch(__name__.rsplit('.',1)[0]+'.model_102.load_bundle' if '.' in __name__ else 'model_102.load_bundle',side_effect=AssertionError('Emergency must not load model')):
                result=suggest(tokens)
                self.assertEqual(result['status'],'emergency')
                self.assertEqual(result['candidates'],[])
                self.assertIn('112',result['message'])


class Flask102Tests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
        self.bootstrap=self.client.get('/api/bootstrap').json
        self.csrf=self.bootstrap['csrf_token']

    def send(self,text):
        response=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200,response.get_json())
        return response.json

    def test_bootstrap_and_first_message_use_102(self):
        self.assertEqual(self.bootstrap['disease_profile_count'],102)
        self.assertEqual(self.bootstrap['model_backend'],'models_102')
        response=self.send('Başım ağrıyor.')
        self.assertEqual(response['message']['model_backend'],'models_102')
        self.assertEqual(len(response['message']['candidates']),3)
        self.assertIn('klinik hastalık olasılığı değildir',response['message']['text'])
        self.assertEqual(len(response['message']['questions']),1)

    def test_yes_no_unknown_are_separate_and_keep_initial_symptoms(self):
        response=self.send('Başım ağrıyor ve midem bulanıyor.')
        answered={}
        for text,value in [('Evet','var'),('Hayır','yok'),('Emin değilim','bilmiyorum')]:
            token=response['chat']['active_question']
            self.assertIsNotNone(token)
            answered[token]=value
            response=self.send(text)
            facts={i['id']:i['value'] for i in response['chat']['observations']}
            self.assertEqual(facts['headache'],'var')
            self.assertEqual(facts['nausea'],'var')
            self.assertEqual(facts[token],value)
        self.assertEqual(len(answered),3)

    def test_positive_followup_updates_candidate_ranking(self):
        first=self.send('Başım ağrıyor ve midem bulanıyor.')
        token=first['chat']['active_question']
        second=self.send('Evet')
        expected=suggest(['headache','nausea',token])
        actual=[c['disease'] for c in second['message']['candidates']]
        self.assertEqual(actual,[c['disease'] for c in expected['candidates']])
        self.assertNotEqual(second['message']['candidates'],first['message']['candidates'])
        self.assertTrue(second['message']['result_updated'])

    def test_ambiguous_mapping_question_is_not_repeated(self):
        first=self.send('Karnım ağrıyor.')
        second=self.send('Karnım ağrıyor.')
        self.assertTrue(first['message']['questions'])
        self.assertNotEqual(first['message']['questions'],second['message']['questions'])
        self.assertEqual(second['message']['candidates'],[])

    def test_maximum_five_normal_questions_and_no_repeats(self):
        response=self.send('Başım ağrıyor ve midem bulanıyor.')
        tokens=[]
        for _ in range(7):
            questions=response['message']['questions']
            if questions:
                tokens.append(questions[0]['id'])
                self.assertTrue(questions[0].get('reason'))
            response=self.send('Emin değilim')
        self.assertEqual(len(tokens),5)
        self.assertEqual(len(set(tokens)),5)
        self.assertEqual(response['chat']['followup_count'],5)
        self.assertEqual(response['message']['questions'],[])

    def test_stop_resume_and_emergency_while_stopped(self):
        self.send('Başım ağrıyor.')
        stopped=self.send('Bitir')
        self.assertTrue(stopped['chat']['assessment_finished'])
        self.assertIsNone(stopped['chat']['active_question'])
        self.assertEqual(self.send('Öksürüyorum')['message']['status'],'assessment_finished')
        self.assertEqual(self.send('Devam')['message']['status'],'assessment_resumed')
        self.assertEqual(len(self.send('Öksürüyorum')['message']['candidates']),3)
        self.send('Bitir')
        self.assertEqual(self.send('Nefes alamıyorum')['message']['status'],'emergency')

    def test_new_chest_feature_keeps_emergency_priority_after_stop(self):
        self.send('Başım ağrıyor.')
        self.send('Bitir')
        result=self.send('Göğsümde keskin bir ağrı var ve nefesim daralıyor.')
        self.assertEqual(result['message']['status'],'emergency')
        self.assertEqual(result['message']['candidates'],[])
        self.assertIn('112',result['message']['text'])

    def test_nhs_sources_resolve_for_new_names_without_changing_content(self):
        from importlib import import_module
        module=import_module((__package__+'.medical_information') if __package__ else 'medical_information')
        for predicted in ['flu','migraine','asthma','common cold','tension headache','pneumonia']:
            summary,refs=module.description(NHS_KEYS[predicted])
            self.assertTrue(summary)
            self.assertTrue(refs)
        result=self.send('Migren nedir?')
        self.assertTrue(result['message']['sources'])

    def test_model_features_are_literal_and_turkish_phrases_do_not_invent(self):
        cases={
            'Burnum tıkalı ve öksürüyorum.':{'blocked_nose':'var','cough':'var'},
            'Karnımda keskin bir ağrı var.':{'sharp_abdominal_pain':'var'},
            'Alt karnım ağrıyor.':{'lower_abdominal_pain':'var'},
            'Gözlerim kaşınıyor.':{'itchy_eyes':'var'},
            'Dişim ağrıyor.':{'toothache':'var'},
        }
        for text,facts in cases.items():
            with self.subTest(text=text):self.assertEqual(extract(text)['facts'],facts)
        result=self.send('Karnım ağrıyor.')
        self.assertEqual(result['message']['candidates'],[])
        self.assertIn('niteliği',result['message']['text'])

    def test_legacy_evaluate_uses_102_and_only_one_question(self):
        response=self.client.post('/api/evaluate',json={'selected':['headache','nausea']},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json['candidates']),3)
        self.assertEqual(len(response.json['questions']),1)


if __name__=='__main__':unittest.main()
