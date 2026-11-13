"""Presentation regressions; source inclusion is not diagnostic confidence."""
import unittest
from unittest.mock import patch
try:
    from .app import create_app
    from .response_presentation import supported_leader
    from .model_102 import suggest
except ImportError:
    from app import create_app
    from response_presentation import supported_leader
    from model_102 import suggest


class CompactFollowupTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client();self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        r=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(r.status_code,200,r.json)
        return r.json

    def test_initial_and_five_followup_turns_keep_full_assessment_but_compact_text(self):
        response=self.send('Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.')
        self.assertEqual(len(response['message']['candidates']),3)
        self.assertIn('Olası Hastalıklar',response['message']['text'])
        for c in response['message']['candidates']:self.assertIn(c['explanation'],response['message']['text'])
        answered=[]
        for answer in ['Evet','Emin değilim','Hayır','Emin değilim','Hayır']:
            q=response['chat']['active_question']
            if q:answered.append(q)
            response=self.send(answer)
            msg=response['message'];facts={f['id']:f['value'] for f in response['chat']['observations']}
            self.assertIn(msg['presentation']['mode'],('followup','final'))
            self.assertNotIn('Olası Hastalıklar',msg['text'])
            for c in msg['candidates']:self.assertNotIn(c['explanation'],msg['text'])
            self.assertTrue(all(facts[k]=='var' for k in ('sore_throat','fever','fatigue')))
            raw=suggest([k for k,v in facts.items() if v=='var'],[k for k,v in facts.items() if v=='yok'],[k for k,v in facts.items() if v=='bilmiyorum'])
            self.assertEqual([c['disease'] for c in msg['candidates']],[c['disease'] for c in raw['candidates']])
            self.assertEqual(msg['presentation']['lead_condition'],(supported_leader(raw['candidate_audit']) or {}).get('disease'))
            self.assertNotIn('model_score',str(msg));self.assertFalse(msg['clinical_probability'])
            for question in msg['questions']:self.assertNotIn(question['id'],facts)
        self.assertEqual(len(set(answered)),len(answered))
        self.assertLessEqual(response['chat']['followup_count'],5)

    def test_equal_source_evidence_does_not_force_single_disease(self):
        self.send('Gözlerim kızarıyor ve kaşınıyor.')
        result=self.send('Evet, gözlerim sulanıyor.')['message']
        self.assertIsNone(result['presentation']['lead_condition'])
        self.assertIn('birkaç farklı durumla',result['text'])

    def test_score_gap_is_never_a_reason_to_choose_and_leader_can_change(self):
        a=dict(disease='a',compatibility='supported',matched_symptoms=['x','y'],model_score=0.99)
        b=dict(disease='b',compatibility='supported',matched_symptoms=['x','z'],model_score=0.001)
        self.assertIsNone(supported_leader([a,b]))
        a=dict(a,matched_symptoms=['x','y','z'])
        self.assertEqual(supported_leader([a,b])['disease'],'a')
        b=dict(b,matched_symptoms=['x','y','z','w'])
        self.assertEqual(supported_leader([b,a])['disease'],'b')
        self.assertIsNone(supported_leader([a,dict(b,compatibility='not_covered')]))

    def test_unchanged_advice_is_short_and_new_risk_preempts_compact_mode(self):
        self.send('Boğazım ağrıyor, ateşim var, halsizim.')
        second=self.send('Emin değilim')['message']
        self.assertTrue(second['recommendations']['care'])
        self.assertNotIn('Size Önerilerim',second['text'])
        self.assertNotIn('değişmeyen',second['text'])
        urgent=self.send('Göğsüm ağrıyor, nefesim daralıyor.')['message']
        self.assertEqual(urgent['status'],'emergency');self.assertEqual(urgent['candidates'],[])
        self.assertIn('112',urgent['text']);self.assertFalse(urgent['recommendations']['care'])

if __name__=='__main__':unittest.main()
