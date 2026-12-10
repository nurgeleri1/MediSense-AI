"""Merged test module (no test removed or changed).

- test_health_scope.py: Routing regressions with explicit assertions about model isolation.
- test_closing_replies.py: Bare closing replies after a completed assessment vs. short answers to an open question.
- test_scope_sensory_verbs.py: Regression for financial 'hisse' colliding with Turkish sensory verbs.
"""
import unittest
from unittest.mock import Mock, patch
try:
    from .conversation import new_conversation, respond
    from .health_scope import REFUSAL
    from .app import existing_assistant
    from .app import create_app
    from .turkish_nlp import extract, fold
    from .health_scope import OFF_TOPIC, route
    from .health_recommendations import recommend
    from .model_102 import load_bundle
except ImportError:
    from conversation import new_conversation, respond
    from health_scope import REFUSAL
    from app import existing_assistant
    from app import create_app
    from turkish_nlp import extract, fold
    from health_scope import OFF_TOPIC, route
    from health_recommendations import recommend
    from model_102 import load_bundle
from health_web.conversation import snapshot
from health_web.health_scope import CLOSING_REPLY
from health_web.model_102 import suggest


# ----- test_health_scope.py -----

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


# ----- test_closing_replies.py -----

# "Evet" to the muscle-pain question gives four reported symptoms; the assessment
# completes on that turn and leaves no open question (see test_followup_transport).
FIRST = 'Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.'
ABDOMINAL = 'Karnım ağrıyor ve midem bulanıyor.'


def completed_chat():
    chat = new_conversation()
    respond(chat, FIRST, suggest)
    assert chat['pending'] == 'fever_red_flags', chat['pending']  # grouped fever red flags first (step C)
    respond(chat, 'Hayır', suggest)
    assert chat['pending'] == 'muscle_pain', chat['pending']
    message = respond(chat, 'Evet', suggest)
    assert message['assessment_complete'] and chat['pending'] is None, message['text'][:200]
    return chat


class ClosingAfterCompletedAssessmentTests(unittest.TestCase):
    def test_bare_closing_replies_get_the_closing_message(self):
        for text in ('hayır', 'Yok', 'Teşekkürler', 'Hayır, teşekkürler.', 'Başka yok'):
            with self.subTest(text=text):
                chat = completed_chat()
                facts = dict(chat['facts'])
                message = respond(chat, text, suggest)
                self.assertEqual(message['text'], CLOSING_REPLY)
                self.assertEqual(message['status'], 'possible_conditions')
                self.assertNotEqual(message['status'], 'clarification')
                self.assertEqual(message['questions'], [])
                # Nothing is re-evaluated or recorded; the completed result stands.
                self.assertEqual(chat['facts'], facts)
                self.assertTrue(snapshot(chat)['assessment_complete'])
                self.assertNotIn('ilişkilendireceğimi anlayamadım', message['text'])
                self.assertNotIn('Merhaba', message['text'])

    def test_reply_with_a_symptom_is_processed_not_closed(self):
        chat = completed_chat()
        text = 'hayır ama ateşim yükseldi'
        message = respond(chat, text, suggest)
        self.assertNotEqual(message['text'], CLOSING_REPLY)
        self.assertNotEqual(message['status'], 'clarification')
        self.assertEqual(message['status'], 'possible_conditions')
        self.assertEqual(chat['facts']['fever'], 'var')
        # The new message was taken as evidence for the reported symptom.
        self.assertEqual(chat['evidence']['fever']['text'], text)

    def test_closing_word_before_completion_still_answers_the_open_question(self):
        chat = new_conversation()
        respond(chat, FIRST, suggest)
        respond(chat, 'Hayır', suggest)  # grouped fever red-flag question first (step C)
        self.assertEqual(chat['pending'], 'muscle_pain')
        message = respond(chat, 'Hayır', suggest)
        self.assertNotEqual(message['text'], CLOSING_REPLY)
        self.assertEqual(chat['facts']['muscle_pain'], 'yok')


class ShortAnswersToOpenQuestionTests(unittest.TestCase):
    def severity_question(self):
        chat = new_conversation()
        respond(chat, ABDOMINAL, suggest)
        message = respond(chat, 'alt kısmı', suggest)
        self.assertEqual(message['questions'][0]['context_key'], 'abdominal_severity')
        return chat

    def test_orta_and_hafif_still_answer_the_severity_question(self):
        for reply, level in (('Orta', 'moderate'), ('Hafif', 'mild')):
            with self.subTest(reply=reply):
                chat = self.severity_question()
                message = respond(chat, reply, suggest)
                self.assertEqual(chat['context']['abdominal_severity'], level)
                self.assertNotEqual(message['text'], CLOSING_REPLY)
                self.assertNotIn('ilişkilendireceğimi anlayamadım', message['text'])


# ----- test_scope_sensory_verbs.py -----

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
