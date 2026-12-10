"""Turkish extraction and multi-turn regression tests; no model training."""
import hashlib
import unittest
from unittest.mock import Mock
try:
    from .app import create_app, ROOT, existing_assistant
    from .turkish_nlp import extract
    from .labels import LABELS
except ImportError:
    from app import create_app, ROOT, existing_assistant
    from turkish_nlp import extract
    from labels import LABELS


def reply(status='need_more_information',tokens=(),candidates=None):
    return {'status':status,'message':'Mevcut model yanıtı',
            'candidates':candidates or [],'questions':[{'symptom':s,'text':LABELS[s]+' var mı?'} for s in tokens]}


class TurkishExtractionTests(unittest.TestCase):
    def test_user_example(self):
        self.assertEqual(extract('Üç gündür başım ağrıyor, öksürüyorum ve halsizim.')['facts'],
                         {'headache':'var','cough':'var','fatigue':'var'})

    def test_negation_cases(self):
        cases=[('Ateşim yok ama öksürüyorum.',{'fever':'yok','cough':'var'}),
               ('Ateş ve öksürük yok.',{'fever':'yok','cough':'yok'}),
               ('Öksürmüyorum.',{'cough':'yok'}),
               ('Halsizim. Ateşim yok.',{'fatigue':'var','fever':'yok'}),
               ('Çarpıntım var ve titriyorum. Ateşim yok.',{'palpitations':'var','trembling':'var','fever':'yok'}),
               ('Öksürüyorum ve ateşim yok.',{'cough':'var','fever':'yok'}),
               ('Başım ağrımıyor.',{'headache':'yok'})]
        for text,expected in cases:
            with self.subTest(text=text): self.assertEqual(extract(text)['facts'],expected)

    def test_uncertainty(self):
        for text in ('Galiba ateşim var.','Ateşim var mı bilmiyorum.','Ateşim yok değil.'):
            self.assertEqual(extract(text)['facts'],{'fever':'bilmiyorum'})

    def test_specific_tokens_not_merged(self):
        self.assertEqual(extract('Yüksek ateşim yok.')['facts'],{'high_fever':'yok'})
        self.assertEqual(extract('Ciddi nefes darlığım yok.')['facts'],{'severe_difficulty_breathing':'yok'})

    def test_short_answer_requires_context(self):
        self.assertEqual(extract('Bilmiyorum')['facts'],{})
        self.assertEqual(extract('Bilmiyorum','nausea')['facts'],{'nausea':'bilmiyorum'})
        self.assertEqual(extract('Hayır','nausea')['facts'],{'nausea':'yok'})
        self.assertEqual(extract('Evet','nausea')['facts'],{'nausea':'var'})
        self.assertEqual(extract('Bilmiyorum, ayrıca öksürüyorum.','nausea')['facts'],{'nausea':'bilmiyorum','cough':'var'})

    def test_do_not_invent(self):
        for text in ('İçimde garip bir pırpır var.','Panik atak mı geçiriyorum?',
                     'Annemin başı ağrıyor.','Ateş nedir?','Ateşim vardı.','Öksürük ilacı hakkında bilgi ver.'):
            with self.subTest(text=text): self.assertEqual(extract(text)['facts'],{})

    def test_correction_and_latest_mention(self):
        self.assertEqual(extract('Baş ağrım var. Hayır, yanlış söyledim, baş ağrım yok.')['facts'],{'headache':'yok'})

    def test_safety_phrases(self):
        for text,token in [('Nefes alamıyorum.','severe_difficulty_breathing'),
                ('Kolum aniden güçsüzleşti.','sudden_one_sided_weakness'),
                ('Yüzüm birden kaydı.','sudden_face_droop'),
                ('Aniden konuşamıyorum.','sudden_speech_difficulty')]:
            with self.subTest(text=text): self.assertEqual(extract(text)['facts'],{token:'var'})


class ChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in ('prototype_ml','data') for p in (ROOT/d).rglob('*') if p.is_file()}

    @classmethod
    def tearDownClass(cls):
        actual={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in ('prototype_ml','data') for p in (ROOT/d).rglob('*') if p.is_file()}
        if actual!=cls.hashes: raise AssertionError('Korunan dosyalar değişti.')

    def setUp(self):
        self.engine=Mock(return_value=reply(tokens=['nausea','sweating','runny_nose']))
        self.app=create_app(self.engine); self.app.testing=True
        self.client=self.app.test_client(); self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        response=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200,response.get_json())
        return response.get_json()

    def test_aggregated_facts_not_transcript(self):
        self.send('Başım ağrıyor. Ateşim yok.')
        self.send('Bilmiyorum')
        self.send('Ayrıca öksürüyorum.')
        self.engine.assert_called_with(['cough','headache'],negative=['fever'],uncertain=['nausea'],model_name='logistic_regression')

    def test_more_than_two_rounds_and_no_repeated_questions(self):
        ids=[]
        for text in ['Başım ağrıyor.','Yok','Bilmiyorum','Var','Yeni bir şey söyleyemiyorum.','Başka ne olabilir?']:
            data=self.send(text)
            self.assertLessEqual(len(data['message']['questions']),1)
            ids.extend(q['id'] for q in data['message']['questions'] if q['id'])
        self.assertEqual(len(ids),len(set(ids)))
        # A clarification without new symptom evidence bypasses the model.
        self.assertEqual(self.engine.call_count,5)
        self.assertEqual(len(data['chat']['messages']),13)
        self.assertIn('headache',self.engine.call_args.args[0])

    def test_correction_replaces_not_duplicates(self):
        self.send('Başım ağrıyor.')
        self.send('Yanlış söyledim, baş ağrım yok.')
        self.assertEqual(self.engine.call_args.args[0],[])
        self.assertEqual(self.engine.call_args.kwargs['negative'],['headache'])

    def test_low_compatibility_does_not_end_chat(self):
        self.engine.return_value=reply('low_compatibility',tokens=['nausea','sweating'])
        a=self.send('Başım ağrıyor ve öksürüyorum.')
        self.send('Yok'); b=self.send('Bilmiyorum')
        self.assertEqual(b['message']['candidates'],[])
        self.assertIn('önemsiz',b['message']['text'])
        self.engine.return_value=reply(tokens=['runny_nose'])
        self.send('Ateşim var.')
        self.assertEqual(self.engine.call_args.args[0],['cough','fever','headache'])
        self.assertEqual(self.engine.call_args.kwargs['negative'],['nausea'])
        self.assertEqual(self.engine.call_args.kwargs['uncertain'],['sweating'])

    def test_unknown_expression_asks_clarification_without_fact(self):
        data=self.send('İçimde garip bir pırpır var.')
        self.assertEqual(data['chat']['observations'],[])
        # 2026-12-09: "anlayamadım, biraz açar mısınız" with a question about the body area.
        self.assertIn('anlayamadım',data['message']['text'])

    def test_refresh_and_reset(self):
        data=self.send('Başım ağrıyor.')
        self.assertEqual(self.client.get('/api/bootstrap').json['state']['chat'],data['chat'])
        self.client.delete('/api/session',headers={'X-CSRF-Token':self.csrf})
        restored=self.client.get('/api/bootstrap').json['state']['chat']
        self.assertEqual(restored['observations'],[])
        self.assertEqual(len(restored['messages']),1)

    def test_failed_inference_does_not_mutate_conversation(self):
        before=self.client.get('/api/bootstrap').json['state']['chat']
        self.engine.side_effect=OSError('model unavailable')
        with self.assertLogs(self.app.logger,level='ERROR'):
            response=self.client.post('/api/chat',json={'message':'Başım ağrıyor'},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,503)
        self.assertEqual(before,self.client.get('/api/bootstrap').json['state']['chat'])

    def test_api_validation_and_csrf(self):
        self.assertEqual(self.client.post('/api/chat',json={'message':'test'}).status_code,403)
        for body in ({'message':''},{'message':'a'*2001},{'message':[]},[]):
            self.assertEqual(self.client.post('/api/chat',json=body,headers={'X-CSRF-Token':self.csrf}).status_code,400)

    def test_legacy_answer_only_request_does_not_erase_positive_selection(self):
        headers={'X-CSRF-Token':self.csrf}
        self.client.post('/api/evaluate',json={'selected':['headache']},headers=headers)
        response=self.client.post('/api/evaluate',json={'answers':{'nausea':'yok'}},headers=headers)
        self.assertEqual(response.status_code,200)
        self.engine.assert_called_with(['headache'],negative=['nausea'],uncertain=[],model_name='logistic_regression')

    def test_model_candidates_only_and_recall(self):
        c={'disease':'Tension-type headache','display_name':'Gerilim tipi baş ağrısı','matched_symptoms':['headache']}
        self.engine.return_value=reply('possible_conditions',candidates=[c])
        first=self.send('Başım ağrıyor.')
        second=self.send('Başka ne olabilir?')
        self.assertEqual(second['message']['candidates'],[])
        self.assertFalse(second['message']['result_updated'])
        self.assertIn('önceki olasılıklar',second['message']['text'])
        self.assertNotIn('probability',first['message']['candidates'][0])
        self.assertEqual({x['disease'] for x in first['message']['candidates']},{'Tension-type headache'})

    def test_safety_preempts_ordinary_pending(self):
        self.send('Başım ağrıyor.')
        self.engine.return_value=reply('safety_clarification',tokens=['severe_difficulty_breathing'])
        data=self.send('Nefes darlığım var.')
        self.assertEqual(data['message']['questions'][0]['id'],'severe_difficulty_breathing')
        self.assertEqual(data['message']['candidates'],[])
        again=self.send('Bilmiyorum')
        self.assertEqual(again['message']['questions'],[])
        self.assertTrue(again['message']['safety_pending'])

    def test_unknown_urgent_flag_cannot_yield_disease_list(self):
        self.engine.return_value=reply('possible_conditions')
        data=self.send('Ciddi nefes darlığım var mı bilmiyorum.')
        self.assertEqual(data['message']['status'],'safety_clarification')
        self.assertEqual(data['message']['candidates'],[])

    def test_real_model_safety_and_low_compatibility_mechanism(self):
        model=existing_assistant().suggest
        base=model(['silver_like_dusting','small_dents_in_nails'],model_name='logistic_regression')
        penalized=model(['silver_like_dusting','small_dents_in_nails'],negative=['skin_rash','skin_peeling'],model_name='logistic_regression')
        self.assertEqual(base['status'],'possible_conditions')
        self.assertEqual(penalized['status'],'low_compatibility')
        c=create_app().test_client(); token=c.get('/api/bootstrap').json['csrf_token']
        def post(text): return c.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':token}).json
        first=post('Göğsüm ağrıyor.')
        self.assertEqual(first['message']['status'],'safety_clarification')
        post('Bilmiyorum')
        post('Yok')
        unknown=post('Yok')
        self.assertEqual(unknown['message']['status'],'safety_clarification')
        urgent=post('Nefes alamıyorum.')
        self.assertEqual(urgent['message']['status'],'emergency')
        self.assertIn('112',urgent['message']['text'])
        self.assertEqual(urgent['message']['candidates'],[])


if __name__=='__main__': unittest.main()
