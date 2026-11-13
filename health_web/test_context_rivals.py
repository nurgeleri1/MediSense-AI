"""Regressions for product context, explicit explanations and relevant blockers."""
from copy import deepcopy
import unittest
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
from health_web.response_presentation import present, useful_questions, supported_leader


class ContextRivalTests(unittest.TestCase):
    def test_brand_strength_and_side_effects_keep_exact_product(self):
        chat = new_conversation()
        respond(chat, 'Parol nedir?', suggest)
        for text in ('500 mg tablet', 'Yan etkileri nelerdir?'):
            message = respond(chat, text, suggest)
            self.assertEqual(message['status'], 'drug_information')
            self.assertEqual(message['medicines'][0]['id'], 'parol_7')
            self.assertTrue(message['sources'])
        self.assertEqual(chat['facts'], {})
        self.assertEqual(respond(chat, 'Kaç tane almalıyım?', suggest)['status'], 'drug_personal_advice')

    def test_unverified_form_is_not_resolved_and_emergency_preempts(self):
        chat = new_conversation()
        respond(chat, 'Parol nedir?', suggest)
        message = respond(chat, '999 mg tablet', suggest)
        self.assertNotEqual(message['status'], 'drug_information')
        self.assertFalse(message.get('medicines'))
        urgent = respond(chat, 'Göğsüm ağrıyor ve nefesim daralıyor.', suggest)
        self.assertEqual(urgent['status'], 'emergency')
        self.assertIn('112', urgent['text'])

    def test_only_marked_candidate_paragraph_is_removed(self):
        explanation = 'Grip: Kullanıcının istediği açıklama. Bu genel bilgidir.'
        listing = 'Grip: Aday listesinde tekrarlanan açıklama.'
        raw = dict(status='possible_conditions', candidate_audit=[])
        parts, _, _ = present([explanation, listing], [], raw, [], {}, None, False, {},
                              candidate_paragraphs=[listing])
        self.assertIn(explanation, parts)
        self.assertNotIn(listing, parts)
        parts, _, _ = present([explanation], [], raw, [], {}, None, False, {}, information=True)
        self.assertEqual(parts, [explanation])

    def test_requested_disease_explanation_survives_real_conversation(self):
        chat = new_conversation()
        respond(chat, 'Boğaz ağrısı ve bulantı var', suggest)
        message = respond(chat, 'Bu hastalık nedir?', suggest)
        # When several candidates exist, an explicit name resolves the target.
        message = respond(chat, 'Grip nedir?', suggest)
        self.assertIn('genel bilgi', message['text'])
        self.assertTrue(message['sources'])

    def test_related_blocker_beyond_displayed_candidates_has_question(self):
        positive = ['sore_throat', 'nausea', 'cough', 'blocked_nose']
        raw = suggest(positive)
        original = deepcopy(raw)
        self.assertNotIn('gastroesophageal reflux disease (gerd)',
                         [c['disease'] for c in raw['candidates']])
        questions = useful_questions(raw, positive, [], [])
        self.assertIn('regurgitation', [q['symptom'] for q in questions])
        self.assertIsNone(supported_leader(raw['candidate_audit']))
        self.assertEqual(raw, original)
        known = useful_questions(raw, positive, ['regurgitation'], ['heartburn'])
        self.assertFalse({'regurgitation', 'heartburn'} & {q['symptom'] for q in known})
        self.assertNotIn('flank_pain', [q['symptom'] for q in questions])

    def test_example_asks_at_most_five_and_keeps_all_answers(self):
        chat = new_conversation()
        message = respond(chat, 'Boğaz ağrısı ve bulantı var', suggest)
        asked = []
        for answer in ['Var', 'Var', 'Bilmiyorum', 'Yok', 'Var']:
            if not message['questions']:break
            token = chat['pending']
            self.assertNotIn(token, asked)
            asked.append(token)
            message = respond(chat, answer, suggest)
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertTrue(message['assessment_complete'])
        self.assertFalse(message['questions'])
        self.assertEqual(chat['facts']['sore_throat'], 'var')
        self.assertEqual(chat['facts']['nausea'], 'var')
        self.assertIn('bilmiyorum', chat['facts'].values())
        self.assertIn('yok', chat['facts'].values())


if __name__ == '__main__':unittest.main()
