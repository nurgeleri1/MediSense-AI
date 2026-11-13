"""Shared answer layer integration and question lifecycle regressions."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest


class SharedAnswerFlowTests(unittest.TestCase):
    def pending_cough(self):
        chat=new_conversation()
        chat['facts']={'sore_throat':'var'}
        chat['pending']='cough';chat['asked']=['cough'];chat['followup_count']=1
        chat['messages'].append(dict(role='assistant',questions=[dict(id='cough',text='Öksürüyor musunuz?')]))
        return chat

    def test_unknown_active_reply_is_clarified_without_increment(self):
        chat=self.pending_cough()
        for reply in ('Tam anlatamıyorum','Ne diyeceğimi bilemedim','Garip bir şey'):
            message=respond(chat,reply,suggest)
            self.assertEqual(message['status'],'clarification')
            self.assertEqual(chat['pending'],'cough')
            self.assertEqual(chat['followup_count'],1)
            self.assertNotIn('cough',chat['facts'])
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
