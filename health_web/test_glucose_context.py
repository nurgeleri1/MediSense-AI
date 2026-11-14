"""Trembling replies, context priority and independent urgent triage."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest, load_bundle
from health_web.mapping_102 import FEATURES, ALIASES

FIRST='Başım dönüyor ve midem bulanıyor.'


class GlucoseContextTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        message=respond(chat,FIRST,suggest)
        self.assertEqual(message['questions'][0]['id'],'trembling')
        return chat

    def test_yes_no_unknown_bind_without_technical_mapping_message(self):
        for answer,value in [('Evet var','var'),('Hayır yok','yok'),('Bilmiyorum','bilmiyorum')]:
            with self.subTest(answer=answer):
                chat=self.start()
                message=respond(chat,answer,suggest)
                self.assertEqual(chat['facts']['trembling'],value)
                self.assertEqual(chat['facts']['dizziness'],'var')
                self.assertEqual(chat['facts']['nausea'],'var')
                self.assertNotIn('eşleyemiyorum',message['text'])
                self.assertNotIn('trembling',[q['id'] for q in message['questions']])

    def test_sweating_and_fatigue_preserved_while_safety_pending(self):
        chat=self.start()
        respond(chat,'Evet var',suggest)
        count=chat['followup_count']
        message=respond(chat,'Ayrıca terliyorum ve kendimi çok halsiz hissediyorum.',suggest)
        for token in ('dizziness','nausea','trembling','sweating','fatigue'):
            self.assertEqual(chat['facts'][token],'var')
        self.assertEqual(message['questions'][0]['id'],'hypo_red_flags')
        self.assertEqual(chat['followup_count'],count)
        self.assertFalse(snapshot(chat)['assessment_complete'])

    def test_context_precedes_respiratory_questions_and_is_not_model_input(self):
        chat=self.start()
        respond(chat,'Evet var',suggest)
        respond(chat,'Terliyorum ve halsizim.',suggest)
        engine=Mock(wraps=suggest)
        message=respond(chat,'Hayır yok',engine)
        for key,answer in [('hypo_diabetes','Hayır yok'),('hypo_meal','Evet var'),
                           ('hypo_glucose','Bilmiyorum')]:
            self.assertEqual(message['questions'][0]['id'],key)
            message=respond(chat,answer,engine)
            self.assertIn(key,chat['context'])
        for call in engine.call_args_list:
            supplied=set(call.args[0])|set(call.kwargs['negative'])|set(call.kwargs['uncertain'])
            self.assertFalse(any(t.startswith('hypo_') for t in supplied))
        self.assertLessEqual(chat['followup_count'],5)
        # Nonspecific-only candidates (e.g. flu via fatigue) no longer add a
        # follow-up question, so the assessment completes right after the
        # blood glucose measurement answer.
        self.assertTrue(message['assessment_complete'])
        self.assertFalse(message['questions'])
        self.assertIsNone(chat['pending'])

    def test_confusion_preempts_model_and_preserves_112(self):
        chat=new_conversation()
        engine=Mock(side_effect=AssertionError('Emergency must precede model'))
        message=respond(chat,'Başım dönüyor, terliyorum, titriyorum ve bilincim bulanık.',engine)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        self.assertIn('ağızdan',message['text'])
        self.assertTrue(message['sources'])
        engine.assert_not_called()

    def test_no_hypoglycemia_conclusion_from_dizziness_nausea_alone(self):
        chat=new_conversation()
        message=respond(chat,FIRST,suggest)
        self.assertNotEqual(message['presentation']['lead_condition'],'hypoglycemia')
        self.assertNotIn('hypo_diabetes',chat['context'])
        self.assertNotEqual(message['status'],'emergency')

    def test_explicit_fainting_does_not_require_diabetes_evidence(self):
        engine=Mock(side_effect=AssertionError('Fainting must not await a prediction'))
        message=respond(new_conversation(),'Bayıldım.',engine)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        engine.assert_not_called()

    def test_uncertain_red_flags_remain_unresolved_not_positive(self):
        chat=self.start()
        respond(chat,'Evet var',suggest)
        message=respond(chat,'Bilmiyorum',suggest)
        self.assertEqual(chat['triage']['hypo_red_flags'],'bilmiyorum')
        self.assertEqual(message['status'],'safety_clarification')
        self.assertEqual(message['questions'][0]['id'],'hypo_red_flags')
        self.assertFalse(snapshot(chat)['assessment_complete'])

    def test_measured_value_kept_with_units_without_fabricating_feature(self):
        chat=self.start()
        for answer in ('Evet var','Hayır yok','Hayır yok','Hayır yok'):
            respond(chat,answer,suggest)
        self.assertEqual(chat['pending'],'hypo_glucose')
        respond(chat,'Kan şekerim 90 mg/dl',suggest)
        self.assertEqual(chat['context']['hypo_glucose'],'90 mg/dl')
        self.assertNotIn('hypo_glucose',chat['facts'])

    def test_model_has_no_trembling_feature_or_alias(self):
        _,meta,_=load_bundle()
        self.assertNotIn('trembling',FEATURES)
        self.assertNotIn('trembling',ALIASES)
        self.assertFalse(any('trembl' in name for name in meta['feature_names']))


if __name__=='__main__':unittest.main()
