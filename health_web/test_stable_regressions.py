"""Offline stability regressions using synthetic text and the existing local model.

Run from the project root:
    python -B -m unittest health_web.test_stable_regressions -v
No training, real patient records, live server, or external services are used.
"""
from contextlib import ExitStack
import re
import unittest
from unittest.mock import Mock, patch

from health_web.app import create_app, existing_assistant
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
from health_web.response_presentation import supported_leader
from health_web.turkish_nlp import extract


GI_MESSAGE = 'Dün geceden beri karnım ağrıyor, ishalim var, midem bulanıyor ve birkaç kez kustum.'
COLD_MESSAGE = 'Burnum akıyor. Hapşırma var. Boğazım ağrıyor ve öksürüyorum.'


def setUpModule():
    # Flask's in-process client needs no sockets. Fail any attempted network use,
    # including name resolution, instead of silently relying on internet access.
    global _network_guards
    _network_guards = ExitStack()
    try:
        for target in ('socket.create_connection', 'socket.getaddrinfo',
                       'socket.socket.connect', 'socket.socket.connect_ex'):
            _network_guards.enter_context(patch(
                target, side_effect=AssertionError('Network access is forbidden in offline regressions')))
    except BaseException:
        _network_guards.close()
        raise


def tearDownModule():
    _network_guards.close()


class StableChatRegressions(unittest.TestCase):
    def setUp(self):
        # Observe inputs without replacing the real adapter's assessment.
        self.engine = Mock(wraps=suggest)
        self.app = create_app(self.engine)
        self.app.testing = True
        self.client = self.app.test_client()
        bootstrap = self.client.get('/api/bootstrap')
        self.assertEqual(bootstrap.status_code, 200)
        self.csrf = bootstrap.get_json()['csrf_token']

    def send(self, text):
        response = self.client.post('/api/chat', json={'message': text},
                                    headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    @staticmethod
    def observations(result):
        return {item['id']: item['value'] for item in result['chat']['observations']}

    def assert_emergency_only(self, result):
        message = result['message']
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        self.assertFalse(message['is_diagnosis'])
        self.assertEqual(message['candidates'], [])
        self.assertEqual(message['questions'], [])
        self.assertIsNone(result['chat']['active_question'])
        self.assertFalse(message.get('departments'))
        for key in ('care', 'avoid', 'doctor'):
            self.assertFalse(message.get('recommendations', {}).get(key))
        titles = {section['title'] for section in message.get('sections', [])}
        self.assertNotIn('Hangi Bölüme Başvurmalısınız?', titles)
        self.assertNotIn('Size Önerilerim', titles)

    def assert_consistent_assessment(self, result):
        facts = self.observations(result)
        raw = suggest([k for k, v in facts.items() if v == 'var'],
                      negative=[k for k, v in facts.items() if v == 'yok'],
                      uncertain=[k for k, v in facts.items() if v == 'bilmiyorum'])
        message = result['message']
        self.assertEqual([c['disease'] for c in message['candidates']],
                         [c['disease'] for c in raw['candidates']])
        leader = supported_leader(raw.get('candidate_audit', []))
        self.assertEqual(message['presentation']['lead_condition'],
                         leader['disease'] if leader else None)
        if leader:
            self.assertIn(leader['display_name'], message['text'])
            self.assertIn('kesin tanı değildir', message['text'])
        else:
            self.assertIn('tek bir durumu', message['text'])
        self.assertFalse(message['is_diagnosis'])
        self.assertFalse(message['clinical_probability'])
        self.assertIsNone(re.search(r'\d+(?:[.,]\d+)?\s*%', message['text']))
        return raw

    def test_cold_symptoms_preserve_supported_possible_conditions(self):
        result = self.send(COLD_MESSAGE)
        facts = self.observations(result)
        for token in ('runny_nose', 'sneezing', 'sore_throat', 'cough'):
            self.assertEqual(facts[token], 'var')
        raw = self.assert_consistent_assessment(result)
        self.assertEqual(raw['status'], 'possible_conditions')
        self.assertTrue(raw['candidates'])
        self.assertLessEqual(result['chat']['followup_count'], 2)
        # A cold-like complaint does not oblige the system to pick a cold diagnosis.

    def test_four_gastrointestinal_symptoms_reach_existing_assessment(self):
        result = self.send(GI_MESSAGE)
        facts = self.observations(result)
        expected = {'abdominal_pain', 'diarrhoea', 'nausea', 'vomiting'}
        self.assertEqual({k for k, v in facts.items() if v == 'var'}, expected)
        self.engine.assert_called_once_with(sorted(expected), negative=[], uncertain=[],
                                            model_name='logistic_regression')
        raw = self.assert_consistent_assessment(result)
        gastro = next(item for item in raw['candidate_audit']
                      if item['disease'] == 'infectious gastroenteritis')
        self.assertEqual(gastro['compatibility'], 'supported')
        self.assertTrue({'diarrhoea', 'nausea', 'vomiting'} <= set(gastro['matched_symptoms']))
        self.assertFalse(any(q['id'] == 'noninfectious_exposure'
                             for q in result['message']['questions']))
        self.assertLessEqual(result['chat']['followup_count'], 2)

    def test_confirmed_chemical_exposure_preempts_model_and_routine_advice(self):
        result = self.send('Yanlışlıkla çamaşır suyu içtim. Midem bulanıyor ve kustum.')
        self.assert_emergency_only(result)
        self.engine.assert_not_called()
        self.assertIn('nasıl', result['message']['text'])

    def test_unclear_chemical_exposure_stays_in_safety_until_answered(self):
        first = self.send('Kimyasal maruziyet olabilir.')
        self.assertEqual(first['message']['status'], 'safety_clarification')
        self.assertTrue(first['message']['safety_pending'])
        self.assertEqual(first['chat']['active_question'], 'chemical_exposure')
        unclear = self.send('Emin değilim')
        self.assertEqual(unclear['message']['status'], 'safety_clarification')
        self.assertFalse(unclear['message'].get('departments'))
        self.assertEqual(unclear['chat']['followup_count'], 0)
        urgent = self.send('Evet')
        self.assert_emergency_only(urgent)
        self.assertNotIn('chemical_exposure', self.observations(urgent))
        self.engine.assert_not_called()

    def test_negative_chemical_answer_does_not_become_positive_feature(self):
        self.send('Kimyasal maruziyet olabilir.')
        result = self.send('Hayır')
        self.assertNotIn(result['message']['status'], ('emergency', 'out_of_scope'))
        self.assertNotIn('chemical_exposure', self.observations(result))
        self.assertFalse(result['message']['safety_pending'])

    def test_chest_pain_and_breathing_difficulty_are_immediately_urgent(self):
        for phrase in ('nefes almakta zorlanıyorum', 'nefes alamıyorum', 'nefesim daralıyor'):
            with self.subTest(phrase=phrase):
                # Each wording is checked from a fresh session, without old red flags.
                self.client = self.app.test_client()
                self.csrf = self.client.get('/api/bootstrap').get_json()['csrf_token']
                self.engine.reset_mock()
                result = self.send('Göğsüm ağrıyor ve ' + phrase + '.')
                self.assertEqual(self.observations(result)['chest_pain'], 'var')
                self.assert_emergency_only(result)
                self.assertEqual(result['chat']['followup_count'], 0)
                self.engine.assert_not_called()

    def test_denied_breathlessness_is_not_emergency_combination(self):
        result = self.send('Göğsüm ağrıyor. Nefes darlığım yok.')
        facts = self.observations(result)
        self.assertEqual(facts['chest_pain'], 'var')
        self.assertEqual(facts['breathlessness'], 'yok')
        self.assertNotEqual(result['message']['status'], 'emergency')
        self.assertNotIn('breathlessness', self.engine.call_args.args[0])
        self.assertIn('breathlessness', self.engine.call_args.kwargs['negative'])

    def test_negative_and_uncertain_symptoms_are_separate_model_inputs(self):
        result = self.send('Başım ağrıyor. Ateşim yok. Öksürmüyorum. Kusmadım. Bulantım var mı bilmiyorum.')
        facts = self.observations(result)
        self.assertEqual(facts['headache'], 'var')
        for token in ('fever', 'cough', 'vomiting'):
            self.assertEqual(facts[token], 'yok')
        self.assertEqual(facts['nausea'], 'bilmiyorum')
        positive = set(self.engine.call_args.args[0])
        negative = set(self.engine.call_args.kwargs['negative'])
        uncertain = set(self.engine.call_args.kwargs['uncertain'])
        self.assertFalse(positive & negative or positive & uncertain or negative & uncertain)
        self.assertTrue({'fever', 'cough', 'vomiting'} <= negative)
        self.assertIn('nausea', uncertain)

    def test_correction_replaces_existing_fact_without_duplication(self):
        self.send(GI_MESSAGE)
        result = self.send('Yanlış söyledim, kusmadım.')
        facts = self.observations(result)
        self.assertEqual(facts['vomiting'], 'yok')
        self.assertEqual(facts['diarrhoea'], 'var')
        self.assertEqual(sum(item['id'] == 'vomiting' for item in result['chat']['observations']), 1)
        self.assertNotIn('vomiting', self.engine.call_args.args[0])
        self.assertIn('vomiting', self.engine.call_args.kwargs['negative'])

    def test_repeated_complaints_do_not_increase_question_count_or_duplicate_facts(self):
        first = self.send(GI_MESSAGE)
        second = self.send(GI_MESSAGE)
        self.assertEqual(self.observations(first), self.observations(second))
        self.assertEqual(first['chat']['followup_count'], second['chat']['followup_count'])
        self.assertNotIn('Son sorumu yanıtlayabilir', second['message']['text'])
        self.assertEqual(second['message']['questions'], [])

    def test_final_care_doctor_and_department_sections_are_preserved(self):
        result = self.send(GI_MESSAGE)
        message = result['message']
        self.assertTrue(message['assessment_complete'])
        self.assertEqual(message['questions'], [])
        self.assertIsNone(result['chat']['active_question'])
        titles = {section['title'] for section in message['sections']}
        self.assertTrue({'Size Önerilerim', 'Ne Zaman Doktora Başvurmalısınız?',
                         'Hangi Bölüme Başvurmalısınız?'} <= titles)
        self.assertTrue(message['recommendations']['care'])
        self.assertTrue(message['recommendations']['doctor'])
        self.assertTrue(message['sources'])
        self.assertTrue(1 <= len(message['departments']) <= 2)
        positive = {k for k, v in self.observations(result).items() if v == 'var'}
        for department in message['departments']:
            self.assertTrue(set(department['matched_symptoms']) <= positive)
            self.assertTrue(department['sources'])
        care_text = [r['text'] for key in ('care', 'avoid')
                     for r in message['recommendations'][key]]
        self.assertEqual(len(care_text), len(set(care_text)))

    def test_emergency_after_final_assessment_still_preempts(self):
        self.send(GI_MESSAGE)
        self.engine.reset_mock()
        result = self.send('Göğsüm ağrıyor ve nefes almakta zorlanıyorum.')
        self.assert_emergency_only(result)
        self.engine.assert_not_called()

    def test_answered_normal_questions_are_not_asked_again(self):
        result = self.send(COLD_MESSAGE)
        answered = set()
        for _ in range(5):
            if result['message'].get('assessment_complete'):
                break
            questions = result['message']['questions']
            self.assertLessEqual(len(questions), 1)
            self.assertTrue(questions, 'Assessment must finish or provide a useful question')
            token = questions[0]['id']
            self.assertIsNotNone(token, 'Do not extend the scenario with generic open questions')
            self.assertNotIn(token, answered)
            self.assertNotIn(token, self.observations(result))
            answered.add(token)
            result = self.send('Hayır')
            self.assertEqual(self.observations(result)[token], 'yok')
        self.assertTrue(result['message']['assessment_complete'])
        self.assertLessEqual(result['chat']['followup_count'], 2)
        self.assertLessEqual(result['chat']['followup_count'], 5)


class StableAnswerRegressions(unittest.TestCase):
    def test_explanatory_safety_answers_preserve_yes_no_and_uncertainty(self):
        pending = 'persistent_sudden_chest_pain'
        cases = (
            ('Evet aniden başladı', 'var'),
            ('Evet, aniden başladı ve geçmiyor', 'var'),
            ('Hayır aniden başlamadı', 'yok'),
            ('Evet, aniden başlamadı', 'yok'),
            ('Evet galiba aniden başladı', 'bilmiyorum'),
            ('Emin değilim', 'bilmiyorum'),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(extract(text, pending)['facts'].get(pending), expected)

    def test_other_symptom_answer_does_not_answer_pending_question(self):
        parsed = extract('Hayır, ışık rahatsız etmiyor.', 'sensitivity_to_sound')
        self.assertEqual(parsed['facts']['sensitivity_to_light'], 'yok')
        self.assertNotIn('sensitivity_to_sound', parsed['facts'])

    def test_repeated_symptom_during_pending_question_is_not_a_new_fact(self):
        chat = new_conversation()
        chat['facts'] = {'headache': 'var', 'nausea': 'var'}
        chat['pending'] = 'sensitivity_to_sound'
        chat['asked'] = ['sensitivity_to_sound']
        chat['followup_count'] = 1
        chat['messages'].append(dict(role='assistant', questions=[dict(
            id='sensitivity_to_sound', text='Sese hassasiyet var mı?')]))
        engine = Mock(wraps=suggest)
        message = respond(chat, 'Başım ağrıyor. Hayır, ışık rahatsız etmiyor.',
                          engine, existing_assistant().EMERGENCY)
        self.assertEqual(chat['facts']['headache'], 'var')
        self.assertEqual(chat['facts']['sensitivity_to_light'], 'yok')
        self.assertNotIn('sensitivity_to_sound', chat['facts'])
        self.assertNotIn('Son sorumu yanıtlayabilir', message['text'])
        self.assertEqual(chat['asked'].count('sensitivity_to_sound'), 1)
        if chat['pending'] == 'sensitivity_to_sound':
            self.assertEqual(chat['followup_count'], 1)

    def test_explanatory_yes_to_existing_safety_question_preempts_model(self):
        chat = new_conversation()
        chat['facts'] = {'chest_pain': 'var'}
        chat['pending'] = 'persistent_sudden_chest_pain'
        chat['pending_safety'] = True
        chat['messages'].append(dict(role='assistant', status='safety_clarification',
            questions=[dict(id=chat['pending'], text='Göğüs ağrısı aniden başladı ve geçmiyor mu?')]))
        engine = Mock(side_effect=AssertionError('Emergency must bypass disease inference'))
        message = respond(chat, 'Evet aniden başladı', engine, existing_assistant().EMERGENCY)
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        self.assertEqual(message['questions'], [])
        engine.assert_not_called()


if __name__ == '__main__':
    unittest.main()
