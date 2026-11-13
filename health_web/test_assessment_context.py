"""Context-aware sole-leader eligibility; never rerank or invent diagnoses."""
from copy import deepcopy
import unittest
from health_web.assessment_context import apply, evaluate
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest


class AssessmentContextTests(unittest.TestCase):
    def test_reported_lower_abdominal_flow_withholds_gastritis(self):
        chat=new_conversation()
        for text in ('Karnım ağrıyor ve midem bulanıyor.','alt kısmı','orta şiddette','aniden','Hayır yok'):
            message=respond(chat,text,suggest)
        self.assertTrue(message['assessment_complete'])
        self.assertIsNone(message['presentation']['lead_condition'])
        self.assertFalse(message['candidates'])
        self.assertIn('tek bir durumu',message['text'])
        self.assertIn('tüm nedenleri veya tehlikeleri dışlamaz',message['text'])
        self.assertTrue(message['sources'])
        top=message['candidate_context_audit'][0]
        self.assertEqual(top['disease'],'gastritis')
        self.assertIn('unexplained_location',top['reasons'])

    def test_upper_lower_and_sudden_are_distinct(self):
        candidate={'disease':'gastritis'}
        upper=evaluate(candidate,dict(abdominal_pain_location='ust',abdominal_onset='sudden'),{})
        lower=evaluate(candidate,dict(abdominal_pain_location='alt',abdominal_onset='sudden'),{})
        self.assertTrue(upper['eligible'])
        self.assertFalse(lower['eligible'])
        self.assertNotIn('unexplained_onset',upper['reasons'])

    def test_generic_profiles_apply_to_other_conditions(self):
        profiles={'example':{'location':{'headache_location':{'sol'}},'onset':{'gradual'},'sources':[]}}
        result=evaluate({'disease':'example'},dict(headache_location='sag',headache_onset='sudden'),{},profiles)
        self.assertEqual(result['reasons'],['unexplained_location','unexplained_onset'])

    def test_flu_and_cold_onset_checks_do_not_select_an_alternative(self):
        for disease,compatible,unexplained in [('flu','sudden','gradual'),('common cold','gradual','sudden')]:
            with self.subTest(disease=disease):
                self.assertTrue(evaluate({'disease':disease},{'respiratory_onset':compatible},{})['eligible'])
                self.assertFalse(evaluate({'disease':disease},{'respiratory_onset':unexplained},{})['eligible'])
        raw=suggest(['sore_throat','fever','fatigue','muscle_pain'])
        original=deepcopy(raw)
        apply(raw,{'respiratory_onset':'gradual'}, {})
        self.assertEqual(raw,original)

    def test_emergency_bypasses_context_filter(self):
        chat=new_conversation()
        message=respond(chat,'Karnımda çok şiddetli ağrı var.',suggest)
        self.assertEqual(message['status'],'emergency')
        self.assertIn('112',message['text'])

    def test_actual_respiratory_candidates_are_not_replaced(self):
        cases=[('Boğazım ağrıyor, ateşim var, halsizim ve kaslarım ağrıyor.','flu'),
               ('Burnum akıyor ve tıkalı, hapşırıyorum, boğazım ağrıyor ve öksürüyorum.','common cold')]
        for text,expected in cases:
            with self.subTest(expected=expected):
                chat=new_conversation()
                message=respond(chat,text,suggest)
                raw=suggest([k for k,v in chat['facts'].items() if v=='var'])
                self.assertEqual(raw['candidate_audit'][0]['disease'],expected)
                self.assertEqual([c['disease'] for c in message['candidates']],
                                 [c['disease'] for c in raw['candidates']])
                self.assertFalse(message['clinical_probability'])

    def test_unknown_context_is_not_a_proven_medical_conflict(self):
        result=evaluate({'disease':'unreviewed'}, {'headache_location':'sol'}, {})
        self.assertFalse(result['eligible'])
        self.assertEqual(result['reasons'],['unreviewed'])
        self.assertFalse(evaluate({'disease':'gastritis'}, {}, {'hypo_red_flags':'yok'})['reasons'])


if __name__=='__main__':unittest.main()
