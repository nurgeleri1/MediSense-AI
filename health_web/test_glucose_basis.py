"""Low blood sugar is not singled out without a reported basis (diabetes, medication or a low reading)."""
import unittest

try:
    from . import assessment_context
    from .conversation import new_conversation, respond
    from .model_102 import suggest
except ImportError:
    import assessment_context
    from conversation import new_conversation, respond
    from model_102 import suggest


def candidate(disease, matched=('dizziness', 'sweating')):
    return dict(disease=disease, display_name=disease, compatibility='supported', matched_symptoms=list(matched))


def raw_with(*diseases):
    items = [candidate(d) for d in diseases]
    return dict(status='possible_conditions', candidates=list(items), candidate_audit=list(items))


class GlucoseBasisUnitTests(unittest.TestCase):
    def test_no_basis_moves_hypoglycemia_after_other_candidates(self):
        result = assessment_context.apply(raw_with('hypoglycemia', 'iron deficiency anemia'), {}, {})
        self.assertEqual([c['disease'] for c in result['candidates']], ['iron deficiency anemia', 'hypoglycemia'])
        # The audit keeps the model order: follow-up questions are chosen from it.
        self.assertEqual([c['disease'] for c in result['candidate_audit']], ['hypoglycemia', 'iron deficiency anemia'])
        self.assertTrue(result['glucose_leader_withheld'])

    def test_no_basis_sole_candidate_is_withheld_as_leader(self):
        result = assessment_context.apply(raw_with('hypoglycemia'), {'hypo_diabetes': 'yok'}, {})
        self.assertTrue(result['glucose_leader_withheld'])
        self.assertIn('no_glucose_basis', [c['outcome'] for c in result['candidate_context_audit'][0]['checks']])

    def test_each_basis_keeps_the_original_order(self):
        for context, facts in (({'hypo_diabetes': 'var'}, {}), ({'hypo_medication': 'var'}, {}),
                               ({'hypo_glucose': '62 mg/dl'}, {}), ({'hypo_glucose': '3,4 mmol/L'}, {}),
                               ({}, {'diabetes_medication_context': 'var'})):
            with self.subTest(context=context, facts=facts):
                result = assessment_context.apply(raw_with('hypoglycemia', 'iron deficiency anemia'),
                                                  context, {}, facts)
                self.assertEqual(result['candidates'][0]['disease'], 'hypoglycemia')
                self.assertFalse(result['glucose_leader_withheld'])

    def test_normal_reading_or_skipped_meal_alone_is_not_a_basis(self):
        for context in ({'hypo_glucose': '110 mg/dl'}, {'hypo_meal': 'var'}, {'hypo_glucose': 'bilmiyorum'}):
            with self.subTest(context=context):
                result = assessment_context.apply(raw_with('hypoglycemia', 'anxiety'), context, {})
                self.assertEqual(result['candidates'][0]['disease'], 'anxiety')

    def test_other_candidates_are_untouched(self):
        result = assessment_context.apply(raw_with('anxiety', 'iron deficiency anemia'), {}, {})
        self.assertEqual([c['disease'] for c in result['candidates']], ['anxiety', 'iron deficiency anemia'])
        self.assertFalse(result['glucose_leader_withheld'])

    def test_withheld_leader_is_not_presented(self):
        try:
            from .response_presentation import present
        except ImportError:
            from response_presentation import present
        raw = dict(raw_with('hypoglycemia'), glucose_leader_withheld=True)
        _, _, presentation = present([], [], raw, raw['candidates'], {}, None, False, {}, information=True)
        self.assertIsNone(presentation['lead_condition'])


class PanicLikeConversationTests(unittest.TestCase):
    def finish(self, answers):
        chat = new_conversation()
        message = respond(chat, 'Çarpıntı var, baş dönmesi var, terleme var ve bulantı var.', suggest)
        for answer in answers:
            if message.get('assessment_complete'):
                break
            message = respond(chat, answer, suggest)
        if not message.get('assessment_complete'):
            message = respond(chat, 'bitir', suggest)
        return chat, message

    def test_without_diabetes_low_blood_sugar_is_not_leading(self):
        chat, message = self.finish(['hayır'] * 8)
        self.assertEqual(chat['context'].get('hypo_diabetes'), 'yok')
        self.assertNotEqual((message.get('presentation') or {}).get('lead_condition'), 'hypoglycemia')
        self.assertNotIn('en çok Kan şekeri düşüklüğü', message['text'])
        names = [c['disease'] for c in message.get('candidates', [])]
        if 'hypoglycemia' in names and len(names) > 1:
            self.assertNotEqual(names[0], 'hypoglycemia')


if __name__ == '__main__':
    unittest.main()
