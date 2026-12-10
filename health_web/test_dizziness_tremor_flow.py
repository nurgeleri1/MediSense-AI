"""Step A: dizziness + hand trembling conversation, closed verb patterns, glucose-reading
replies and the one-clarification-per-question rule."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
from health_web.turkish_nlp import extract

SAMPLE = 'başım dönüyor elim titriyor'


def run(turns, engine=suggest):
    chat = new_conversation()
    return chat, [respond(chat, text, engine) for text in turns]


def asked(messages):
    return [q.get('id') or q.get('context_key') for m in messages for q in m['questions']]


class SampleConversationTests(unittest.TestCase):
    # Merged dizziness/blood-sugar red flags (first turn, step C): no; diabetes: yes;
    # measured glucose: no (asked right after diabetes); glucose-lowering medicine: no; skipped meal: no.
    ANSWERS = ['hayır', 'evet', 'hayır', 'hayır', 'hayır']

    def test_first_turn_detects_both_symptoms(self):
        chat, (message,) = run([SAMPLE])
        self.assertEqual(chat['facts'], {'dizziness': 'var', 'trembling': 'var'})
        self.assertNotIn('trembling', asked([message]))

    def test_reported_trembling_is_never_asked_again(self):
        chat, messages = run([SAMPLE] + self.ANSWERS)
        self.assertNotIn('trembling', asked(messages))
        questions = asked(messages)
        self.assertEqual(len(questions), len(set(questions)))  # nothing asked twice

    def test_glucose_reading_no_ends_the_loop_and_result_follows(self):
        chat, messages = run([SAMPLE] + self.ANSWERS)
        self.assertEqual(chat['context']['hypo_glucose'], 'yok')
        self.assertFalse(any(m['status'] == 'clarification' for m in messages))
        final = messages[-1]
        self.assertTrue(final['assessment_complete'])
        self.assertIn(final['completion_reason'], ('sufficient_information', 'insufficient_information', 'question_limit',
                                                   'no_discriminating_question'))
        self.assertLessEqual(chat['followup_count'], 5)

    def test_glucose_reading_no_variants(self):
        for reply in ('hayır', 'yok', 'ölçmedim', 'bilgim yok', 'hayır ölçmedim', 'Ölçemedim.'):
            with self.subTest(reply=reply):
                chat, messages = run([SAMPLE, 'hayır', 'evet', reply])
                self.assertEqual(chat['context']['hypo_glucose'], 'yok')
                self.assertNotEqual(messages[-1]['status'], 'clarification')

    def test_measured_glucose_value_is_still_kept(self):
        chat, messages = run([SAMPLE, 'hayır', 'evet', '62 mg/dl'])
        self.assertEqual(chat['context']['hypo_glucose'], '62 mg/dl')


class VerbPatternTests(unittest.TestCase):
    POSITIVE = {
        'başım dönüyor elim titriyor': {'dizziness': 'var', 'trembling': 'var'},
        'başım dönüyor, elim titriyor': {'dizziness': 'var', 'trembling': 'var'},
        'elim titriyor': {'trembling': 'var'},
        'elim titredi': {'trembling': 'var'},
        'titredim': {'trembling': 'var'},
        'ellerim titriyor': {'trembling': 'var'},
        'el titremesi var': {'trembling': 'var'},
        'bacağım titriyor': {'trembling': 'var'},
        'başım döndü': {'dizziness': 'var'},
        'baş dönmesi var': {'dizziness': 'var'},
        'başım ağrıyor midem bulanıyor': {'headache': 'var', 'nausea': 'var'},
    }
    NEGATED = {
        'elim titremiyor': {'trembling': 'yok'},
        'ellerim titremiyor': {'trembling': 'yok'},
        'titremedim': {'trembling': 'yok'},
        'başım dönmedi': {'dizziness': 'yok'},
        'başım dönmüyor': {'dizziness': 'yok'},
        'ateşim yok': {'fever': 'yok'},
        'başım dönüyor ama elim titremiyor': {'dizziness': 'var', 'trembling': 'yok'},
    }
    # Contain "dön"/"titr" but report neither symptom.
    UNRELATED = ['eve dönüyorum', 'dünya dönüyor', 'başımı döndürdüm', 'işe döndüm',
                 'başımı çevirdim', 'sesim titriyor', 'elim yandı', 'geri döndü']

    def test_positive_forms(self):
        for text, facts in self.POSITIVE.items():
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'], facts)

    def test_negated_forms(self):
        for text, facts in self.NEGATED.items():
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'], facts)

    def test_unrelated_sentences_do_not_match(self):
        for text in self.UNRELATED:
            with self.subTest(text=text):
                facts = extract(text)['facts']
                self.assertNotIn('dizziness', facts)
                self.assertNotIn('trembling', facts)


class OneClarificationTests(unittest.TestCase):
    def test_binary_second_unclear_reply_is_unknown(self):
        # 'hayır' answers the first-turn red-flag question (step C); then the trembling question.
        chat, messages = run(['Başım dönüyor', 'hayır', 'şey', 'şey'])
        self.assertEqual(messages[2]['status'], 'clarification')
        self.assertEqual(messages[2]['questions'][0]['id'], 'trembling')
        self.assertNotEqual(messages[3]['status'], 'clarification')
        self.assertEqual(chat['facts']['trembling'], 'bilmiyorum')
        self.assertNotIn('trembling', asked(messages[3:]))

    def test_open_question_second_unclear_reply_is_unknown(self):
        chat, messages = run([SAMPLE, 'hayır', 'evet', 'evet', 'evet'])
        self.assertEqual(messages[-2]['status'], 'clarification')
        self.assertEqual(chat['context']['hypo_glucose'], 'bilmiyorum')
        self.assertNotIn('hypo_glucose', asked(messages[-1:]))

    def test_location_second_unclear_reply_is_unknown(self):
        chat, messages = run(['Karnım ağrıyor', 'şey', 'şey'])
        self.assertEqual(messages[1]['status'], 'clarification')
        self.assertEqual(chat['context']['abdominal_pain_location'], 'unknown')
        self.assertNotIn('right_lower_abdominal_pain', chat['triage'])
        self.assertNotEqual(messages[2]['questions'][0].get('context_key'), 'abdominal_pain_location')

    def test_new_information_resets_the_count(self):
        chat, messages = run(['Başım dönüyor', 'şey', 'Ayrıca öksürüyorum', 'şey'])
        self.assertEqual(chat['facts']['cough'], 'var')
        self.assertEqual(messages[-1]['status'], 'clarification')  # first unclear reply again
        self.assertNotIn('trembling', chat['facts'])

    def test_unclear_safety_answer_is_uncertain_not_denied(self):
        # The red-flag question is now asked on the first turn (step C).
        chat, messages = run(['Başım dönüyor', 'şey', 'şey'])
        self.assertEqual(messages[0]['questions'][0]['id'], 'dizziness_red_flags')
        self.assertEqual(messages[1]['status'], 'clarification')
        self.assertEqual(chat['triage']['dizziness_red_flags'], 'bilmiyorum')


class UnknownIsNeutralTests(unittest.TestCase):
    """A recorded unknown is never negative evidence in ranking or compatibility."""

    def test_engine_receives_unknown_as_uncertain_not_negative(self):
        engine = Mock(side_effect=suggest)
        chat, messages = run(['Başım dönüyor', 'hayır', 'şey', 'şey'], engine)  # 'hayır': red flags (step C)
        _, kwargs = engine.call_args
        self.assertIn('trembling', kwargs['uncertain'])
        self.assertNotIn('trembling', kwargs['negative'])

    def test_unknown_does_not_change_model_scores(self):
        plain = {r['disease']: r['model_score'] for r in suggest(['dizziness'])['candidate_audit']}
        unknown = {r['disease']: r['model_score']
                   for r in suggest(['dizziness'], uncertain=['trembling'])['candidate_audit']}
        self.assertEqual(plain, unknown)

    def test_unknown_is_not_a_denied_discriminator(self):
        unknown = suggest(['dizziness'], uncertain=['trembling'])['candidate_audit']
        denied = suggest(['dizziness'], negative=['trembling'])['candidate_audit']
        self.assertFalse(any('trembling' in r.get('denied_discriminators', []) for r in unknown))
        self.assertFalse(any('trembling' in r.get('denied_symptoms', []) for r in unknown))
        # Contrast: an explicit "yok" is recorded as denied evidence.
        self.assertTrue(any('trembling' in r.get('denied_discriminators', []) + r.get('denied_symptoms', [])
                            for r in denied))


if __name__ == '__main__':
    unittest.main()
