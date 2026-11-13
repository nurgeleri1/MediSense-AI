"""Unresolved physical risk must survive psychiatric ranking and finalization."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest
from health_web.final_assessment import finish
from health_web import glucose_context


def panic_result():
    candidate=dict(disease='panic disorder',display_name='Panik bozukluğu',
                   compatibility='supported',matched_symptoms=['anxiety','recurrent_panic_concern'],
                   model_rank=1,sources=[])
    return dict(status='possible_conditions',candidates=[candidate],candidate_audit=[candidate],questions=[])


class GlucoseFinalSafetyTests(unittest.TestCase):
    def start(self):
        chat=new_conversation()
        respond(chat,'Başım dönüyor ve midem bulanıyor.',suggest)
        respond(chat,'Evet var',suggest)
        message=respond(chat,'Hayır yok',suggest)
        self.assertEqual(chat['pending'],'hypo_diabetes')
        return chat,message

    def test_full_flow_separates_history_and_keeps_unknown_measurement_in_final(self):
        chat,_=self.start()
        message=respond(chat,'Evet var',suggest)
        self.assertEqual(chat['pending'],'hypo_medication')
        self.assertNotIn('hypo_medication',chat['context'])
        for answer in ('Evet var','Evet var','Bilmiyorum'):
            message=respond(chat,answer,suggest)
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
        for answer in ('Evet var','Hayır yok','Hayır yok','Bilmiyorum'):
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
