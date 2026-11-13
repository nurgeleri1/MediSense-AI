"""API/flow tests. Never train models or change protected source folders."""
from pathlib import Path
import hashlib
import json
import unittest
from unittest.mock import Mock
try:
    from .app import create_app, catalog, ROOT
    from .labels import LABELS
except ImportError:
    from app import create_app, catalog, ROOT
    from labels import LABELS


def result(status='need_more_information', questions=None, candidates=None):
    return {'status':status, 'message':'Test değerlendirmesi',
            'questions': questions or [], 'candidates':candidates or []}


def question(token):
    return {'symptom':token,'text':LABELS[token]+' var mı?', 'answers':['var','yok','bilmiyorum']}


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hashes = {p:hashlib.sha256(p.read_bytes()).hexdigest()
                      for folder in ('prototype_ml','data') for p in (ROOT/folder).rglob('*') if p.is_file()}

    @classmethod
    def tearDownClass(cls):
        after = {p:hashlib.sha256(p.read_bytes()).hexdigest()
                 for folder in ('prototype_ml','data') for p in (ROOT/folder).rglob('*') if p.is_file()}
        if cls.hashes != after:
            raise AssertionError('Korunan klasörler değişti veya dosya eklendi.')

    def setUp(self):
        self.engine = Mock(return_value=result(questions=[question('nausea')]))
        self.app = create_app(self.engine)
        self.app.testing = True
        self.client = self.app.test_client()
        data = self.client.get('/api/bootstrap').get_json()
        self.csrf = data['csrf_token']

    def post(self, selected=None, answers=None):
        return self.client.post('/api/evaluate',json={'selected':selected or [],'answers':answers or {}},
                                headers={'X-CSRF-Token':self.csrf})

    def test_home_and_local_assets(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code,200)
        self.assertIn('MediSense AI',response.text)
        self.assertIn('lang="tr"',response.text)
        for asset in ('style.css','app.js','favicon.svg'):
            with self.client.get('/static/'+asset) as asset_response:
                self.assertEqual(asset_response.status_code,200)
        self.assertIn("script-src 'self'",response.headers['Content-Security-Policy'])

    def test_catalog_translation_completeness(self):
        items = self.client.get('/api/bootstrap').get_json()['symptoms']
        self.assertGreater(len(items),200)
        self.assertTrue(all(s['label'] for s in items))
        self.assertIn('sudden_face_droop',{s['id'] for s in items})
        self.assertNotIn('scurring',{s['id'] for s in items})

    def test_forces_existing_logistic_model(self):
        self.post(['headache'])
        self.engine.assert_called_once_with(['headache'],negative=[],uncertain=[],model_name='logistic_regression')

    def test_answers_persist_and_are_not_reasked(self):
        self.post(['headache'])
        data = self.post(['headache'],{'nausea':'yok'}).get_json()
        self.assertEqual(data['questions'],[])
        self.assertIn('nausea',self.engine.call_args.kwargs['negative'])
        self.post(['headache'])
        self.assertIn('nausea',self.engine.call_args.kwargs['negative'])

    def test_unknown_is_not_negative(self):
        self.post(['headache'])
        data = self.post(['headache'],{'nausea':'bilmiyorum'}).get_json()
        self.assertEqual(data['questions'],[])
        self.assertEqual(self.engine.call_args.kwargs['negative'],[])
        self.assertEqual(self.engine.call_args.kwargs['uncertain'],['nausea'])

    def test_positive_answers_added_to_existing_selection(self):
        self.post(['headache'])
        self.post(['headache'],{'nausea':'var'})
        self.assertEqual(self.engine.call_args.args[0],['headache','nausea'])

    def test_safety_uncertainty_blocks_completion_without_reasking(self):
        self.engine.return_value = result('safety_clarification',[question('severe_difficulty_breathing')])
        self.post(['breathlessness'])
        data = self.post(['breathlessness'],{'severe_difficulty_breathing':'bilmiyorum'}).get_json()
        self.assertFalse(data['complete'])
        self.assertTrue(data['safety_pending'])
        self.assertEqual(data['candidates'],[])
        self.assertEqual(data['questions'],[])
        self.assertEqual(data['safety_unresolved'][0]['id'],'severe_difficulty_breathing')

    def test_emergency_never_shows_candidates(self):
        self.engine.return_value = result('emergency',candidates=[{'disease':'Heart attack'}])
        data = self.post(['chest_pain']).get_json()
        self.assertEqual(data['status'],'emergency')
        self.assertEqual(data['candidates'],[])
        self.assertFalse(data['complete'])

    def test_candidate_cap_and_no_model_percentages(self):
        candidate = {'disease':'Tension-type headache','display_name':'Gerilim tipi baş ağrısı',
                     'matched_symptoms':['headache','neck_tension'],'compatibility':.95,'explanation':'source text'}
        self.engine.return_value = result('possible_conditions',candidates=[candidate]*5)
        data = self.post(['headache','neck_tension']).get_json()
        self.assertEqual(len(data['candidates']),3)
        self.assertNotIn('compatibility',data['candidates'][0])
        self.assertNotIn('probability',data['candidates'][0])
        self.assertEqual(data['candidates'][0]['matched_symptoms'][0]['label'],'Baş ağrısı')

    def test_rejects_invented_question_answers(self):
        self.assertEqual(self.post(['headache'],{'cough':'var'}).status_code,400)

    def test_rejects_unknown_symptom_and_bad_schema(self):
        self.assertEqual(self.post(['imaginary']).status_code,400)
        self.assertEqual(self.client.post('/api/evaluate',json={'selected':'headache'},headers={'X-CSRF-Token':self.csrf}).status_code,400)
        self.assertEqual(self.client.post('/api/evaluate',json=[],headers={'X-CSRF-Token':self.csrf}).status_code,400)
        self.assertEqual(self.post(['headache'],{'nausea':'maybe'}).status_code,400)

    def test_csrf_and_origin(self):
        self.assertEqual(self.client.post('/api/evaluate',json={}).status_code,403)
        response = self.client.post('/api/evaluate',json={},headers={'X-CSRF-Token':self.csrf,'Origin':'https://foreign.invalid'})
        self.assertEqual(response.status_code,403)

    def test_sessions_isolated_and_reset(self):
        self.post(['headache'])
        other = self.app.test_client()
        self.assertEqual(other.get('/api/bootstrap').get_json()['state']['selected'],[])
        self.assertEqual(self.client.delete('/api/session',headers={'X-CSRF-Token':self.csrf}).status_code,200)
        self.assertEqual(self.client.get('/api/bootstrap').get_json()['state']['answers'],{})

    def test_refresh_restores_answers(self):
        self.post(['headache'])
        self.post(['headache'],{'nausea':'yok'})
        data = self.client.get('/api/bootstrap').get_json()
        self.assertEqual(data['state']['answers'],{'nausea':'yok'})

    def test_update_previous_answer(self):
        self.post(['headache'])
        self.post(['headache'],{'nausea':'yok'})
        self.post(['headache'],{'nausea':'var'})
        self.assertEqual(self.engine.call_args.args[0],['headache','nausea'])
        self.assertEqual(self.engine.call_args.kwargs['negative'],[])

    def test_free_text_question_is_guidance_not_fake_model_input(self):
        self.engine.return_value=result(questions=[{'symptom':None,'text':'Süresi nedir?','answers':['serbest metin']}])
        data=self.post([]).get_json()
        self.assertEqual(data['questions'],[])
        self.assertTrue(data['guidance'])

    def test_model_failure_has_actionable_error(self):
        self.engine.side_effect=OSError('missing artifact')
        with self.assertLogs(self.app.logger,level='ERROR'):
            response=self.post(['headache','neck_tension'])
        self.assertEqual(response.status_code,503)
        self.assertIn('112',response.get_json()['error'])

    def test_real_model_and_safety_progression(self):
        client=create_app().test_client()
        token=client.get('/api/bootstrap').get_json()['csrf_token']
        def evaluate(selected,answers=None):
            response=client.post('/api/evaluate',json={'selected':selected,'answers':answers or {}},headers={'X-CSRF-Token':token})
            self.assertEqual(response.status_code,200)
            return response.get_json()
        single=evaluate(['headache'])
        self.assertEqual(single['status'],'possible_conditions')
        self.assertEqual(len(single['candidates']),3)
        actual=evaluate(['headache','neck_tension'])
        self.assertEqual(actual['status'],'possible_conditions')
        self.assertTrue(all(c['disease'] for c in actual['candidates']))
        self.assertFalse(actual['clinical_probability'])
        safety=evaluate(['chest_pain'])
        self.assertEqual(safety['status'],'safety_clarification')
        answers={q['id']:'bilmiyorum' for q in safety['questions']}
        unresolved=evaluate(['chest_pain'],answers)
        self.assertTrue(unresolved['safety_pending'])
        self.assertFalse(unresolved['complete'])
        self.assertEqual(unresolved['questions'],[])
        cleared=evaluate(['chest_pain'],{k:'yok' for k in answers})
        self.assertEqual(cleared['status'],'need_more_information')
        emergency=evaluate(['chest_pain'],{next(iter(answers)):'var'})
        self.assertEqual(emergency['status'],'emergency')
        self.assertIn('112',emergency['message'])
        self.assertEqual(emergency['candidates'],[])


if __name__=='__main__':
    unittest.main()
