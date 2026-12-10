"""Merged test module (no test removed or changed).

- test_followup_answers.py: Parametric checks for a question-type layer, independent of disease ranking.
- test_followup_answer_flow.py: Shared answer layer integration and question lifecycle regressions.
"""
import unittest
from health_web.followup_answers import describe, process
from health_web.turkish_nlp import extract
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest


# ----- test_followup_answers.py -----

class TypedAnswerTests(unittest.TestCase):
    def parse(self,text,question):
        spec=describe(question)
        parsed=extract(text,question.get('id') if spec['type']=='binary' else None)
        result=process(text,parsed,spec)
        return result,parsed

    def test_binary_variants_across_symptoms(self):
        for token in ('fever','cough','sore_throat','dizziness','trembling'):
            for reply,value in [('Evet var','var'),('Hayır yok','yok'),('Bilmiyorum','bilmiyorum'),
                                ('Ara sıra oluyor','var'),('Mevcut','var'),('Pek emin değilim','bilmiyorum')]:
                with self.subTest(token=token,reply=reply):
                    result,parsed=self.parse(reply,dict(id=token,text='Var mı?'))
                    self.assertTrue(result['handled'])
                    self.assertEqual(parsed['facts'][token],value)

    def test_answer_and_new_symptom_without_unrelated_confirmation(self):
        result,parsed=self.parse('Evet, ayrıca öksürüyorum.',dict(id='fever',text='Ateş var mı?'))
        self.assertEqual(parsed['facts'],dict(fever='var',cough='var'))
        result,parsed=self.parse('Evet, gözlerim sulanıyor.',dict(id='eye_one_then_other',text='İki gözde mi?'))
        self.assertNotIn('eye_one_then_other',parsed['facts'])
        self.assertEqual(parsed['facts']['watery_eyes'],'var')

    def test_location_and_severity_are_context_for_different_sites(self):
        for key in ('abdominal_pain_location','headache_location'):
            for reply,site in [('Alt kısmı','alt'),('Sağda','sag')]:
                result,parsed=self.parse(reply,dict(context_key=key,text='Nerede?'))
                self.assertEqual(parsed['context'][key],site)
        for key in ('abdominal_severity','headache_severity'):
            for reply,value in [('Hafif','mild'),('Orta şiddetli ağrı var','moderate'),('Çok şiddetli','severe')]:
                result,parsed=self.parse(reply,dict(context_key=key,text='Şiddeti?'))
                self.assertEqual(parsed['context'][key],value)
                if key=='headache_severity':
                    self.assertNotIn('abdominal_severity',parsed['context'])
                    self.assertNotIn('severe_abdominal_pain',parsed['triage'])
            result,parsed=self.parse('Evet var',dict(context_key=key,text='Şiddeti?'))
            self.assertTrue(result['needs_clarification'])
            self.assertNotIn(key,parsed['context'])

    def test_onset_manner_and_time_are_separate_even_with_new_symptoms(self):
        question=dict(context_key='abdominal_onset',text='Ne zaman ve nasıl?')
        for reply,expected in [('Bu sabah aniden başladı, ayrıca öksürüyorum.',
                                dict(abdominal_onset='sudden',abdominal_onset_time='bu sabah')),
                               ('İki saat önce',dict(abdominal_onset_time='iki saat once')),
                               ('Yavaş yavaş',dict(abdominal_onset='gradual'))]:
            result,parsed=self.parse(reply,question)
            for key,value in expected.items():self.assertEqual(parsed['context'][key],value)
            if 'abdominal_onset' not in expected:self.assertNotIn('abdominal_onset',parsed['context'])
        for kind,reply in [('onset_time','aniden'),('onset_mode','bu sabah')]:
            result,parsed=self.parse(reply,dict(context_key='custom',question_type=kind,text='Başlangıç?'))
            self.assertTrue(result['needs_clarification'])

    def test_explanations_never_become_model_features(self):
        result,parsed=self.parse('İş yerindeyken oluyor.',dict(id='trigger_details',question_type='explanation',text='Tarif edin'))
        self.assertEqual(parsed['context']['trigger_details'],'İş yerindeyken oluyor.')
        self.assertNotIn('trigger_details',parsed['facts'])


# ----- test_followup_answer_flow.py -----

class SharedAnswerFlowTests(unittest.TestCase):
    def pending_cough(self):
        chat=new_conversation()
        chat['facts']={'sore_throat':'var'}
        chat['pending']='cough';chat['asked']=['cough'];chat['followup_count']=1
        chat['messages'].append(dict(role='assistant',questions=[dict(id='cough',text='Öksürüyor musunuz?')]))
        return chat

    def test_unknown_active_reply_is_clarified_without_increment(self):
        chat=self.pending_cough()
        # One clarification per question: the first unclear reply is clarified...
        message=respond(chat,'Tam anlatamıyorum',suggest)
        self.assertEqual(message['status'],'clarification')
        self.assertEqual(chat['pending'],'cough')
        self.assertEqual(chat['followup_count'],1)
        self.assertNotIn('cough',chat['facts'])
        self.assertFalse(snapshot(chat)['assessment_complete'])
        # ...the second is recorded as unknown (never "yok") and the next question follows.
        message=respond(chat,'Ne diyeceğimi bilemedim',suggest)
        self.assertNotEqual(message['status'],'clarification')
        self.assertEqual(chat['facts']['cough'],'bilmiyorum')
        self.assertNotEqual(chat['pending'],'cough')
        self.assertNotIn('cough',[q.get('id') for q in message['questions']])
        self.assertEqual(chat['followup_count'],2)
        self.assertFalse(snapshot(chat)['assessment_complete'])

    def test_unanswered_question_does_not_drop_additional_fever(self):
        chat=self.pending_cough()
        message=respond(chat,'Tam anlatamıyorum, ayrıca ateşim çıktı.',suggest)
        self.assertEqual(chat['facts']['fever'],'var')
        self.assertEqual(chat['facts']['sore_throat'],'var')
        self.assertNotIn('cough',chat['facts'])
        self.assertEqual(message['questions'][0]['id'],'cough')
        self.assertEqual(chat['followup_count'],1)

    def test_safety_preempts_unrecognized_answer(self):
        chat=self.pending_cough()
        engine=Mock(side_effect=AssertionError('Emergency must not rank'))
        message=respond(chat,'Tam anlatamıyorum ama göğsüm ağrıyor ve nefesim daralıyor.',engine)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        self.assertFalse(message['questions'])
        self.assertIsNone(snapshot(chat)['active_question_details'])
        engine.assert_not_called()

    def test_context_question_survives_information_interruption(self):
        chat=new_conversation()
        respond(chat,'Karnım ağrıyor ve midem bulanıyor.',suggest)
        respond(chat,'Grip nedir?',suggest)
        self.assertEqual(snapshot(chat)['active_question_type'],'location')
        message=respond(chat,'alt kısmı',suggest)
        self.assertEqual(chat['context']['abdominal_pain_location'],'alt')
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_severity')

    def test_typed_abdominal_reply_also_records_new_cough(self):
        chat=new_conversation()
        for text in ('Karnım ağrıyor ve midem bulanıyor.','alt kısmı','orta şiddette'):
            respond(chat,text,suggest)
        message=respond(chat,'Bu sabah aniden başladı, ayrıca öksürüyorum.',suggest)
        self.assertEqual(chat['context']['abdominal_onset'],'sudden')
        self.assertEqual(chat['context']['abdominal_onset_time'],'bu sabah')
        self.assertEqual(chat['facts']['cough'],'var')
        self.assertEqual(chat['facts']['nausea'],'var')
        self.assertNotEqual(message['status'],'emergency')

    def test_final_clears_shared_active_state(self):
        chat=new_conversation()
        respond(chat,'Karnım ağrıyor ve midem bulanıyor.',suggest)
        message=respond(chat,'bitir',suggest)
        self.assertTrue(message['assessment_complete'])
        self.assertTrue(snapshot(chat)['assessment_complete'])
        self.assertIsNone(snapshot(chat)['active_question_details'])

    def test_explicit_off_topic_is_not_captured_as_measurement(self):
        chat=new_conversation()
        chat['pending']='hypo_glucose'
        chat['messages'].append(dict(role='assistant',questions=[dict(
            id='hypo_glucose',text='Ölçüm bilginiz var mı?')]))
        engine=Mock(side_effect=AssertionError('Off-topic must not rank'))
        message=respond(chat,'Python kodu yaz',engine)
        self.assertEqual(message['status'],'out_of_scope')
        self.assertNotIn('hypo_glucose',chat['context'])
        engine.assert_not_called()

    def test_api_exposes_additive_question_type_metadata(self):
        from health_web.app import create_app
        client=create_app().test_client()
        csrf=client.get('/api/bootstrap').json['csrf_token']
        response=client.post('/api/chat',json=dict(message='Karnım ağrıyor ve midem bulanıyor.'),
                             headers={'X-CSRF-Token':csrf})
        self.assertEqual(response.status_code,200)
        chat=response.json['chat']
        self.assertEqual(chat['active_question_type'],'location')
        self.assertEqual(chat['active_question_details']['key'],'abdominal_pain_location')
        self.assertFalse(chat['assessment_complete'])


if __name__=='__main__':unittest.main()
