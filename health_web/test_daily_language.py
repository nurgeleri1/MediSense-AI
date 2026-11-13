"""Daily Turkish conjugations; existing tokens only, no diagnosis assumptions."""
import unittest
from unittest.mock import Mock

from health_web.app import create_app
from health_web.model_102 import map_tokens, load_bundle, suggest
from health_web.turkish_nlp import extract
from health_web.test_stable_regressions import setUpModule, tearDownModule


class DailyLanguageTests(unittest.TestCase):
    def test_positive_daily_conjugations(self):
        groups = {
            'sneezing': ('Hapşırıyorum', 'hapsiriyorum', 'HAPŞIRIYORUM', 'Hapşırıyom', 'Hapşırdım'),
            'cough': ('Öksürdüm', 'oksurdum', 'ÖKSÜRDÜM', 'Öksürüyorum', 'Öksürüyom', 'Öksürüyo'),
            'runny_nose': ('Burnum akıyo', 'burnum akiyo', 'Burnum akıyor'),
            'continuous_sneezing': ('Sürekli hapşırıyorum', 'Aralıksız hapşırıyom'),
        }
        for token, texts in groups.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(extract(text)['facts'], {token: 'var'})

    def test_negative_daily_conjugations(self):
        groups = {
            'sneezing': ('Hapşırmıyorum', 'hapsirmiyorum', 'Hapşırmıyom', 'Hapşırmıyo'),
            'cough': ('Öksürmüyorum', 'Öksürmüyom', 'Öksürmüyo', 'Öksürmedim'),
            'runny_nose': ('Burnum akmıyor', 'burnum akmiyo'),
        }
        for token, texts in groups.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(extract(text)['facts'], {token: 'yok'})

    def test_uncertainty_is_preserved(self):
        for text, token in (('Galiba hapşırıyorum', 'sneezing'),
                            ('Sanırım öksürdüm', 'cough'),
                            ('Burnum akıyo gibi', 'runny_nose')):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'], {token: 'bilmiyorum'})

    def test_negation_does_not_spread_to_self_reported_verbs(self):
        for text, expected in (
            ('Öksürdüm, ateşim yok.', {'cough': 'var', 'fever': 'yok'}),
            ('Hapşırdım ve ateşim yok.', {'sneezing': 'var', 'fever': 'yok'}),
            ('Burnum akıyo, öksürmüyorum.', {'runny_nose': 'var', 'cough': 'yok'}),
            ('Öksürüyom ama hapşırmıyorum.', {'cough': 'var', 'sneezing': 'yok'}),
        ):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'], expected)

    def test_named_noun_list_still_shares_negative_qualifier(self):
        self.assertEqual(extract('Hapşırma ve öksürük yok.')['facts'],
                         {'sneezing': 'yok', 'cough': 'yok'})

    def test_past_third_party_and_hypothetical_do_not_become_current_facts(self):
        for text in ('Geçen yıl öksürdüm.', 'Annem öksürdü.', 'Hapşırırsam ne olur?'):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'], {})

    def test_model_mapping_does_not_invent_nasal_blockage(self):
        _, metadata, _ = load_bundle()
        self.assertEqual(len(metadata['feature_names']), 263)
        self.assertEqual(len(metadata['disease_names']), 102)
        self.assertEqual(map_tokens({'cough', 'sneezing'}), {'cough', 'sneezing'})
        self.assertTrue(map_tokens({'cough', 'sneezing'}) <= set(metadata['feature_names']))
        self.assertEqual(map_tokens({'runny_nose'}), set())
        self.assertEqual(extract('Burnum akıyo')['facts'], {'runny_nose': 'var'})

    def test_daily_symptoms_reach_adapter_with_separate_polarity(self):
        engine = Mock(wraps=suggest)
        client = create_app(engine).test_client()
        csrf = client.get('/api/bootstrap').get_json()['csrf_token']
        response = client.post('/api/chat', json={
            'message': 'Hapşırıyorum. Öksürdüm. Burnum akmıyor.'}, headers={'X-CSRF-Token': csrf})
        self.assertEqual(response.status_code, 200, response.get_json())
        engine.assert_called_once_with(['cough', 'sneezing'], negative=['runny_nose'],
                                       uncertain=[], model_name='logistic_regression')


if __name__ == '__main__':
    unittest.main()
