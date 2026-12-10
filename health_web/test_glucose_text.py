"""Step B: blood-sugar safety wording follows the recorded answers, shown in full once,
as a short update afterwards and in full again on the result screen."""
import unittest
from health_web import glucose_context
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest

SAMPLE = 'başım dönüyor elim titriyor'
FACTS = {'dizziness': 'var', 'trembling': 'var'}


def text(context, facts=FACTS):
    return glucose_context.safety_text(facts, dict(context, hypo_diabetes_question_version=2))


class RiskWordingTests(unittest.TestCase):
    def test_medicine_yes_is_higher_risk(self):
        body = text({'hypo_diabetes': 'var', 'hypo_medication': 'var'})
        self.assertIn('İnsülin veya kan şekerini düşüren bir ilaç kullandığınızı belirttiniz', body)
        self.assertIn('sülfonilüre', body)
        self.assertIn('riski daha yüksektir', body)
        self.assertNotIn('daha düşüktür', body)

    def test_diabetes_without_medicine_is_lower_risk_and_no_medicine_history(self):
        body = text({'hypo_diabetes': 'var', 'hypo_medication': 'yok'})
        self.assertIn('riski daha düşüktür, ancak dışlanmış değildir', body)
        self.assertNotIn('ilaç öyküsü', body)
        self.assertNotIn('daha yüksektir', body)

    def test_skipped_meal_adds_risk_sentence(self):
        without = text({'hypo_diabetes': 'var', 'hypo_medication': 'yok', 'hypo_meal': 'yok'})
        with_meal = text({'hypo_diabetes': 'var', 'hypo_medication': 'yok', 'hypo_meal': 'var'})
        sentence = 'öğün atlamak kan şekeri düşüklüğü riskini artırır'
        self.assertNotIn(sentence, without)
        self.assertIn(sentence, with_meal)

    def test_only_reported_symptoms_are_named(self):
        body = text({'hypo_diabetes': 'var'})
        self.assertIn('Baş dönmesi ve titreme bildirdiniz.', body)
        self.assertNotIn('terleme', body)
        sweating = text({'hypo_diabetes': 'var'}, dict(FACTS, sweating='var'))
        self.assertIn('Baş dönmesi, titreme ve terleme bildirdiniz.', sweating)
        only_sweating = text({'hypo_diabetes': 'var'}, {'dizziness': 'var', 'sweating': 'var'})
        self.assertIn('Baş dönmesi ve terleme bildirdiniz.', only_sweating)
        self.assertNotIn('titreme', only_sweating)

    def test_no_panic_sentence(self):
        for context in ({'hypo_diabetes': 'var'}, {'hypo_diabetes': 'var', 'hypo_medication': 'var'}):
            with self.subTest(context=context):
                self.assertNotIn('panik', text(context).lower())

    def test_safety_lines_kept(self):
        body = text({'hypo_diabetes': 'var', 'hypo_medication': 'yok'})
        for phrase in ('Bu bir hipoglisemi tanısı değildir', '112’yi arayın', 'ağızdan',
                       'doğrulanmış veya dışlanmış değil'):
            self.assertIn(phrase, body)

    def test_no_reading_is_shown_as_not_measured(self):
        body = text({'hypo_diabetes': 'var', 'hypo_glucose': 'yok'})
        self.assertIn('Kan şekeri ölçümü: Ölçülmedi.', body)
        self.assertIn('ölçümü bilinmiyor', body)


class RepetitionTests(unittest.TestCase):
    # Merged red flags no (first turn, step C), diabetes yes, reading no (asked right after
    # diabetes), medicine no, meal no -> result.
    ANSWERS = ['hayır', 'evet', 'hayır', 'hayır', 'hayır']

    def conversation(self):
        chat = new_conversation()
        return chat, [respond(chat, t, suggest) for t in [SAMPLE] + self.ANSWERS]

    def test_long_paragraph_once_then_short_updates_then_full_result(self):
        chat, messages = self.conversation()
        full = [i for i, m in enumerate(messages) if 'Kan şekeri açısından güvenlik değerlendirmesi' in m['text']]
        short = [i for i, m in enumerate(messages) if 'Kan şekeri değerlendirmesi' in m['text']
                 and 'Kan şekeri açısından güvenlik değerlendirmesi' not in m['text']]
        final = len(messages) - 1
        self.assertTrue(messages[final]['assessment_complete'])
        self.assertEqual(full, [2, final])  # first appearance and the result screen
        self.assertEqual(short, list(range(3, final)))
        for index in short:
            body = messages[index]['text']
            self.assertNotIn('Bilinci bozuk veya güvenle yutamayan', body)
            self.assertIn('112’yi arayın', body)

    def test_short_update_names_the_change_only(self):
        chat, messages = self.conversation()
        after_medicine = messages[4]['text']
        self.assertIn('riski daha düşüktür', after_medicine)
        self.assertNotIn('ilaç öyküsü', after_medicine)
        for index in (3,):  # reading "no" changes no risk sentence (meal "no" is now the result)
            unchanged = messages[index]['text']
            self.assertIn('Değerlendirme değişmedi.', unchanged)
            self.assertNotIn('riski daha düşüktür', unchanged)

    def test_medicine_no_changes_the_text(self):
        chat, messages = self.conversation()
        before, after = messages[2]['text'], messages[4]['text']  # full text, then the medicine update
        self.assertIn('ilaç kullanımı netleşmediği', before)
        self.assertNotIn('ilaç kullanımı netleşmediği', after)
        self.assertIn('ilaç veya insülin kullanmadığınızı', after)
        self.assertIn('ilaç veya insülin kullanmadığınızı', messages[-1]['text'])

    def test_reading_question_wording(self):
        chat, messages = self.conversation()
        questions = [q['text'] for m in messages for q in m['questions'] if q.get('id') == 'hypo_glucose']
        self.assertEqual(len(questions), 1)
        self.assertTrue(questions[0].startswith('Şu an şekerinizi ölçebilir misiniz?'))


if __name__ == '__main__':
    unittest.main()
