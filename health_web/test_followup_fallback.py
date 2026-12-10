"""Narrow follow-up fallback in useful_questions(): when the regular filter finds no
question and the evidence is insufficient, the candidates' own catalog questions are
weighed. Flows where the regular filter already finds questions are unchanged."""
import unittest
from health_web.app import create_app
from health_web.assessment_policy import cautious_result
from health_web.conversation import new_conversation, respond
from health_web.mapping_102 import DISEASE_LABELS
from health_web.model_102 import suggest
from health_web.response_presentation import useful_questions

FREQUENT = 'Sık idrara çıkıyorum.'


def run(turns):
    chat = new_conversation()
    return chat, [respond(chat, text, suggest) for text in turns]


def assessment_text(message):
    # Sourced care sections are advice, not a candidate list.
    text = message['text']
    for section in message.get('sections', []):
        text = text.replace(section['block'], '')
    return text


class FrequentUrinationFollowupTests(unittest.TestCase):
    def test_first_message_asks_instead_of_completing(self):
        chat, (message,) = run([FREQUENT])
        self.assertFalse(message.get('assessment_complete'))
        self.assertEqual([q['id'] for q in message['questions']], ['fever'])
        self.assertEqual(chat['followup_count'], 1)
        self.assertEqual(chat['pending'], 'fever')

    def test_no_answers_end_with_insufficient_information(self):
        chat, messages = run([FREQUENT] + ['Hayır'] * 3)
        asked = [q['id'] for m in messages for q in m['questions']]
        self.assertEqual(asked, ['fever', 'blood_in_urine'])
        final = next(m for m in messages if m.get('assessment_complete'))
        self.assertEqual(final['completion_reason'], 'insufficient_information')
        self.assertEqual(final['candidates'], [])
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertEqual(chat['facts']['fever'], 'yok')
        self.assertEqual(chat['facts']['blood_in_urine'], 'yok')

    def test_blood_in_urine_yes_updates_the_result(self):
        chat, messages = run([FREQUENT, 'Hayır', 'Evet'])
        self.assertEqual(chat['facts']['blood_in_urine'], 'var')
        final = messages[-1]
        self.assertTrue(final['result_updated'])
        self.assertTrue(final['assessment_complete'])
        self.assertEqual(final['completion_reason'], 'sufficient_information')
        self.assertEqual(final['candidates'][0]['display_name'], 'İdrar yolu enfeksiyonu')

    def test_three_symptoms_do_not_complete_early(self):
        chat, messages = run([FREQUENT, 'Sürekli acıkıyorum.', 'Halsiz ve yorgun hissediyorum.'])
        for message in messages:
            self.assertFalse(message.get('assessment_complete'), message['text'][:80])
            self.assertNotIn('Değerlendirme tamamlandı', message['text'])
            self.assertTrue(message['questions'])
        self.assertEqual(chat['facts'].get('excessive_hunger'), 'var')
        self.assertEqual(chat['facts'].get('fatigue'), 'var')
        self.assertLessEqual(chat['followup_count'], 5)

    def test_question_limit_is_kept(self):
        chat, messages = run([FREQUENT] + ['Hayır'] * 8)
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertEqual(len([q for m in messages for q in m['questions']]), chat['followup_count'])


class ExistingQuestionOrderTests(unittest.TestCase):
    """Regular filter results stay unchanged, except the 2026-12 Ö1 change: the shortlisted
    candidates' own documented questions are also asked, so a headache first gets the
    migraine / tension-headache discriminators (previously the flu questions came first)."""
    EXPECTED = {
        ('headache',): ['neck_tension', 'sensitivity_to_light', 'sensitivity_to_sound',
                        'muscle_pain', 'cough', 'fever', 'sore_throat'],
        ('sore_throat', 'nausea'): ['cough', 'swollen_tonsils', 'painful_swallowing',
                                    'blocked_nose', 'sneezing', 'hoarse_voice'],
        ('cough', 'fever'): ['muscle_pain', 'sore_throat', 'shortness_of_breath',
                             'blocked_nose', 'sneezing', 'hoarse_voice'],
        ('sore_throat', 'fever', 'fatigue'): ['muscle_pain', 'cough', 'blocked_nose', 'sneezing',
                                              'hoarse_voice', 'swollen_tonsils', 'painful_swallowing'],
    }

    def test_question_pool_order_unchanged(self):
        for positive, expected in self.EXPECTED.items():
            with self.subTest(positive=positive):
                raw = cautious_result(suggest(list(positive)), list(positive))
                self.assertEqual([q['symptom'] for q in useful_questions(raw, list(positive), [], [])], expected)

    def test_conversation_first_questions_unchanged(self):
        for text, first in (('Başım ağrıyor.', 'neck_tension'), ('Boğaz ağrısı ve bulantı var', 'cough')):
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertEqual(message['questions'][0]['id'], first)


class SafetyFlowsUnchangedTests(unittest.TestCase):
    def test_chest_pain_emergency(self):
        chat, (message,) = run(['Göğsüm ağrıyor ve terliyorum'])
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])

    def test_severe_abdominal_pain_emergency(self):
        chat, messages = run(['Karnım çok ağrıyor.', 'alt kısmı', 'Çok şiddetli.'])
        self.assertEqual(messages[-1]['status'], 'emergency')

    def test_dizziness_safety_question_still_not_counted(self):
        chat, messages = run(['Başım dönüyor', 'Hayır', 'Hayır'])
        asked = [q['id'] for m in messages for q in m['questions']]
        self.assertIn('dizziness_red_flags', asked)
        self.assertEqual(chat['followup_count'], len(asked) - 1)


class IntermediateNamesHiddenTests(unittest.TestCase):
    def test_text_and_candidates_carry_no_names(self):
        names = set(DISEASE_LABELS.values())
        chat, messages = run([FREQUENT, 'Hayır', 'Sürekli acıkıyorum.'])
        for message in messages:
            self.assertFalse(message.get('assessment_complete'))
            self.assertEqual(message['candidates'], [])
            text = assessment_text(message)
            for name in names:
                self.assertNotIn(name, text)

    def test_side_panel_stays_empty_over_api(self):
        app = create_app(auth=False)
        client = app.test_client()
        token = client.get('/api/bootstrap').get_json()['csrf_token']
        for text in (FREQUENT, 'Hayır', 'Hayır'):
            reply = client.post('/api/chat', json={'message': text}, headers={'X-CSRF-Token': token}).get_json()
            # Same source search as static/app.js renderConditions().
            panel = next((m['candidates'] for m in reversed(reply['chat']['messages'])
                          if m['role'] == 'assistant' and m.get('candidates')), [])
            self.assertEqual(panel, [], text)


if __name__ == '__main__':
    unittest.main()
