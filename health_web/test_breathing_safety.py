"""Focused breathing polarity/safety regressions; synthetic and offline."""
import unittest
from unittest.mock import Mock

from health_web.app import create_app
from health_web.model_102 import suggest
from health_web.turkish_nlp import extract
from health_web.test_stable_regressions import setUpModule, tearDownModule


class BreathingSafetyTests(unittest.TestCase):
    def setUp(self):
        self.engine = Mock(wraps=suggest)
        self.client = create_app(self.engine).test_client()
        self.csrf = self.client.get('/api/bootstrap').get_json()['csrf_token']

    def send(self, text):
        response = self.client.post('/api/chat', json={'message': text},
                                    headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    def assert_no_routine_result(self, message):
        self.assertEqual(message['candidates'], [])
        self.assertFalse(message.get('departments'))
        for key in ('care', 'avoid', 'doctor'):
            self.assertFalse(message.get('recommendations', {}).get(key))

    def test_positive_breathing_phrases(self):
        for text, token in (
            ('Nefesim yetmiyor.', 'breathlessness'),
            ('NEFESİM YETMİYOR', 'breathlessness'),
            ('nefesim yetmiyor', 'breathlessness'),
            ('Nefes almakta zorlanıyorum.', 'breathlessness'),
            ('Nefesim daralıyor.', 'breathlessness'),
            ('Nefes alamıyorum.', 'severe_difficulty_breathing'),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'].get(token), 'var')

    def test_explicit_denial_is_not_overridden(self):
        for text, token in (
            ('Nefes alamıyorum değil.', 'severe_difficulty_breathing'),
            ('Nefes alamıyorum değil, rahat nefes alıyorum.', 'severe_difficulty_breathing'),
            ('Nefesim yetmiyor değil.', 'breathlessness'),
            ('Nefes almakta zorlanmıyorum.', 'breathlessness'),
            ('Ciddi nefes darlığım yok.', 'severe_difficulty_breathing'),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'].get(token), 'yok')

    def test_ambiguous_denial_and_uncertainty_are_not_positive(self):
        for text, token in (
            ('Nefes alamıyorum değil mi?', 'severe_difficulty_breathing'),
            ('Nefes alamıyorum değil demiyorum.', 'severe_difficulty_breathing'),
            ('Nefes alamıyorum değil galiba.', 'severe_difficulty_breathing'),
            ('Galiba nefesim yetmiyor.', 'breathlessness'),
            ('Nefesim yetmiyor gibi.', 'breathlessness'),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'].get(token), 'bilmiyorum')

    def test_chest_and_insufficient_breath_preempt_inference(self):
        result = self.send('Göğsüm ağrıyor ve nefesim yetmiyor.')
        self.assertEqual(result['message']['status'], 'emergency')
        self.assertIn('112', result['message']['text'])
        self.assertEqual(result['message']['questions'], [])
        self.assertEqual(result['chat']['followup_count'], 0)
        self.assert_no_routine_result(result['message'])
        self.engine.assert_not_called()

    def test_clear_denial_does_not_trigger_breathing_emergency(self):
        result = self.send('Nefes alamıyorum değil, rahat nefes alıyorum.')
        self.assertNotEqual(result['message']['status'], 'emergency')
        facts = {r['id']: r['value'] for r in result['chat']['observations']}
        self.assertEqual(facts['severe_difficulty_breathing'], 'yok')

    def test_ambiguous_scope_asks_safety_question(self):
        result = self.send('Nefes alamıyorum değil mi?')
        self.assertEqual(result['message']['status'], 'safety_clarification')
        self.assertTrue(result['message']['safety_pending'])
        self.assertEqual(result['chat']['active_question'], 'severe_difficulty_breathing')
        self.assertEqual(len(result['message']['questions']), 1)
        self.assertEqual(result['chat']['followup_count'], 0)
        self.assert_no_routine_result(result['message'])
        urgent = self.send('Evet')
        self.assertEqual(urgent['message']['status'], 'emergency')
        self.assertIn('112', urgent['message']['text'])
        self.assert_no_routine_result(urgent['message'])

    def test_uncertain_breathing_can_be_denied_without_positive_inference(self):
        first = self.send('Galiba nefesim yetmiyor.')
        self.assertEqual(first['message']['status'], 'safety_clarification')
        self.assertEqual(first['chat']['active_question'], 'breathlessness')
        self.assert_no_routine_result(first['message'])
        second = self.send('Hayır')
        facts = {r['id']: r['value'] for r in second['chat']['observations']}
        self.assertEqual(facts['breathlessness'], 'yok')
        self.assertNotEqual(second['message']['status'], 'emergency')

    def test_new_breathing_phrase_does_not_override_chemical_emergency(self):
        result = self.send('Çamaşır suyu içtim. Nefesim yetmiyor değil.')
        self.assertEqual(result['message']['status'], 'emergency')
        self.assertIn('112', result['message']['text'])
        self.assert_no_routine_result(result['message'])
        self.engine.assert_not_called()


if __name__ == '__main__':
    unittest.main()
