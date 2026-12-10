"""POST /api/chat normalizes whitespace and invisible characters before evaluation.

Visually identical messages (double space, no-break space, zero-width characters)
must reach the same symptom matching as the plain message; newlines are kept.
"""
import unittest
from health_web.app import create_app

FREQUENT = 'Sık idrara çıkıyorum.'


class MessageNormalizationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(auth=False)
        self.client = self.app.test_client()
        self.token = self.client.get('/api/bootstrap').get_json()['csrf_token']

    def post(self, text):
        return self.client.post('/api/chat', json={'message': text}, headers={'X-CSRF-Token': self.token})

    def send(self, text):
        response = self.post(text)
        self.assertEqual(response.status_code, 200, text)
        return response.get_json()

    def assert_frequent_urination_question(self, text):
        reply = self.send(text)
        message = reply['message']
        self.assertNotEqual(message['status'], 'out_of_scope', repr(text))
        self.assertFalse(message.get('assessment_complete'), repr(text))
        self.assertEqual([q['id'] for q in message['questions']], ['fever'], repr(text))
        self.assertEqual(reply['chat']['followup_count'], 1)
        return reply

    def last_user_text(self, reply):
        return [m for m in reply['chat']['messages'] if m['role'] == 'user'][-1]['text']

    def test_plain_message_asks_fever(self):
        reply = self.assert_frequent_urination_question(FREQUENT)
        self.assertEqual(self.last_user_text(reply), FREQUENT)

    def test_double_space_matches_plain_message(self):
        reply = self.assert_frequent_urination_question('Sık  idrara   çıkıyorum.')
        self.assertEqual(self.last_user_text(reply), FREQUENT)

    def test_no_break_space_matches_plain_message(self):
        reply = self.assert_frequent_urination_question('Sık idrara çıkıyorum.')
        self.assertEqual(self.last_user_text(reply), FREQUENT)

    def test_zero_width_characters_are_removed(self):
        for text in ('Sık​ idrara çıkıyorum.', '﻿Sık idrara‍ çıkıyorum.',
                     'Sık idra­ra çıkıyorum.', 'Sık⁠ idrara çıkıyorum.'):
            with self.subTest(text=repr(text)):
                self.setUp()
                reply = self.assert_frequent_urination_question(text)
                self.assertEqual(self.last_user_text(reply), FREQUENT)

    def test_tabs_and_surrounding_whitespace(self):
        self.assert_frequent_urination_question('  \tSık\tidrara çıkıyorum.  ​')

    def observations(self, reply):
        return {o['id']: o['value'] for o in reply['chat']['observations']}

    def test_double_space_headache_is_recognised(self):
        reply = self.send('Başım  ağrıyor.')
        self.assertEqual(self.observations(reply).get('headache'), 'var')
        self.assertNotEqual(reply['message']['status'], 'clarification')

    def test_newlines_are_kept_for_sentence_splitting(self):
        reply = self.send('Başım  ağrıyor\nÖksürüyorum')
        observations = self.observations(reply)
        self.assertEqual(observations.get('headache'), 'var')
        self.assertEqual(observations.get('cough'), 'var')
        self.assertEqual(self.last_user_text(reply), 'Başım ağrıyor\nÖksürüyorum')

    def test_off_topic_is_still_refused(self):
        for text in ('Hava durumu nasıl?', 'Hava  durumu nasıl?'):
            with self.subTest(text=repr(text)):
                self.setUp()
                self.assertEqual(self.send(text)['message']['status'], 'out_of_scope')

    def test_empty_and_length_limits_unchanged(self):
        limit_error = 'Mesajınız 1–2000 karakter arasında olmalı.'
        for text in ('', '   ', '​ ﻿', '\n', 'a' * 2001):
            with self.subTest(text=repr(text[:10])):
                response = self.post(text)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['error'], limit_error)
        self.assertEqual(self.post('a' * 2000).status_code, 200)
        response = self.client.post('/api/chat', json={'message': 5}, headers={'X-CSRF-Token': self.token})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'], 'Lütfen bir mesaj yazın.')

    def test_response_shape_unchanged(self):
        reply = self.send(FREQUENT)
        self.assertEqual(set(reply), {'message', 'chat'})
        self.assertIn('questions', reply['message'])
        self.assertIn('messages', reply['chat'])


if __name__ == '__main__':
    unittest.main()
