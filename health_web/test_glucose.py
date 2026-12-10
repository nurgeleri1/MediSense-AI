"""Merged test module (no test removed or changed).

- test_glucose_context.py: Trembling replies, context priority and independent urgent triage.
- test_glucose_final_safety.py: Unresolved physical risk must survive psychiatric ranking and finalization.
"""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest, load_bundle
from health_web.mapping_102 import FEATURES, ALIASES
from health_web.model_102 import suggest
from health_web.final_assessment import finish
from health_web import glucose_context


# ----- test_glucose_context.py -----

FIRST='Başım dönüyor ve midem bulanıyor.'


class GlucoseContextTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        message=respond(chat,FIRST,suggest)
        # Step C: the merged dizziness/blood-sugar red-flag question comes first (not counted).
        self.assertEqual(message['questions'][0]['id'],'dizziness_red_flags')
        message=respond(chat,'Hayır yok',suggest)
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
        # The red flags were answered in the merged first question; the pending glucose question stays.
        self.assertEqual(message['questions'][0]['id'],'hypo_diabetes')
        self.assertEqual(chat['followup_count'],count)
        self.assertFalse(snapshot(chat)['assessment_complete'])

    def test_context_precedes_respiratory_questions_and_is_not_model_input(self):
        chat=self.start()
        respond(chat,'Evet var',suggest)
        engine=Mock(wraps=suggest)
        message=respond(chat,'Terliyorum ve halsizim.',engine)
        for key,answer in [('hypo_diabetes','Hayır yok'),('hypo_meal','Evet var'),
                           ('hypo_glucose','Bilmiyorum')]:
            self.assertEqual(message['questions'][0]['id'],key)
            message=respond(chat,answer,engine)
            self.assertIn(key,chat['context'])
        # The dizziness red-flag question was answered first (step C), so nothing follows the reading.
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
        chat=new_conversation()
        respond(chat,FIRST,suggest)
        message=respond(chat,'Bilmiyorum',suggest)  # to the merged red-flag question
        self.assertEqual(chat['triage']['hypo_red_flags'],'bilmiyorum')
        self.assertNotEqual(message['status'],'emergency')  # unresolved, never positive
        # Step C rule: the 112 advice is shown once and the question is not re-asked.
        self.assertIn('112',message['text'])
        self.assertNotIn('hypo_red_flags',[q['id'] for q in message['questions']])
        self.assertFalse(snapshot(chat)['assessment_complete'])

    def test_measured_value_kept_with_units_without_fabricating_feature(self):
        chat=self.start()
        for answer in ('Evet var','Hayır yok','Hayır yok'):  # trembling, diabetes, meal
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


# ----- test_glucose_final_safety.py -----

def panic_result():
    candidate=dict(disease='panic disorder',display_name='Panik bozukluğu',
                   compatibility='supported',matched_symptoms=['anxiety','recurrent_panic_concern'],
                   model_rank=1,sources=[])
    return dict(status='possible_conditions',candidates=[candidate],candidate_audit=[candidate],questions=[])


class GlucoseFinalSafetyTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        respond(chat,'Başım dönüyor ve midem bulanıyor.',suggest)
        respond(chat,'Hayır yok',suggest)  # merged red-flag question first (step C)
        message=respond(chat,'Evet var',suggest)  # trembling
        self.assertEqual(chat['pending'],'hypo_diabetes')
        return chat,message

    def test_full_flow_separates_history_and_keeps_unknown_measurement_in_final(self):
        chat,_=self.start()
        message=respond(chat,'Evet var',suggest)
        # With diabetes the reading is asked next, before medicine and meal.
        self.assertEqual(chat['pending'],'hypo_glucose')
        self.assertNotIn('hypo_medication',chat['context'])
        for answer in ('Bilmiyorum','Evet var','Evet var'):
            message=respond(chat,answer,suggest)
        # The dizziness red-flag question was answered first (step C): the meal answer ends it.
        self.assertEqual(chat['followup_count'],5)
        self.assertEqual(chat['context']['hypo_meal'],'var')
        self.assertEqual(chat['context']['hypo_glucose'],'bilmiyorum')
        self.assertTrue(message['assessment_complete'])
        self.assertTrue(snapshot(chat)['assessment_complete'])
        self.assertIsNone(chat['pending'])
        self.assertEqual(message['candidates'],[])
        self.assertIsNone(message['presentation']['lead_condition'])
        self.assertIn('ölçümü bilinmiyor',message['text'])
        self.assertIn('Öğün atlama veya uzun açlık: Var',message['text'])
        self.assertTrue(message['glucose_risk_unresolved'])
        self.assertTrue(any(s.get('url')==glucose_context.SOURCE['url'] for s in message['sources']))

    def test_panic_leader_cannot_override_legacy_risk_or_early_stop(self):
        chat=new_conversation()
        chat['facts']=dict(dizziness='var',trembling='var',anxiety='var',recurrent_panic_concern='var')
        chat['context']=dict(hypo_diabetes='var',hypo_meal='var',hypo_glucose='bilmiyorum')
        raw=panic_result()
        original=repr(raw)
        message=finish(chat,raw,{},reason='question_limit')
        self.assertEqual(repr(raw),original)
        self.assertEqual(message['candidates'],[])
        self.assertIsNone(message['presentation']['lead_condition'])
        self.assertIn('hangisi olduğu net değil',message['text'])
        self.assertNotIn('Panik bozukluğu',message['text'])
        chat['last_assessment']=raw
        stopped=respond(chat,'bitir',suggest)
        self.assertIn('ölçümü bilinmiyor',stopped['text'])

    def test_denied_history_does_not_invent_medication_exposure(self):
        chat,_=self.start()
        respond(chat,'Hayır yok',suggest)
        self.assertEqual(chat['context']['hypo_diabetes'],'yok')
        self.assertNotIn('hypo_medication',chat['context'])
        self.assertFalse(glucose_context.unresolved_risk(chat['facts'],chat['context']))
        respond(chat,'Diyabetim yok. Kan şekerini düşüren ilaç kullanmıyorum.',suggest)
        self.assertEqual(chat['context']['hypo_medication'],'yok')
        self.assertFalse(glucose_context.unresolved_risk(chat['facts'],chat['context']))

    def test_denied_meal_is_preserved_without_erasing_diabetes_risk(self):
        chat,_=self.start()
        for answer in ('Evet var','Bilmiyorum','Hayır yok','Hayır yok'):
            message=respond(chat,answer,suggest)
        self.assertEqual(chat['context']['hypo_medication'],'yok')
        self.assertEqual(chat['context']['hypo_meal'],'yok')
        self.assertIn('Öğün atlama veya uzun açlık: Yok',message['text'])
        self.assertTrue(message['glucose_risk_unresolved'])

    def test_unknown_measurement_never_means_normal_measurement(self):
        facts=dict(dizziness='var',trembling='var')
        context=dict(hypo_diabetes='var',hypo_diabetes_question_version=2,
                     hypo_medication='yok',hypo_glucose='bilmiyorum')
        self.assertTrue(glucose_context.unresolved_risk(facts,context))
        self.assertIn('doğrulanmış veya dışlanmış değil',glucose_context.safety_text(facts,context))

    def test_consciousness_change_still_bypasses_model(self):
        chat,_=self.start()
        engine=Mock(side_effect=AssertionError('Do not rank in emergency'))
        message=respond(chat,'Bilincim bulanık.',engine)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])
        engine.assert_not_called()

    def test_panic_without_extra_physical_risk_is_not_blanket_suppressed(self):
        chat=new_conversation()
        chat['facts']=dict(anxiety='var',recurrent_panic_concern='var')
        chat['context']=dict(hypo_diabetes='yok',hypo_medication='yok',hypo_meal='yok')
        message=finish(chat,panic_result(),{})
        self.assertEqual(message['presentation']['lead_condition'],'panic disorder')
        self.assertNotIn('glucose_risk_unresolved',message)

    def test_legacy_panic_followup_answer_preserves_safety(self):
        chat,_=self.start()
        chat['context'].update(hypo_diabetes='var',hypo_medication='var',hypo_meal='var',hypo_glucose='bilmiyorum')
        chat['pending']='recurrent_panic_concern'
        chat['followup_count']=5
        message=respond(chat,'Evet var',lambda *args,**kwargs:panic_result())
        self.assertEqual(chat['facts']['recurrent_panic_concern'],'var')
        self.assertFalse(message['candidates'])
        self.assertIn('ölçümü bilinmiyor',message['text'])


if __name__=='__main__':unittest.main()
