"""Routing regressions with explicit assertions about model isolation."""
import unittest
from unittest.mock import Mock
try:
    from .conversation import new_conversation, respond
    from .health_scope import REFUSAL
    from .app import existing_assistant
    from .app import create_app
except ImportError:
    from conversation import new_conversation, respond
    from health_scope import REFUSAL
    from app import existing_assistant
    from app import create_app


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.chat=new_conversation()
        self.engine=Mock(return_value={'status':'need_more_information','candidates':[],'questions':[]})

    def send(self,text):
        return respond(self.chat,text,self.engine,existing_assistant().EMERGENCY)

    def test_outside_health_never_runs_model(self):
        for text in ['Python kodu yaz','Türkiye başkenti neresi?','Bugün hava durumu nasıl?',
                     'Bana şiir yaz','2 + 2 kaç eder?','Futbol maçı ne zaman?']:
            with self.subTest(text=text):
                self.assertEqual(self.send(text)['text'],REFUSAL)
        self.engine.assert_not_called()
        self.assertEqual(self.chat['facts'],{})

    def test_http_routing_keeps_response_contract_and_does_not_call_model(self):
        client=create_app(self.engine).test_client()
        token=client.get('/api/bootstrap').json['csrf_token']
        for text,status in [('Python kodu yaz','out_of_scope'),('Migren nedir?','information'),
                            ('Sağlıklı beslenme nasıl olmalı?','health_information')]:
            response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':token})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json['message']['status'],status)
            self.assertEqual(response.json['chat']['observations'],[])
        self.engine.assert_not_called()

    def test_off_topic_after_symptoms_preserves_context_without_model_call(self):
        self.send('Başım ağrıyor')
        before=dict(self.chat['facts'])
        self.engine.reset_mock()
        self.assertEqual(self.send('Bitcoin fiyatı nedir?')['text'],REFUSAL)
        self.engine.assert_not_called()
        self.assertEqual(self.chat['facts'],before)

    def test_direct_information_is_sourced_and_not_a_prediction(self):
        for text in ['Migren nedir?','Grip olunca ne yapmalıyım?','Sinüzit nasıl geçer?']:
            with self.subTest(text=text):
                message=self.send(text)
                self.assertEqual(message['status'],'information')
                self.assertTrue(message['sources'])
                self.assertIn('Neler yapabilirsiniz?',message['text'])
                self.assertIn('Ne zaman doktora başvurmalı?',message['text'])
                self.assertIn('sizde bu hastalık olduğunu göstermez',message['text'])
                self.assertEqual(message['candidates'],[])
        self.engine.assert_not_called()
        self.assertEqual(self.chat['facts'],{})

    def test_general_health_and_unknown_condition_do_not_guess(self):
        for text in ['Sağlıklı beslenme nasıl olmalı?','Aşılar güvenli mi?',
                     'Uyku düzeni neden önemli?','Diyabet nedir?','Gebelikte egzersiz yapılır mı?',
                     'Ruh sağlığımı nasıl korurum?','Su içmek neden önemli?', 'Sigara sağlığı nasıl etkiler?']:
            with self.subTest(text=text):
                message=self.send(text)
                self.assertNotEqual(message['text'],REFUSAL)
                self.assertIn('bilgi uydurmayacağım',message['text'])
        self.engine.assert_not_called()

    def test_symptoms_use_lr_and_limit_candidates(self):
        self.engine.return_value={'status':'possible_conditions','questions':[],
            'candidates':[dict(disease=name,display_name=name,matched_symptoms=['headache'])
                          for name in ['Migraine','Influenza','Common Cold','Pneumonia']]}
        message=self.send('Başım ağrıyor')
        self.engine.assert_called_once_with(['headache'],negative=[],uncertain=[],model_name='logistic_regression')
        self.assertEqual(len(message['candidates']),3)

    def test_red_flags_precede_information_even_if_engine_fails(self):
        self.engine.side_effect=OSError('model unavailable')
        for text in ['Nefes alamıyorum. Migren nedir?', 'Aniden konuşamıyorum.',
                     'Yutkunamıyorum.', 'Göğüs ağrım var ve terliyorum.']:
            with self.subTest(text=text):
                self.chat=new_conversation()
                message=self.send(text)
                self.assertEqual(message['status'],'emergency')
                self.assertIn('112',message['text'])
                self.assertEqual(message['candidates'],[])
        self.engine.assert_not_called()


if __name__=='__main__':
    unittest.main()
