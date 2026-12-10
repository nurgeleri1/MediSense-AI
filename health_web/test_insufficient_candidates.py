"""Candidate names are withheld from the API while the evidence is insufficient.

The side panel (static/app.js renderConditions) lists the `candidates` of the latest
assistant message that has any, so intermediate replies must not carry names either.
"""
import unittest
from health_web.app import create_app
from health_web.conversation import new_conversation, respond
from health_web.mapping_102 import DISEASE_LABELS
from health_web.model_102 import suggest


def run(turns):
    chat = new_conversation()
    return chat, [respond(chat, text, suggest) for text in turns]


class InsufficientEvidenceCandidateTests(unittest.TestCase):
    def test_single_symptom_reply_has_no_candidates_but_asks(self):
        chat, (message,) = run(['Başım ağrıyor.'])
        self.assertEqual(message['status'], 'possible_conditions')
        self.assertEqual(message['candidates'], [])
        self.assertTrue(message['questions'])
        self.assertFalse(message.get('assessment_complete'))

    def test_names_never_return_through_completion_and_after(self):
        chat, messages = run(['Başım ağrıyor.'] + ['Hayır'] * 7)
        final = next(m for m in messages if m.get('assessment_complete'))
        self.assertEqual(final['completion_reason'], 'insufficient_information')
        for message in messages:
            self.assertEqual(message['candidates'], [], message['text'][:80])
        self.assertEqual(chat['last_public_candidates'], [])
        stored = [m for m in chat['messages'] if m['role'] == 'assistant']
        self.assertTrue(all(not m.get('candidates') for m in stored))

    def test_intermediate_text_names_no_condition(self):
        # Sourced care sections (e.g. "Migren benzeri bir atakta …") are advice, not a
        # candidate list; only the assessment text outside them is checked.
        names = set(DISEASE_LABELS.values())
        chat, messages = run(['Başım ağrıyor.', 'Hayır', 'Hayır'])
        for message in messages:
            self.assertFalse(message.get('assessment_complete'))
            text = message['text']
            for section in message.get('sections', []):
                text = text.replace(section['block'], '')
            for name in names:
                self.assertNotIn(name, text)


class SufficientEvidenceCandidateTests(unittest.TestCase):
    def test_intermediate_candidates_kept_when_evidence_suffices(self):
        chat, (message,) = run(['Ateşim var ve öksürüyorum'])
        self.assertFalse(message.get('assessment_complete'))
        self.assertEqual([c['display_name'] for c in message['candidates']],
                         ['Grip', 'Zatürre', 'Soğuk algınlığı'])

    def test_final_candidates_kept_when_evidence_suffices(self):
        for text, first in (('Başım ağrıyor ve midem bulanıyor', 'Migren'),
                            ('Boğazım ağrıyor ve yutkunurken ağrım var', 'Streptokokal boğaz enfeksiyonu')):
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertTrue(message['assessment_complete'])
                self.assertEqual(message['completion_reason'], 'sufficient_information')
                self.assertEqual(message['candidates'][0]['display_name'], first)


class SafetyFlowsUnchangedTests(unittest.TestCase):
    def test_dizziness_flow_still_has_no_candidates(self):
        chat, messages = run(['Başım dönüyor', 'Hayır', 'Hayır'])
        for message in messages:
            self.assertEqual(message['status'], 'need_more_information')
            self.assertEqual(message['candidates'], [])

    def test_chest_pain_emergency_unchanged(self):
        chat, (message,) = run(['Göğsüm ağrıyor ve terliyorum'])
        self.assertEqual(message['status'], 'emergency')
        self.assertEqual(message['candidates'], [])
        self.assertIn('112', message['text'])


class ApiCandidateFieldTests(unittest.TestCase):
    """The panel reads `candidates` from the API; check the same flows over HTTP."""
    def chat(self, turns):
        app = create_app(auth=False)
        client = app.test_client()
        token = client.get('/api/bootstrap').get_json()['csrf_token']
        replies = [client.post('/api/chat', json={'message': t}, headers={'X-CSRF-Token': token}).get_json()
                   for t in turns]
        return replies

    def panel_names(self, messages):
        # Same source search as static/app.js renderConditions().
        for message in reversed(messages):
            if message['role'] != 'assistant': continue
            if message.get('status') == 'emergency': return None
            if message.get('candidates'):
                return [c.get('display_name') or c['disease'] for c in message['candidates']]
        return []

    def test_insufficient_flow_leaves_panel_empty(self):
        replies = self.chat(['Başım ağrıyor.'] + ['Hayır'] * 5)
        # Completes on the fourth "Hayır"; the fifth is a reply after completion.
        self.assertTrue(any(r['message'].get('assessment_complete') for r in replies))
        for reply in replies:
            self.assertEqual(reply['message']['candidates'], [])
            self.assertEqual(self.panel_names(reply['chat']['messages']), [])

    def test_sufficient_flow_still_fills_panel(self):
        replies = self.chat(['Ateşim var ve öksürüyorum'])
        self.assertEqual(self.panel_names(replies[-1]['chat']['messages']),
                         ['Grip', 'Zatürre', 'Soğuk algınlığı'])


if __name__ == '__main__':
    unittest.main()
