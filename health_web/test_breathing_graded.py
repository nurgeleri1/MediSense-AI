"""Graded breathlessness (2026-12 decision).

- Exertion with "nefesim kesiliyor/kesildi" or "nefes nefese kalıyorum": breathlessness, which
  gets the existing safety question (severe_difficulty_breathing), not an automatic 112.
- Breathlessness at rest (dinlenirken, otururken, yatarken ...): 112.
- Unable to speak, blue lips, "nefes alamıyorum": still 112, also in an exertion sentence.
- Palpitations with breathlessness: the existing 112 rule is kept.
"""
import unittest

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from . import red_flags
    from .turkish_nlp import extract
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    import red_flags
    from turkish_nlp import extract


def first(text):
    chat = new_conversation()
    return chat, respond(chat, text, suggest)


class ExertionGetsSafetyQuestionTests(unittest.TestCase):
    def test_exertion_breathlessness_is_asked_not_emergency(self):
        for text in ('Eforla nefesim kesiliyor', 'merdiven çıkarken nefesim kesiliyo', 'yürürken nefesim kesildi',
                     'yürürken nefes nefese kalıyorum', 'spor yaparken nefesim kesiliyor',
                     'Merdiven çıkarken nefesim daralıyor'):
            with self.subTest(text=text):
                chat, message = first(text)
                self.assertNotEqual(message['status'], 'emergency')
                self.assertEqual(chat['facts'].get('breathlessness'), 'var')
                self.assertEqual(message['questions'][0]['id'], 'severe_difficulty_breathing')

    def test_red_flag_layer_does_not_fire_for_exertion(self):
        for text in ('Eforla nefesim kesiliyor', 'koşarken nefesim kesildi'):
            with self.subTest(text=text):
                self.assertNotIn('breathing', red_flags.scan(text, extract(text)['facts'], {})['emergency'])


class EmergencyTests(unittest.TestCase):
    def assert_emergency(self, texts):
        for text in texts:
            with self.subTest(text=text):
                _, message = first(text)
                self.assertEqual(message['status'], 'emergency')
                self.assertIn('112', message['text'])

    def test_breathlessness_at_rest(self):
        self.assert_emergency(('dinlenirken bile nefes alamıyorum', 'otururken bile nefesim daralıyor',
                               'yatarken nefesim daralıyor', 'nefesim daralıyor otururken bile',
                               'yatarken nefesim kesiliyor'))

    def test_other_signs_still_count_in_an_exertion_sentence(self):
        self.assert_emergency(('spor yaparken nefesim kesiliyor dudaklarım morardı',
                               'merdivende nefesim kesiliyor konuşamıyorum',
                               'merdiven çıkarken nefes alamıyorum'))

    def test_without_exertion_unchanged(self):
        self.assert_emergency(('nefesim kesildi', 'nefesim kesiliyor', 'nefes alamıyorum', 'nefes alamıyom',
                               'nefesim yetmiyor konuşamıyorum', 'dudaklarım morardı'))

    def test_palpitations_with_breathlessness_rule_is_kept(self):
        self.assert_emergency(('çarpıntım var yürürken nefes nefese kalıyorum', 'çarpıntım var nefesim daralıyor'))

    def test_denied_rest_breathlessness_is_not_emergency(self):
        _, message = first('dinlenirken nefes darlığım yok')
        self.assertNotEqual(message['status'], 'emergency')


if __name__ == '__main__':
    unittest.main()
