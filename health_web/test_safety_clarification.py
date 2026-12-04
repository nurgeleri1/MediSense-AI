"""Merged test module (no test removed or changed).

- test_confirmed_danger.py: Explicit safety clarification answers must preempt ordinary assessment.
- test_grouped_safety.py: Unspecified positive danger reports cannot become ordinary assessments.
"""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest
from health_web.conversation import new_conversation,respond,snapshot
from health_web.followup_answers import process,describe
from health_web.turkish_nlp import extract


# ----- test_confirmed_danger.py -----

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


# ----- test_grouped_safety.py -----

class GroupedSafetyTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        for text in ('Karnım ağrıyor ve midem bulanıyor.','alt kısmı','orta','aniden'):
            message=respond(chat,text,suggest)
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_red_flags')
        self.assertTrue(message['questions'][0]['safety'])
        return chat,message

    def test_complete_positive_positive_unknown_conversation(self):
        chat,_=self.start()
        count=chat['followup_count']
        first=respond(chat,'evet var',suggest)
        self.assertEqual(first['status'],'safety_clarification')
        self.assertEqual(first['questions'][0]['context_key'],'abdominal_red_flags_detail')
        self.assertEqual(first['questions'][0]['answer_type'],'text')
        self.assertIn('Hangisini',first['questions'][0]['text'])
        for reply in ('evet var','bilmiyorum'):
            message=respond(chat,reply,suggest)
            self.assertEqual(message['status'],'urgent_assessment')
            self.assertFalse(message['assessment_complete'])
            self.assertFalse(message['questions'])
            self.assertFalse(message['candidates'])
            self.assertTrue(chat['context']['abdominal_red_flags_possible_positive'])
            self.assertEqual(chat['context']['abdominal_red_flags'],'var')
            self.assertEqual(chat['followup_count'],count)
            self.assertEqual(chat['facts']['nausea'],'var')
            self.assertFalse(snapshot(chat)['assessment_complete'])
        self.assertFalse(any(chat['facts'].get(t)=='var' for t in
                             ('loss_of_consciousness','vomiting_blood','severe_difficulty_breathing')))

    def test_positive_then_confirmed_breathing_emergency_preempts_model(self):
        chat,_=self.start()
        respond(chat,'evet var',suggest)
        engine=Mock(side_effect=AssertionError('Confirmed emergency must not rank'))
        message=respond(chat,'nefes alamıyorum',engine)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        engine.assert_not_called()

    def test_positive_unknown_and_stop_never_produce_disease_final(self):
        chat,_=self.start()
        respond(chat,'evet var',suggest)
        for reply in ('bilmiyorum','bitir','bilmiyorum'):
            message=respond(chat,reply,suggest)
            self.assertEqual(message['status'],'urgent_assessment')
            self.assertFalse(message['assessment_complete'])
            self.assertTrue(chat['context']['abdominal_red_flags_possible_positive'])
            self.assertIn('gecikmeden',message['text'])

    def test_initial_no_is_not_a_positive_report(self):
        chat,_=self.start()
        message=respond(chat,'hayır yok',suggest)
        self.assertEqual(chat['context']['abdominal_red_flags'],'yok')
        self.assertFalse(chat['context'].get('abdominal_red_flags_possible_positive',False))
        self.assertNotEqual(message['status'],'urgent_assessment')
        self.assertTrue(message['assessment_complete'])

    def test_short_severity_is_contextual_and_not_a_binary_guess(self):
        for key in ('abdominal_severity','headache_severity'):
            for reply,value in [('orta','moderate'),('hafif','mild'),('şiddetli','severe')]:
                with self.subTest(key=key,reply=reply):
                    parsed=extract(reply)
                    result=process(reply,parsed,describe(dict(context_key=key,text='Şiddeti?')))
                    self.assertTrue(result['handled'])
                    self.assertEqual(parsed['context'][key],value)
                    if key=='headache_severity':self.assertNotIn('severe_abdominal_pain',parsed['triage'])
        chat=new_conversation()
        respond(chat,'Karnım ağrıyor ve midem bulanıyor.',suggest)
        respond(chat,'alt kısmı',suggest)
        message=respond(chat,'şiddetli',suggest)
        self.assertEqual(message['status'],'emergency')

    def test_safety_questions_remain_available_at_normal_limit(self):
        chat=new_conversation()
        for text in ('Karnım ağrıyor ve midem bulanıyor.','alt kısmı','orta'):
            respond(chat,text,suggest)
        chat['followup_count']=5
        message=respond(chat,'aniden',suggest)
        self.assertTrue(message['questions'][0]['safety'])
        self.assertFalse(message['assessment_complete'])
        respond(chat,'evet var',suggest)
        self.assertEqual(chat['followup_count'],5)

    def test_routine_abdominal_explanation_is_not_repeated_each_turn(self):
        chat,_=self.start()
        text='\n'.join(m.get('text','') for m in chat['messages'] if m['role']=='assistant')
        self.assertEqual(text.count('Karın ağrısının nedenini bu bilgilerle netleştiremiyorum.'),1)


if __name__=='__main__':unittest.main()
