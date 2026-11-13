"""Regression for financial 'hisse' colliding with Turkish sensory verbs."""
import unittest
from unittest.mock import patch
try:
    from .app import create_app
    from .turkish_nlp import extract, fold
    from .health_scope import OFF_TOPIC, REFUSAL, route
    from .conversation import new_conversation
    from .health_recommendations import recommend
    from .model_102 import load_bundle
except ImportError:
    from app import create_app
    from turkish_nlp import extract, fold
    from health_scope import OFF_TOPIC, REFUSAL, route
    from conversation import new_conversation
    from health_recommendations import recommend
    from model_102 import load_bundle

MESSAGE='Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.'

class SensoryVerbScopeTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
        self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        r=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(r.status_code,200,r.json)
        return r.json

    def test_daily_expressions_are_detected_before_routing(self):
        for text,expected in [('Boğazım ağrıyor',{'sore_throat':'var'}),
                              ('Ateşim var',{'fever':'var'}),
                              ('Kendimi halsiz hissediyorum',{'fatigue':'var'}),
                              (MESSAGE,{'sore_throat':'var','fever':'var','fatigue':'var'})]:
            with self.subTest(text=text):
                parsed=extract(text)
                self.assertEqual(parsed['facts'],expected)
                self.assertEqual(route(text,parsed,new_conversation()),(None,[]))

    def test_sensory_verbs_are_not_stock_terms(self):
        for text in ['hissediyorum','hissetmiyorum','hissediyor','hissetmek','hissedilen']:
            self.assertIsNone(OFF_TOPIC.search(fold(text)),text)
        for text in ['Hisse senedi almalı mıyım?','Hisseler yükselir mi?','Apple hissesi alınır mı?',
                     'Hisseyi ne zaman satayım?','Hisselerimin fiyatı nedir?']:
            self.assertIsNotNone(OFF_TOPIC.search(fold(text)),text)

    def test_reported_message_reaches_recommendations_and_model(self):
        with patch(recommend.__module__.rsplit('.',1)[0]+'.conversation.recommend' if '.' in recommend.__module__
                   else 'conversation.recommend',wraps=recommend) as advice:
            result=self.send(MESSAGE)
        advice.assert_called_once()
        m=result['message']
        self.assertEqual(m['status'],'possible_conditions')
        self.assertTrue(1<=len(m['candidates'])<=3)
        self.assertTrue(m['recommendations']['care']);self.assertTrue(m['recommendations']['doctor'])
        self.assertTrue(m['sources']);self.assertEqual(len(m['questions']),1)
        self.assertNotEqual(m['text'],REFUSAL)

    def test_repeated_identical_message_keeps_facts_and_question_state(self):
        first=self.send(MESSAGE)
        for _ in range(3):
            result=self.send(MESSAGE)
            self.assertEqual(result['chat']['observations'],first['chat']['observations'])
            self.assertEqual(result['chat']['active_question'],first['chat']['active_question'])
            self.assertEqual(result['chat']['followup_count'],first['chat']['followup_count'])
            self.assertEqual(result['message']['status'],'possible_conditions')
            self.assertFalse(result['message']['questions'])
            self.assertTrue(result['message']['recommendations']['care'])

    def test_off_topic_messages_still_refused_without_predicting_or_changing_facts(self):
        before=self.send(MESSAGE)['chat']['observations']
        model,_,_=load_bundle()
        with patch.object(model,'predict_proba',side_effect=AssertionError('No off-topic prediction')):
            for text in ['Hisse senedi almalı mıyım?','Python kodu yaz','Fransanın başkenti neresi?',
                         'Hava durumu nasıl?','Film önerir misin?']:
                with self.subTest(text=text):
                    result=self.send(text)
                    self.assertEqual(result['message']['status'],'out_of_scope')
                    self.assertEqual(result['message']['text'],REFUSAL)
                    self.assertEqual(result['chat']['observations'],before)

    def test_emergency_remains_prioritized_with_sensory_word(self):
        result=self.send('Göğsüm ağrıyor, nefesim daralıyor, kendimi kötü hissediyorum.')['message']
        self.assertEqual(result['status'],'emergency')
        self.assertEqual(result['candidates'],[]);self.assertIn('112',result['text'])
        self.assertFalse(result['recommendations']['care'])

if __name__=='__main__':unittest.main()
