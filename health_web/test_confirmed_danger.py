"""Explicit safety clarification answers must preempt ordinary assessment."""
import unittest
from unittest.mock import Mock

from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest


class ConfirmedDangerTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        for text in ('Karın ağrısı ve bulantı','Alt kısmı','Orta','Yavaş yavaş','evet var'):
            message=respond(chat,text,suggest)
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_red_flags_detail')
        self.assertTrue(chat['context']['abdominal_red_flags_possible_positive'])
        self.assertFalse(chat['context'].get('abdominal_red_flags_confirmed'))
        return chat

    def test_named_dangers_confirmed_before_model(self):
        for reply,token in [('kanlı kusma','vomiting_blood'),('bayılma','loss_of_consciousness'),
                            ('nefes alamıyorum','severe_difficulty_breathing')]:
            with self.subTest(reply=reply):
                chat=self.start()
                count=chat['followup_count']
                engine=Mock(side_effect=AssertionError('Emergency must preempt model'))
                message=respond(chat,reply,engine)
                self.assertEqual(message['status'],'emergency')
                self.assertIn('112',message['text'])
                self.assertNotIn('netleşmedi',message['text'])
                self.assertEqual(chat['triage'][token],'var')
                self.assertIn(token,chat['context']['abdominal_red_flags_confirmed'])
                self.assertTrue(chat['context']['abdominal_red_flags_possible_positive'])
                self.assertEqual(chat['facts']['nausea'],'var')
                self.assertEqual(chat['followup_count'],count)
                self.assertFalse(message['questions'])
                self.assertFalse(message['candidates'])
                self.assertFalse(snapshot(chat)['assessment_complete'])
                engine.assert_not_called()

    def test_unknown_preserves_uncertain_positive(self):
        chat=self.start()
        for reply in ('bilmiyorum','evet var','bitir'):
            message=respond(chat,reply,suggest)
            self.assertEqual(message['status'],'urgent_assessment')
            self.assertFalse(message['questions'])
            self.assertFalse(message['assessment_complete'])
            self.assertTrue(chat['context']['abdominal_red_flags_possible_positive'])
            self.assertFalse(chat['context'].get('abdominal_red_flags_confirmed'))

    def test_denial_or_question_is_not_confirmation(self):
        for reply in ('kanlı kusma yok','bayılma yok','kanlı kusma nedir?'):
            with self.subTest(reply=reply):
                chat=self.start()
                message=respond(chat,reply,suggest)
                self.assertNotEqual(message['status'],'emergency')
                self.assertFalse(chat['context'].get('abdominal_red_flags_confirmed'))
                self.assertEqual(message['status'],'urgent_assessment')


if __name__=='__main__':unittest.main()
