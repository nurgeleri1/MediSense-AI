"""Ankle/foot injury (stage 1): Turkish extraction, red flags, follow-up order and safe routing."""
import unittest
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest
from health_web.turkish_nlp import extract
from health_web.health_scope import route
from health_web import trauma_safety

FIRST = 'Düştüm ayak bileğim çok ağrıyor.'
GENERIC = 'doğrulanmış bir açıklama veya önerim bulunmuyor'
NO_CARE = 'doğrulanmış bir evde bakım bilgisi bulunmuyor'


def facts(text):
    return extract(text)['facts']


class TraumaExtractionTests(unittest.TestCase):
    def test_reported_example_becomes_injury_and_ankle_pain(self):
        parsed = extract(FIRST)
        self.assertEqual(parsed['facts'].get('recent_injury'), 'var')
        self.assertEqual(parsed['facts'].get('ankle_pain'), 'var')
        self.assertEqual(parsed['context'].get('injury_site'), 'ankle')
        self.assertEqual(parsed['context'].get('injury_mechanism'), 'fall')
        self.assertEqual(parsed['context'].get('trauma_pain_severity'), 'high')
        # Context-only keys never become model facts.
        self.assertFalse(any(k.startswith('trauma_') or k.startswith('injury_') for k in parsed['facts']))

    def test_natural_phrases(self):
        cases = {
            'Ayak bileğim çok ağrıyor': {'ankle_pain': 'var'},
            'Ayağımı burktum': {'recent_injury': 'var'},
            'Düştüm ayağım şişti': {'recent_injury': 'var', 'foot_or_toe_swelling': 'var'},
            'Ayak bileğim şişti': {'ankle_swelling': 'var'},
            'Ayak bileğimde morarma var': {'bruising': 'var'},
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                found = facts(text)
                for token, value in expected.items():
                    self.assertEqual(found.get(token), value)

    def test_bare_wrist_or_ankle_is_not_guessed(self):
        parsed = extract('Bileğimi incittim')
        self.assertEqual(parsed['facts'].get('recent_injury'), 'var')
        self.assertNotIn('ankle_pain', parsed['facts'])
        self.assertNotIn('wrist_pain', parsed['facts'])
        self.assertEqual(parsed['context'].get('injury_site'), 'unclear')

    def test_negations(self):
        self.assertEqual(facts('Düşmedim').get('recent_injury'), 'yok')
        self.assertEqual(facts('Ayak bileğim şişmedi').get('ankle_swelling'), 'yok')
        self.assertEqual(facts('Ayağım şişmedi').get('foot_or_toe_swelling'), 'yok')
        self.assertEqual(facts('Morarma yok').get('bruising'), 'yok')
        self.assertEqual(facts('Ayak bileğim morarmadı').get('bruising'), 'yok')
        mixed = facts('Ayak bileğim ağrıyor ama şişmedi')
        self.assertEqual(mixed.get('ankle_pain'), 'var')
        self.assertEqual(mixed.get('ankle_swelling'), 'yok')
        self.assertEqual(trauma_safety.parse('ayagim uyusmuyor').get('trauma_flag_circulation'), 'yok')
        self.assertEqual(trauma_safety.parse('ayagimi hissetmiyorum').get('trauma_flag_circulation'), 'var')

    def test_non_injury_phrases_stay_unchanged(self):
        self.assertNotIn('recent_injury', facts('Hastalanıp yatağa düştüm'))
        self.assertNotIn('bruising', facts('Dudaklarım morardı'))
        self.assertNotIn('recent_injury', facts('Kalbim çarpıyor'))
        self.assertIsNone(trauma_safety.parse('soguk alginligim var').get('trauma_flag_circulation'))

    def test_severity_words(self):
        self.assertEqual(trauma_safety.severity_reply('cok siddetli'), 'severe')
        self.assertEqual(trauma_safety.severity_reply('orta siddetli'), 'moderate')
        self.assertEqual(trauma_safety.severity_reply('hafif'), 'mild')


class TraumaConversationTests(unittest.TestCase):
    def start(self, text=FIRST):
        chat = new_conversation()
        return chat, respond(chat, text, suggest)

    def test_reported_example_no_longer_hits_generic_fallback(self):
        chat, message = self.start()
        self.assertNotIn(GENERIC, message['text'])
        self.assertNotEqual(message['status'], 'health_information')
        self.assertIn('kırığı dışlayamaz', message['text'])
        self.assertNotIn(NO_CARE, message['text'])
        self.assertFalse(any(NO_CARE in s.get('text', '') for s in message['sections']))
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_red_flags')
        self.assertTrue(message['questions'][0]['safety'])
        self.assertFalse(message['candidates'])
        self.assertEqual(chat['facts']['recent_injury'], 'var')
        self.assertEqual(chat['facts']['ankle_pain'], 'var')

    def test_question_order_and_context_kept(self):
        chat, message = self.start()
        message = respond(chat, 'hayır yok', suggest)
        self.assertEqual(chat['context']['trauma_red_flags'], 'yok')
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_pain_severity')
        message = respond(chat, 'orta şiddetli', suggest)
        self.assertEqual(chat['context']['trauma_pain_severity'], 'moderate')
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_can_walk')
        message = respond(chat, 'evet var', suggest)
        self.assertEqual(chat['context']['trauma_can_walk'], 'var')
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_bone_tenderness')
        self.assertIn('yuvarlak kemik çıkıntısı', message['questions'][0]['text'])
        message = respond(chat, 'hayır yok', suggest)
        self.assertEqual(message['questions'][0]['id'], 'ankle_swelling')
        message = respond(chat, 'evet var', suggest)
        self.assertEqual(chat['facts']['ankle_swelling'], 'var')
        self.assertEqual(message['questions'][0]['id'], 'bruising')
        message = respond(chat, 'evet var', suggest)
        self.assertEqual(chat['facts']['bruising'], 'var')
        self.assertEqual(chat['context']['injury_site'], 'ankle')
        self.assertIn('Bu öneriler kırığı veya bağ yaralanmasını dışlamaz', message['text'])
        self.assertIn('havluya sarılı buzu', message['text'])
        self.assertNotIn(NO_CARE, message['text'])
        self.assertFalse(any(NO_CARE in s.get('text', '') for s in message.get('sections', [])))
        self.assertLessEqual(chat['followup_count'], 5)
        for c in message['candidates']:
            self.assertNotEqual(c.get('compatibility_status'), 'diagnosis')

    def test_red_flag_answer_is_emergency(self):
        chat, _ = self.start()
        message = respond(chat, 'evet var', suggest)
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        self.assertFalse(message['candidates'])

    def test_free_text_red_flags_are_emergency(self):
        for text in ('Düştüm ayak bileğim ters duruyor', 'Ayağımı burktum, ayağım uyuşuyor'):
            with self.subTest(text=text):
                _, message = self.start(text)
                self.assertEqual(message['status'], 'emergency')
                self.assertIn('112', message['text'])

    def test_crack_sound_is_assessment_not_emergency(self):
        chat, message = self.start('Düştüm ayak bileğimde çatırtı sesi duydum')
        self.assertEqual(chat['context']['trauma_crack'], 'var')
        self.assertEqual(message['status'], 'urgent_assessment')
        self.assertIn('çatırtı', message['text'])
        # The grouped safety question is still asked after the advice.
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_red_flags')
        message = respond(chat, 'hayır yok', suggest)
        self.assertNotEqual(message['status'], 'emergency')

    def test_urgent_advice_is_not_repeated_and_new_symptoms_are_evaluated(self):
        chat, _ = self.start()
        respond(chat, 'hayır yok', suggest)
        respond(chat, 'orta', suggest)
        urgent = respond(chat, 'hayır', suggest)
        self.assertEqual(urgent['status'], 'urgent_assessment')
        later = respond(chat, 'Ayrıca başım ağrıyor', suggest)
        self.assertNotEqual(later['status'], 'urgent_assessment')
        self.assertNotIn(urgent['text'], later['text'])
        self.assertEqual(chat['facts']['headache'], 'var')
        # Emergency checks still run after urgent advice.
        emergency = respond(chat, 'Ayağım uyuşuyor ve buz gibi', suggest)
        self.assertEqual(emergency['status'], 'emergency')

    def test_new_urgent_finding_is_reported_once(self):
        chat, _ = self.start()
        respond(chat, 'hayır yok', suggest)
        first = respond(chat, 'çok şiddetli', suggest)
        self.assertEqual(first['status'], 'urgent_assessment')
        again = respond(chat, 'Yürüyemiyorum', suggest)
        self.assertEqual(again['status'], 'urgent_assessment')
        self.assertIn('birkaç adımdan fazla yürüyememe', again['text'])
        third = respond(chat, 'Midem bulanıyor', suggest)
        self.assertNotEqual(third['status'], 'urgent_assessment')

    def test_context_and_negations_are_kept_across_turns(self):
        chat, _ = self.start()
        respond(chat, 'Ayak bileğim şişmedi, morarma yok', suggest)
        self.assertEqual(chat['facts']['ankle_swelling'], 'yok')
        self.assertEqual(chat['facts']['bruising'], 'yok')
        respond(chat, 'hayır yok', suggest)
        respond(chat, 'orta şiddetli', suggest)
        # A later site word or a vague "çok" does not overwrite stored context.
        respond(chat, 'Ayağım da çok ağrıyor', suggest)
        self.assertEqual(chat['context']['injury_site'], 'ankle')
        self.assertEqual(chat['context']['trauma_pain_severity'], 'moderate')
        self.assertEqual(chat['facts']['ankle_swelling'], 'yok')
        self.assertEqual(chat['facts']['bruising'], 'yok')
        self.assertEqual(chat['facts']['recent_injury'], 'var')

    def test_injury_correction_closes_trauma_flow(self):
        chat, _ = self.start('Ayak bileğim ağrıyor, düştüm')
        message = respond(chat, 'Pardon, düşmedim', suggest)
        self.assertEqual(chat['facts']['recent_injury'], 'yok')
        self.assertFalse(trauma_safety.active(chat['facts'], chat['context']))
        # Outside the injury flow no injury self-care or injury questions remain. (2026-12-08, user
        # approved: ankle pain now also counts as joint pain, so joint candidates and a joint question
        # may follow instead of the former generic "no verified home care" line.)
        self.assertNotIn(trauma_safety.self_care(), message['text'])
        self.assertNotIn(trauma_safety.candidate_note(), message['text'])
        self.assertFalse(any((q.get('context_key') or '').startswith('trauma_') for q in message['questions']))

    def test_followup_limit_is_kept(self):
        chat, message = self.start()
        replies = ['hayır yok', 'orta', 'evet var', 'hayır yok', 'evet var', 'evet var', 'hayır', 'hayır', 'hayır']
        for reply in replies:
            message = respond(chat, reply, suggest)
            self.assertLessEqual(chat['followup_count'], 5)

    def test_unable_to_walk_is_urgent_but_not_definitive_xray(self):
        chat, _ = self.start()
        respond(chat, 'hayır yok', suggest)
        respond(chat, 'orta', suggest)
        message = respond(chat, 'hayır', suggest)
        self.assertEqual(message['status'], 'urgent_assessment')
        self.assertIn('Tek başına röntgen gerektiği anlamına gelmez', message['text'])
        self.assertIn('kırık olduğunu göstermez', message['text'])

    def test_severe_pain_is_urgent_safety_finding(self):
        chat, _ = self.start()
        respond(chat, 'hayır yok', suggest)
        message = respond(chat, 'çok şiddetli ağrıyor', suggest)
        self.assertEqual(chat['context']['trauma_pain_severity'], 'severe')
        self.assertEqual(message['status'], 'urgent_assessment')
        self.assertIn('kırık olduğunu göstermez', message['text'])

    def test_foot_uses_midfoot_tenderness_question(self):
        chat, _ = self.start('Düştüm ayağım çok ağrıyor')
        respond(chat, 'hayır yok', suggest)
        respond(chat, 'orta', suggest)
        message = respond(chat, 'evet', suggest)
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_bone_tenderness')
        self.assertIn('küçük parmağa uzanan kemiğin', message['questions'][0]['text'])

    def test_unclear_bilek_asks_site(self):
        chat, message = self.start('Bileğimi incittim')
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_site')
        message = respond(chat, 'ayak bileğim', suggest)
        self.assertEqual(chat['context']['injury_site'], 'ankle')
        self.assertEqual(message['questions'][0]['context_key'], 'trauma_red_flags')

    def test_existing_emergency_keeps_priority(self):
        _, message = self.start('Düştüm ayak bileğim ağrıyor ve aniden konuşamıyorum')
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('inme', message['text'])

    def test_unparsed_injury_gets_safe_trauma_routing(self):
        chat = new_conversation()
        parsed = extract('Galiba kolum kırıldı')
        self.assertEqual(route('Galiba kolum kırıldı', parsed, chat)[0], 'trauma_guidance')
        message = respond(chat, 'Galiba kolum kırıldı', suggest)
        self.assertNotIn(GENERIC, message['text'])
        self.assertIn('112', message['text'])
        # "Kırıklık" (malaise) is not an injury word.
        self.assertNotEqual(route('Halsizim, kırıklık var', extract('Halsizim, kırıklık var'), chat)[0],
                            'trauma_guidance')

    def test_snapshot_never_marks_trauma_complete_while_questions_remain(self):
        chat, _ = self.start()
        self.assertFalse(snapshot(chat)['assessment_complete'])


if __name__ == '__main__':
    unittest.main()
