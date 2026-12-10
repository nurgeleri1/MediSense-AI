"""Merged test module (no test removed or changed).

- test_abdominal_onset.py: Active onset answers: manner, relative time, scope and safety.
- test_abdominal_replies.py: Active free-text abdominal replies, triage and frontend question contract.
"""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
import json
from pathlib import Path
import shutil
import subprocess
from health_web.conversation import new_conversation, respond, snapshot


# ----- test_abdominal_onset.py -----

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
        # One clarification per question: the first unclear reply is clarified...
        message=respond(chat,'evet var',suggest)
        self.assertEqual(message['status'],'clarification')
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_onset')
        self.assertEqual(chat['followup_count'],count)
        self.assertNotIn('abdominal_onset',chat['context'])
        # ...the second is recorded as unknown (never a guessed onset) and the flow moves on.
        message=respond(chat,'aniden değil',suggest)
        self.assertNotEqual(message['status'],'clarification')
        self.assertEqual(chat['context']['abdominal_onset'],'unknown')
        self.assertNotIn('abdominal_onset_time',chat['context'])
        self.assertNotEqual(message['questions'][0]['context_key'],'abdominal_onset')
        self.assertEqual(chat['followup_count'],count)  # next one is the uncounted safety question
        self.assertNotEqual(chat['triage'].get('severe_abdominal_pain'),'var')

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


# ----- test_abdominal_replies.py -----

FIRST='Karnım ağrıyor ve midem bulanıyor.'


class AbdominalReplyTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        respond(chat,FIRST,suggest)
        return chat

    def test_requested_conversation_preserves_nausea_and_prioritizes_right_lower(self):
        chat=self.start()
        message=respond(chat,'alt kısmı',suggest)
        self.assertEqual(chat['context']['abdominal_pain_location'],'alt')
        self.assertNotIn('right_lower_abdominal_pain',chat['triage'])
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_severity')
        self.assertEqual(message['questions'][0]['answer_type'],'text')
        for text in ('Karnımın alt tarafı ağrıyor, özellikle sağ alt kısmında.',
                     'evet var','orta şiddetli ağrı var'):
            message=respond(chat,text,suggest)
            self.assertEqual(message['status'],'urgent_assessment')
            self.assertIn('gecikmeden',message['text'])
            self.assertFalse(message['candidates'])
            self.assertEqual(chat['facts']['nausea'],'var')
            self.assertFalse(snapshot(chat)['assessment_complete'])
        self.assertEqual(chat['context']['abdominal_severity'],'moderate')

    def test_location_variants_bind_only_to_active_location_question(self):
        cases={'alt kısmı':'alt','üst kısmı':'ust','sağda':'sag','solda':'sol',
               'sağ alt':'sag alt','sol alt':'sol alt','göbek çevresi':'gobek cevresi'}
        for reply,site in cases.items():
            with self.subTest(reply=reply):
                chat=self.start()
                message=respond(chat,reply,suggest)
                self.assertEqual(chat['context']['abdominal_pain_location'],site)
                self.assertNotEqual(message['status'],'out_of_scope')
                self.assertEqual(chat['facts']['nausea'],'var')
                if site=='sag alt':self.assertEqual(message['status'],'urgent_assessment')
        chat=new_conversation()
        respond(chat,'alt kısmı',suggest)
        self.assertNotIn('abdominal_pain_location',chat['context'])

    def test_yes_to_severity_is_clarification_not_an_inferred_value(self):
        chat=self.start()
        respond(chat,'alt kısmı',suggest)
        count=chat['followup_count']
        # One clarification per question: the first "evet var" is clarified...
        message=respond(chat,'evet var',suggest)
        self.assertEqual(message['status'],'clarification')
        self.assertEqual(message['questions'][0]['answer_type'],'text')
        self.assertNotIn('abdominal_severity',chat['context'])
        self.assertNotEqual(chat['triage'].get('severe_abdominal_pain'),'var')
        self.assertEqual(chat['followup_count'],count)
        # ...the second is recorded as unknown: no inferred severity, no emergency.
        message=respond(chat,'evet var',suggest)
        self.assertNotEqual(message['status'],'clarification')
        self.assertEqual(chat['context']['abdominal_severity'],'unknown')
        self.assertNotEqual(chat['triage'].get('severe_abdominal_pain'),'var')
        self.assertNotEqual(message['status'],'emergency')
        # An explicit severity reported later still replaces the unknown value.
        respond(chat,'orta şiddetli ağrı var',suggest)
        self.assertEqual(chat['context']['abdominal_severity'],'moderate')
        self.assertLessEqual(chat['followup_count'],5)

    def test_severity_unknown_and_severe_keep_existing_safety(self):
        chat=self.start()
        respond(chat,'üst kısmı',suggest)
        respond(chat,'Bilmiyorum',suggest)
        self.assertEqual(chat['context']['abdominal_severity'],'unknown')
        chat=self.start()
        respond(chat,'alt kısmı',suggest)
        message=respond(chat,'Çok şiddetli ağrı var',suggest)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])

    def test_specific_quadrant_after_generic_location_in_same_clause(self):
        chat=self.start()
        message=respond(chat,'Karnımın alt tarafı ağrıyor özellikle sağ alt kısmında.',suggest)
        self.assertEqual(message['status'],'urgent_assessment')
        self.assertEqual(chat['context']['abdominal_pain_location'],'sag alt')

    def test_frontend_uses_text_question_metadata_and_preserves_binary_buttons(self):
        node=shutil.which('node')
        if not node:self.skipTest('Node unavailable; frontend expression not executed')
        script=r'''
const fs=require('fs'), vm=require('vm');
const code=fs.readFileSync(process.argv[1],'utf8');
const match=code.match(/const openEnded\s*=([\s\S]*?);/);
if(!match) throw new Error('Question control expression missing');
const values=[{answer_type:'text',text:'Hafif mi, orta mı?'},
 {text:'Titreme var mı?'},{text:'Karnınızın hangi bölgesi ağrıyor?'}]
 .map(question=>vm.runInNewContext('('+match[1]+')',
  {question,prompt:question.text.toLocaleLowerCase('tr-TR')}));
process.stdout.write(JSON.stringify(values));
'''
        result=subprocess.run([node,'-e',script,str(Path(__file__).parent/'static/app.js')],
                              capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),[True,False,True])


# ----- K2: bare severity words need an abdominal context -----

class BareSeverityContextTests(unittest.TestCase):
    def test_headache_reply_is_not_severe_abdominal_pain(self):
        chat=new_conversation()
        respond(chat,'Başım ağrıyor.',suggest)
        message=respond(chat,'Çok şiddetli.',suggest)
        self.assertNotEqual(message['status'],'emergency')
        self.assertNotIn('severe_abdominal_pain',chat['triage'])
        self.assertNotIn('abdominal_severity',chat['context'])
        self.assertEqual(chat['facts']['headache'],'var')
        # The earlier headache reply must not turn a later abdominal complaint into an emergency.
        later=respond(chat,'Karnım da ağrıyor.',suggest)
        self.assertNotEqual(later['status'],'emergency')
        self.assertNotIn('severe_abdominal_pain',chat['triage'])

    def test_abdominal_severity_reply_keeps_existing_safety(self):
        chat=new_conversation()
        respond(chat,'Karnım çok ağrıyor.',suggest)
        severity=respond(chat,'alt kısmı',suggest)
        self.assertEqual(severity['questions'][0]['context_key'],'abdominal_severity')
        message=respond(chat,'Çok şiddetli.',suggest)
        self.assertEqual(chat['triage']['severe_abdominal_pain'],'var')
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])

    def test_bare_reply_after_reported_abdominal_pain_keeps_existing_safety(self):
        chat=new_conversation()
        respond(chat,'Karnım ağrıyor.',suggest)
        message=respond(chat,'Çok şiddetli.',suggest)
        self.assertEqual(chat['triage']['severe_abdominal_pain'],'var')
        self.assertEqual(message['status'],'emergency')

    def test_bare_severity_without_context_is_not_recorded(self):
        for reply in ('Çok şiddetli.','Hafif','Orta şiddette'):
            with self.subTest(reply=reply):
                chat=new_conversation()
                respond(chat,reply,suggest)
                self.assertNotIn('severe_abdominal_pain',chat['triage'])
                self.assertNotIn('abdominal_severity',chat['context'])


# ----- Bare severity word in an empty chat: clarification, not off-topic -----

class BareSeverityClarificationTests(unittest.TestCase):
    def test_empty_chat_bare_severity_asks_which_complaint(self):
        for reply in ('Çok şiddetli.','Hafif','Orta şiddette','Dayanılmaz'):
            with self.subTest(reply=reply):
                chat=new_conversation()
                message=respond(chat,reply,suggest)
                self.assertEqual(message['status'],'clarification')
                self.assertNotEqual(message['status'],'out_of_scope')
                self.assertIn('şiddetini',message['text'])
                self.assertIn("112'yi arayın",message['text'])
                self.assertNotIn('severe_abdominal_pain',chat['triage'])
                self.assertNotIn('abdominal_severity',chat['context'])
                self.assertEqual(chat['facts'],{})
                self.assertIsNone(chat['pending'])
                self.assertEqual(message['questions'],[])
                self.assertEqual(chat['followup_count'],0)

    def test_abdominal_pain_after_clarification_is_not_an_emergency(self):
        chat=new_conversation()
        respond(chat,'Çok şiddetli.',suggest)
        message=respond(chat,'Karnım ağrıyor.',suggest)
        self.assertNotEqual(message['status'],'emergency')
        self.assertNotIn('severe_abdominal_pain',chat['triage'])
        self.assertEqual(chat['facts']['abdominal_pain'],'var')
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_pain_location')

    def test_other_complaint_after_clarification_is_evaluated_normally(self):
        chat=new_conversation()
        respond(chat,'Hafif',suggest)
        message=respond(chat,'Başım ağrıyor.',suggest)
        self.assertEqual(chat['facts']['headache'],'var')
        self.assertEqual(message['status'],'possible_conditions')
        self.assertNotIn('şiddetini belirtiyorsunuz',message['text'])

    def test_off_topic_messages_are_still_refused(self):
        for text in ('Hava durumu nasıl?','Çok şiddetli bir maç izledim'):
            with self.subTest(text=text):
                chat=new_conversation()
                message=respond(chat,text,suggest)
                self.assertEqual(message['status'],'out_of_scope')
                self.assertNotIn('şiddetini belirtiyorsunuz',message['text'])

    def test_severity_with_a_symptom_is_not_asked_again(self):
        chat=new_conversation()
        message=respond(chat,'Çok şiddetli baş ağrım var',suggest)
        self.assertEqual(chat['facts']['headache'],'var')
        self.assertNotIn('şiddetini belirtiyorsunuz',message['text'])
        self.assertNotIn('severe_abdominal_pain',chat['triage'])

    def test_non_empty_chat_does_not_get_the_new_clarification(self):
        chat=new_conversation()
        respond(chat,'Başım ağrıyor.',suggest)
        message=respond(chat,'Çok şiddetli.',suggest)
        self.assertNotIn('şiddetini belirtiyorsunuz',message['text'])
        self.assertNotIn('severe_abdominal_pain',chat['triage'])
        self.assertNotEqual(message['status'],'emergency')


class LocationRegionWordTests(unittest.TestCase):
    """B1: 'bölgesi/tarafı/kısmı' after a known site names the same site."""
    def start(self):
        chat=new_conversation()
        message=respond(chat,'Karnım ağrıyor.',suggest)
        self.assertEqual(message['questions'][0]['context_key'],'abdominal_pain_location')
        return chat

    def test_region_word_variants_are_recognised(self):
        cases={'üst bölgesi':'ust','üst bölgesinde':'ust','sağ üst tarafı':'sag ust',
               'sol alt bölgesinde':'sol alt','göbek çevresi bölgesi':'gobek cevresi'}
        for reply,site in cases.items():
            with self.subTest(reply=reply):
                chat=self.start()
                message=respond(chat,reply,suggest)
                self.assertEqual(chat['context']['abdominal_pain_location'],site)
                self.assertNotEqual(message['status'],'out_of_scope')
                self.assertNotIn('right_lower_abdominal_pain',chat['triage'])

    def test_right_lower_region_variants_keep_urgent_assessment(self):
        for reply in ('sağ alt bölgesi','sağ alt bölgesinde','sağ alt tarafında','Sağ alt bölgem.'):
            with self.subTest(reply=reply):
                chat=self.start()
                message=respond(chat,reply,suggest)
                self.assertEqual(chat['context']['abdominal_pain_location'],'sag alt')
                self.assertEqual(chat['triage']['right_lower_abdominal_pain'],'var')
                self.assertEqual(message['status'],'urgent_assessment')

    def test_unclear_replies_are_not_guessed(self):
        for reply in ('göbeğimin üstü','bölgesi','karşı tarafı','sağ alt değil üst bölgesi'):
            with self.subTest(reply=reply):
                chat=self.start()
                respond(chat,reply,suggest)
                self.assertNotIn('abdominal_pain_location',chat['context'])
                self.assertNotIn('right_lower_abdominal_pain',chat['triage'])

    def test_region_reply_without_location_question_is_not_bound(self):
        chat=new_conversation()
        respond(chat,'sağ alt bölgesi',suggest)
        self.assertNotIn('abdominal_pain_location',chat['context'])
        self.assertNotIn('right_lower_abdominal_pain',chat['triage'])


if __name__=='__main__':unittest.main()
