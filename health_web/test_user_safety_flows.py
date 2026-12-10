"""Real-user flows; local model unchanged, safety must precede inference."""
import unittest
from unittest.mock import Mock
from urllib.parse import urlparse
from health_web.conversation import new_conversation, respond, snapshot
from health_web.model_102 import suggest
from health_web.turkish_nlp import extract
from health_web.response_presentation import advice_sections


class UserSafetyFlows(unittest.TestCase):
    def test_cough_variants_and_negation(self):
        for phrase in ('Öksürmeye başladım', 'Öksürüyorum', 'Öksürüğüm var'):
            self.assertEqual(extract(phrase)['facts'].get('cough'), 'var')
        for phrase in ('Öksürmeye başlamadım', 'Öksürmüyorum', 'Öksürüğüm yok'):
            self.assertEqual(extract(phrase)['facts'].get('cough'), 'yok')
        self.assertEqual(extract('Bir de ateşim çıktı ve öksürmeye başladım.')['facts'],
                         dict(fever='var', cough='var'))

    def test_respiratory_addition_and_correction(self):
        chat = new_conversation()
        respond(chat, 'Boğazım ağrıyor, burnum akıyor ve halsizim.', suggest)
        respond(chat, 'Bir de ateşim çıktı ve öksürmeye başladım.', suggest)
        message = respond(chat, 'Yanlış söyledim, ateşim yok.', suggest)
        for token in ('sore_throat', 'runny_nose', 'fatigue', 'cough'):
            self.assertEqual(chat['facts'][token], 'var')
        self.assertEqual(chat['facts']['fever'], 'yok')
        self.assertFalse(message['clinical_probability'])
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertTrue(message['sources'])
        self.assertTrue(all(urlparse(s['url']).scheme in ('https', 'http') for s in message['sources']))

    def test_abdominal_nausea_asks_location_without_inference(self):
        chat = new_conversation()
        message = respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        self.assertFalse(message['assessment_complete'])
        self.assertEqual(message['questions'][0]['context_key'], 'abdominal_pain_location')
        self.assertIsNone(message['presentation']['lead_condition'])
        self.assertNotIn('upper_abdominal_pain', chat['facts'])
        self.assertNotIn('lower_abdominal_pain', chat['facts'])

    def test_right_lower_movement_preempts_model_even_after_stop(self):
        for stop in (False, True):
            chat = new_conversation()
            respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
            if stop:respond(chat, 'bitir', suggest)
            engine = Mock(side_effect=AssertionError('Safety must bypass ranking'))
            message = respond(chat, 'Ağrı karnımın sağ alt tarafında, yürürken daha çok ağrıyor.', engine)
            self.assertEqual(message['status'], 'urgent_assessment')
            self.assertIn('gecikmeden', message['text'])
            self.assertIn('apandisit', message['text'])
            self.assertFalse(message['assessment_complete'])
            self.assertEqual(chat['triage']['right_lower_abdominal_pain'], 'var')
            self.assertEqual(chat['triage']['abdominal_movement_pain'], 'var')
            self.assertEqual(chat['facts']['nausea'], 'var')
            engine.assert_not_called()

    def test_severe_abdominal_pain_uses_112(self):
        chat = new_conversation()
        engine = Mock(side_effect=AssertionError('Emergency must bypass ranking'))
        message = respond(chat, 'Karnımda çok şiddetli ağrı var.', engine)
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        engine.assert_not_called()

    def test_other_body_pain_does_not_create_abdominal_severity(self):
        for phrase in ('Diş ağrım çok şiddetli.', 'Başım çok şiddetli ağrıyor.'):
            self.assertNotIn('severe_abdominal_pain', extract(phrase)['triage'])

    def test_short_location_and_uncertain_answers_keep_context(self):
        chat = new_conversation()
        respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        urgent = respond(chat, 'Sağ altta', suggest)
        self.assertEqual(urgent['status'], 'urgent_assessment')
        chat = new_conversation()
        respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        message = respond(chat, 'Bilmiyorum', suggest)
        self.assertEqual(chat['context']['abdominal_pain_location'], 'unknown')
        self.assertFalse(message['assessment_complete'])
        self.assertEqual(chat['facts'], dict(abdominal_pain='var', nausea='var'))

    def test_http_contract_has_links_and_consistent_completion(self):
        from health_web.app import create_app
        client = create_app().test_client()
        csrf = client.get('/api/bootstrap').json['csrf_token']
        def send(text):
            response = client.post('/api/chat', json=dict(message=text), headers={'X-CSRF-Token': csrf})
            self.assertEqual(response.status_code, 200)
            return response.json
        initial = send('Karnım ağrıyor ve midem bulanıyor.')
        self.assertFalse(initial['chat']['assessment_complete'])
        self.assertFalse(initial['message']['assessment_complete'])
        result = send('Ağrı karnımın sağ alt tarafında, yürürken daha çok ağrıyor.')
        self.assertEqual(result['message']['status'], 'urgent_assessment')
        self.assertFalse(result['chat']['assessment_complete'])
        self.assertFalse(result['message']['candidates'])
        self.assertTrue(all(s.get('url', '').startswith('https://') for s in result['message']['sources']))

    def test_negated_location_and_movement_do_not_trigger_urgent(self):
        chat = new_conversation()
        respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        message = respond(chat, 'Karnımın sağ alt tarafında ağrı yok. Yürürken ağrı artmıyor.', suggest)
        self.assertNotIn(message['status'], ('urgent_assessment', 'emergency'))
        self.assertEqual(chat['triage']['right_lower_abdominal_pain'], 'yok')
        self.assertEqual(chat['triage']['abdominal_movement_pain'], 'yok')

    def test_location_severity_onset_context_and_repeated_question(self):
        chat = new_conversation()
        first = respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        repeated = respond(chat, 'Karnım ağrıyor ve midem bulanıyor.', suggest)
        self.assertEqual(chat['followup_count'], 1)
        self.assertEqual(first['questions'], repeated['questions'])
        severity = respond(chat, 'Üstte', suggest)
        self.assertEqual(severity['questions'][0]['context_key'], 'abdominal_severity')
        onset = respond(chat, 'Hafif', suggest)
        self.assertEqual(onset['questions'][0]['context_key'], 'abdominal_onset')
        warning_question = respond(chat, 'İki gündür, yavaş yavaş başladı.', suggest)
        self.assertEqual(warning_question['questions'][0]['context_key'], 'abdominal_red_flags')
        respond(chat, 'Yok', suggest)
        self.assertEqual(chat['context']['abdominal_red_flags'], 'yok')
        self.assertEqual(chat['context']['abdominal_severity'], 'mild')
        self.assertLessEqual(chat['followup_count'], 5)

    def test_new_symptom_reopens_consistently(self):
        chat = new_conversation()
        respond(chat, 'Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.', suggest)
        respond(chat, 'Hayır', suggest)  # grouped fever red-flag question first (step C)
        respond(chat, 'Evet', suggest)
        self.assertTrue(chat['finalized'])
        message = respond(chat, 'Başım dönüyor.', suggest)
        if message['questions']:
            self.assertFalse(chat['finalized'])
            self.assertFalse(snapshot(chat)['assessment_complete'])
            self.assertFalse(message['assessment_complete'])

    def test_doctor_actions_merge_without_losing_thresholds(self):
        sections = advice_sections(dict(care=[], avoid=[], warnings=[dict(text='Bayılma varsa 112’yi arayın.')],
            doctor=[dict(text='Üç gün sürerse doktora başvurun.'),
                    dict(text='On gün düzelmezse doktora başvurun.')]))
        text = '\n'.join(s['text'] for s in sections)
        # 2026-12-09 (user decision): each recommendation keeps its own action on its own bullet.
        self.assertEqual(text.count('doktora başvurun'), 2)
        self.assertNotIn(';', text)
        for item in ('Üç gün', 'On gün', '112'):self.assertIn(item, text)


if __name__ == '__main__':unittest.main()
