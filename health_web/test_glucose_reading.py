"""Step B: the glucose reading is asked right after "diabetes: yes" and decides the flow.

Low (<70 mg/dl or <3.9 mmol/L, ADA level 1): warn at once, skip medicine/meal questions.
Not low: skip the remaining glucose questions and go on with other causes of dizziness.
A bare number gets one unit clarification; the unit is never guessed.
"""
import unittest
from health_web import glucose_context
from health_web.glucose_context import parse_reading
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest

SAMPLE = 'başım dönüyor elim titriyor'
START = [SAMPLE, 'hayır', 'evet']  # red flags no, diabetes yes
GLUCOSE_FOLLOWUPS = ('hypo_medication', 'hypo_meal')


def run(turns):
    chat = new_conversation()
    return chat, [respond(chat, text, suggest) for text in turns]


def asked(messages):
    return [q.get('id') or q.get('context_key') for m in messages for q in m['questions']]


class ParseReadingTests(unittest.TestCase):
    def test_units_are_recognised(self):
        cases = {
            '65 mg/dl': ('65 mg/dl', True), '65 mg/dL': ('65 mg/dl', True), '65mg/dl': ('65 mg/dl', True),
            '65 mg dl': ('65 mg/dl', True), 'ölçtüm 95 mg/dl çıktı': ('95 mg/dl', False),
            '3,5 mmol/L': ('3,5 mmol/L', True), '3.5 mmol/l': ('3,5 mmol/L', True),
            '3,5 mmol': ('3,5 mmol/L', True), '5,6 mmol/L': ('5,6 mmol/L', False),
        }
        for text, (shown, low) in cases.items():
            with self.subTest(text=text):
                reading = parse_reading(text)
                self.assertEqual(reading['text'], shown)
                self.assertEqual(reading['low'], low)

    def test_thresholds(self):
        self.assertTrue(parse_reading('69 mg/dl')['low'])
        self.assertFalse(parse_reading('70 mg/dl')['low'])
        self.assertTrue(parse_reading('3,8 mmol/L')['low'])
        self.assertFalse(parse_reading('3,9 mmol/L')['low'])
        self.assertEqual((glucose_context.LOW_MG_DL, glucose_context.LOW_MMOL_L), (70, 3.9))

    def test_unitless_number_is_not_given_a_unit(self):
        for text in ('65', '3.5', '3,5', 'ölçtüm 65', 'şekerim 65 çıktı'):
            with self.subTest(text=text):
                self.assertEqual(parse_reading(text), 'unitless')

    def test_other_text_is_no_reading(self):
        for text in ('evet', 'hayır', 'ölçmedim', '65 yaşındayım'):
            with self.subTest(text=text):
                self.assertIsNone(parse_reading(text))


class OrderTests(unittest.TestCase):
    def test_reading_follows_diabetes_yes(self):
        chat, messages = run(START)
        self.assertEqual(chat['pending'], 'hypo_glucose')
        self.assertEqual(asked(messages[-1:]), ['hypo_glucose'])
        self.assertNotIn('hypo_medication', asked(messages))

    def test_without_diabetes_reading_still_comes_last(self):
        chat, messages = run([SAMPLE, 'hayır', 'hayır'])
        self.assertEqual(chat['pending'], 'hypo_meal')

    def test_no_reading_keeps_medicine_and_meal_questions(self):
        chat, messages = run(START + ['hayır'])
        self.assertEqual(chat['context']['hypo_glucose'], 'yok')
        self.assertEqual(chat['pending'], 'hypo_medication')


class LowReadingTests(unittest.TestCase):
    def check_low(self, value, shown):
        chat, messages = run(START + [value])
        alert = messages[-1]
        self.assertEqual(chat['context']['hypo_glucose'], shown)
        self.assertIn('Kan şekeri düşüklüğü uyarısı', alert['text'])
        self.assertIn(shown, alert['text'])
        self.assertIn('70 mg/dl (3,9 mmol/L)', alert['text'])
        self.assertIn('Amerikan Diyabet Derneği', alert['text'])  # threshold source named
        self.assertIn('112’yi arayın', alert['text'])
        self.assertIn('Bu bir hipoglisemi tanısı değildir', alert['text'])
        self.assertEqual(alert['candidates'], [])
        self.assertTrue(alert['glucose_risk_unresolved'])
        self.assertTrue(any(s.get('url') == glucose_context.THRESHOLD_SOURCE['url'] for s in alert['sources']))
        # The conversation stays open for the re-check; medicine/meal are never asked.
        self.assertEqual(asked(messages[-1:]), ['hypo_glucose_recheck'])
        self.assertFalse(alert['assessment_complete'])
        messages.append(respond(chat, 'hayır', suggest))
        self.assertTrue(messages[-1]['assessment_complete'])
        self.assertIn('Aciliyet: Şimdi müdahale gerekli.', messages[-1]['text'])
        for key in GLUCOSE_FOLLOWUPS:
            self.assertNotIn(key, asked(messages))
            self.assertNotIn(key, chat['context'])

    def test_low_mg_dl(self):
        self.check_low('65 mg/dl', '65 mg/dl')

    def test_low_mmol(self):
        self.check_low('3,5 mmol/L', '3,5 mmol/L')

    def test_low_reading_without_diabetes_also_warns(self):
        chat, messages = run([SAMPLE, 'hayır', 'hayır', 'hayır', '60 mg/dl'])
        self.assertIn('Kan şekeri düşüklüğü uyarısı', messages[-1]['text'])


class RecheckTests(unittest.TestCase):
    """After a low value: re-check in 10-15 minutes, then a separate result screen (NHS steps)."""

    def run_recheck(self, value):
        chat, messages = run(START + ['62 mg/dl', value])
        return chat, messages, messages[-2], messages[-1]

    def check_result_screen(self, alert, result):
        self.assertTrue(result['assessment_complete'])
        self.assertFalse(result['questions'])
        text = result['text']
        self.assertTrue(text.startswith('Sonuç\nAciliyet: '))
        for heading in ('\nÖzet\n', '\nYapılacaklar\n'):
            self.assertIn(heading, text)
        self.assertIn('• Bildirdiğiniz belirtiler: baş dönmesi ve titreme.', text)
        self.assertIn('• İlk ölçüm: 62 mg/dl (düşük', text)
        self.assertIn('NHS', text)
        self.assertIn('ADA', text)
        # The long alert paragraph is not repeated on the result screen.
        self.assertNotIn('Kan şekeri düşüklüğü uyarısı', text)
        self.assertNotIn(alert['text'].split('\n')[1], text)
        self.assertEqual(text.count('Sonuç\n'), 1)
        self.assertEqual(result['candidates'], [])

    def test_alert_turn_asks_for_a_recheck_and_stays_open(self):
        chat, messages = run(START + ['62 mg/dl'])
        alert = messages[-1]
        self.assertIn('10–15 dakika sonra kan şekerinizi yeniden ölçüp değeri birimiyle buraya yazın', alert['text'])
        self.assertEqual(chat['pending'], 'hypo_glucose_recheck')
        self.assertFalse(alert['assessment_complete'])

    def test_recheck_still_low(self):
        for value in ('58 mg/dl', '3,4 mmol/L'):
            with self.subTest(value=value):
                chat, messages, alert, result = self.run_recheck(value)
                self.check_result_screen(alert, result)
                self.assertIn('Aciliyet: Şimdi müdahale gerekli.', result['text'])
                self.assertIn('hâlâ düşük', result['text'])
                self.assertIn('yeniden alın', result['text'])
                self.assertIn('112’yi arayın ya da en yakın acil servise başvurun', result['text'])

    def test_recheck_not_low(self):
        for value, shown in (('95 mg/dl', '95 mg/dl'), ('5,2 mmol/l', '5,2 mmol/L')):
            with self.subTest(value=value):
                chat, messages, alert, result = self.run_recheck(value)
                self.check_result_screen(alert, result)
                self.assertIn('Aciliyet: Bugün sağlık ekibinize bildirin.', result['text'])
                self.assertIn('• Yeniden ölçüm: ' + shown + ' (değer yükseldi, düşük değil).', result['text'])
                self.assertIn('Değeriniz yükseldi', result['text'])
                self.assertIn('bir şeyler yiyin', result['text'])
                self.assertIn('bugün sağlık ekibinize bildirin', result['text'])
                self.assertNotIn('Şimdi müdahale gerekli', result['text'])

    def test_recheck_not_measured_keeps_urgent_steps(self):
        chat, messages, alert, result = self.run_recheck('ölçemedim')
        self.check_result_screen(alert, result)
        self.assertIn('Aciliyet: Şimdi müdahale gerekli.', result['text'])
        self.assertIn('• Yeniden ölçüm: ölçülmedi.', result['text'])

    def test_worsening_is_an_emergency(self):
        for value in ('daha kötüyüm', 'kötüleşiyorum', 'bayılacak gibiyim'):
            with self.subTest(value=value):
                chat, messages, alert, result = self.run_recheck(value)
                self.assertEqual(result['status'], 'emergency')
                self.assertIn('112', result['text'])

    def test_not_worse_is_not_an_emergency(self):
        chat, messages, alert, result = self.run_recheck('kötüleşmedim')
        self.assertNotEqual(result['status'], 'emergency')

    def test_unitless_recheck_is_clarified_once(self):
        chat, messages = run(START + ['62 mg/dl', '90'])
        self.assertEqual(messages[-1]['status'], 'clarification')
        self.assertIn('mg/dl mi, mmol/L mi', messages[-1]['text'])
        result = respond(chat, '90 mg/dl', suggest)
        self.assertIn('Aciliyet: Bugün sağlık ekibinize bildirin.', result['text'])

    def test_result_is_stable_when_finished_twice(self):
        chat, messages, alert, result = self.run_recheck('58 mg/dl')
        again = respond(chat, 'bitir', suggest)
        self.assertEqual(again['text'].count('Aciliyet:'), 1)


class NormalReadingTests(unittest.TestCase):
    def check_normal(self, value, shown):
        chat, messages = run(START + [value])
        reply = messages[-1]
        self.assertIn('Bildirdiğiniz kan şekeri ölçümü (' + shown + ') düşük değil', reply['text'])
        self.assertIn('diğer olası nedenleri', reply['text'])
        self.assertNotIn('Kan şekeri düşüklüğü uyarısı', reply['text'])
        self.assertFalse(reply.get('glucose_risk_unresolved'))
        self.assertTrue(reply['questions'])  # the conversation goes on with other causes
        self.assertFalse(any(q.get('id') in glucose_context.QUESTIONS for q in reply['questions']))
        while not messages[-1].get('assessment_complete') and len(messages) < 12:
            messages.append(respond(chat, 'hayır', suggest))
        final = messages[-1]
        self.assertTrue(final['assessment_complete'])
        self.assertEqual(final['text'].count('Kan şekeri ölçümü\n'), 1)
        self.assertIn('düşük değil', final['text'])
        for key in GLUCOSE_FOLLOWUPS:
            self.assertNotIn(key, asked(messages))
        # The note is shown on the reading turn and on the result, not on every turn.
        middle = [m for m in messages[len(START) + 1:-1] if 'düşük değil' in m['text']]
        self.assertEqual(middle, [])

    def test_normal_mg_dl(self):
        self.check_normal('95 mg/dl', '95 mg/dl')

    def test_normal_mmol(self):
        self.check_normal('5,6 mmol/l', '5,6 mmol/L')

    def test_vertigo_and_panic_questions_are_no_longer_filtered(self):
        chat, messages = run(START + ['95 mg/dl', 'hayır'])
        self.assertTrue(glucose_context.not_low(chat['context']))
        later = asked(messages[len(START):])  # from the reading turn on
        self.assertTrue(any(q in ('recurrent_panic_concern', 'vertigo', 'hearing_difficulty', 'ringing_in_ear')
                            for q in later), later)


class UnitlessReadingTests(unittest.TestCase):
    def test_bare_number_asks_for_the_unit_once(self):
        for value in ('65', '3.5'):
            with self.subTest(value=value):
                chat, messages = run(START + [value])
                self.assertEqual(messages[-1]['status'], 'clarification')
                self.assertIn('mg/dl mi, mmol/L mi', messages[-1]['text'])
                self.assertNotIn('hypo_glucose', chat['context'])
                self.assertEqual(chat['pending'], 'hypo_glucose')

    def test_unit_given_after_clarification_is_used(self):
        chat, messages = run(START + ['65', '65 mg/dl'])
        self.assertEqual(chat['context']['hypo_glucose'], '65 mg/dl')
        self.assertIn('Kan şekeri düşüklüğü uyarısı', messages[-1]['text'])

    def test_second_bare_number_is_unknown_not_guessed(self):
        chat, messages = run(START + ['3.5', '3.5'])
        self.assertEqual(chat['context']['hypo_glucose'], 'bilmiyorum')
        self.assertNotIn('Kan şekeri düşüklüğü uyarısı', messages[-1]['text'])
        self.assertNotIn('düşük değil', messages[-1]['text'])
        self.assertEqual(chat['pending'], 'hypo_medication')


if __name__ == '__main__':
    unittest.main()
