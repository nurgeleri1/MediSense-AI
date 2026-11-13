"""Active onset answers: manner, relative time, scope and safety."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest


class AbdominalOnsetTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        respond(chat,'Karnım ağrıyor ve midem bulanıyor.',suggest)
        respond(chat,'alt kısmı',suggest)
        message=respond(chat,'orta şiddette',suggest)
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_onset')
        return chat

    def test_complete_user_conversation(self):
        chat=self.start()
        message=respond(chat,'aniden',suggest)
        self.assertNotIn(message['status'],('out_of_scope','emergency'))
        self.assertEqual(chat['context']['abdominal_onset'],'sudden')
        self.assertNotIn('abdominal_onset_time',chat['context'])
        self.assertEqual(chat['context']['abdominal_pain_location'],'alt')
        self.assertEqual(chat['context']['abdominal_severity'],'moderate')
        self.assertEqual(chat['facts']['nausea'],'var')
        self.assertEqual(chat['facts']['abdominal_pain'],'var')
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_red_flags')
        self.assertIn('Ani başlangıcı',message['questions'][0]['text'])
        self.assertLessEqual(chat['followup_count'],5)

    def test_manner_variants_never_fabricate_time(self):
        for reply,value in [('aniden','sudden'),('birden','sudden'),('bir anda','sudden'),
                            ('yavaş yavaş','gradual'),('giderek','progressive')]:
            with self.subTest(reply=reply):
                chat=self.start()
                message=respond(chat,reply,suggest)
                self.assertEqual(chat['context']['abdominal_onset'],value)
                self.assertNotIn('abdominal_onset_time',chat['context'])
                self.assertNotIn(message['status'],('out_of_scope','emergency'))

    def test_time_variants_never_fabricate_manner_or_model_input(self):
        for reply,value in [('dünden beri','dunden beri'),('bu sabah','bu sabah'),
                            ('iki saat önce','iki saat once')]:
            with self.subTest(reply=reply):
                chat=self.start()
                engine=Mock(wraps=suggest)
                message=respond(chat,reply,engine)
                self.assertEqual(chat['context']['abdominal_onset_time'],value)
                self.assertNotIn('abdominal_onset',chat['context'])
                self.assertNotIn(message['status'],('out_of_scope','emergency'))
                self.assertFalse(any(t.startswith('abdominal_onset') for t in engine.call_args.args[0]))

    def test_combined_reply_stores_two_distinct_fields(self):
        chat=self.start()
        respond(chat,'Bu sabah aniden başladı',suggest)
        self.assertEqual(chat['context']['abdominal_onset'],'sudden')
        self.assertEqual(chat['context']['abdominal_onset_time'],'bu sabah')

    def test_binding_requires_active_onset_and_preserves_off_topic_filter(self):
        chat=new_conversation()
        respond(chat,'aniden',suggest)
        self.assertNotIn('abdominal_onset',chat['context'])
        chat=self.start()
        message=respond(chat,'Python kodu yaz',suggest)
        self.assertEqual(message['status'],'out_of_scope')
        self.assertNotIn('abdominal_onset',chat['context'])

    def test_ambiguous_reply_clarifies_without_counting_or_guessing(self):
        chat=self.start()
        count=chat['followup_count']
        for reply in ('evet var','aniden değil','aniden yavaş yavaş'):
            message=respond(chat,reply,suggest)
            self.assertEqual(message['status'],'clarification')
            self.assertEqual(message['questions'][0]['context_key'],'abdominal_onset')
            self.assertEqual(chat['followup_count'],count)
            self.assertNotIn('abdominal_onset',chat['context'])

    def test_sudden_moderate_is_not_112_but_new_danger_preempts_model(self):
        for danger in ('Çok şiddetli ağrı var','Bayıldım.'):
            with self.subTest(danger=danger):
                chat=self.start()
                normal=respond(chat,'bir anda',suggest)
                self.assertNotEqual(normal['status'],'emergency')
                engine=Mock(side_effect=AssertionError('Emergency must precede ranking'))
                message=respond(chat,danger,engine)
                self.assertEqual(message['status'],'emergency')
                self.assertIn('112',message['text'])
                engine.assert_not_called()


if __name__=='__main__':unittest.main()
