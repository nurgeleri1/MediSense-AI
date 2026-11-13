"""Question identity and remote-rival selection regressions."""
import unittest
from unittest.mock import patch
from health_web.conversation import new_conversation, respond
from health_web.mapping_102 import CLARIFICATIONS
from health_web.model_102 import suggest
from health_web.response_presentation import useful_questions


class QuestionCounterTests(unittest.TestCase):
    def test_repeated_location_prompt_keeps_counter_and_question(self):
        chat = new_conversation()
        chat['facts'] = {'abdominal_pain': 'var'}
        chat['followup_count'] = 1
        question = dict(id=None, text=CLARIFICATIONS['abdominal_pain'],
                        context_key='abdominal_pain_location')
        chat['messages'].append(dict(role='assistant', questions=[question]))
        raw = dict(status='possible_conditions', candidates=[], questions=[])
        with patch('health_web.conversation.useful_questions', return_value=[
                dict(symptom='lower_abdominal_pain', text='Alt karın ağrısı var mı?')]):
            for _ in range(2):
                message = respond(chat, 'Karnım ağrıyor', lambda *a, **k: raw)
                self.assertEqual(message['questions'], [question])
                self.assertEqual(chat['followup_count'], 1)

    def test_pending_symptom_cannot_be_replaced_by_mapping_question(self):
        chat = new_conversation()
        chat['facts'] = {'sore_throat': 'var'}
        chat['pending'] = 'cough'
        chat['asked'] = ['cough']
        chat['followup_count'] = 1
        question = dict(id='cough', text='Öksürüyor musunuz?')
        chat['messages'].append(dict(role='assistant', questions=[question]))
        raw = dict(status='possible_conditions', candidates=[], questions=[],
                   mapping_clarifications=[CLARIFICATIONS['runny_nose']])
        with patch('health_web.conversation.useful_questions', return_value=[
                dict(symptom='cough', text=question['text'])]):
            message = respond(chat, 'Boğazım ağrıyor', lambda *a, **k: raw)
        self.assertEqual(message['questions'], [question])
        self.assertEqual(chat['followup_count'], 1)
        self.assertEqual(chat['pending'], 'cough')

    def test_gi_remote_questions_do_not_expand_explained_shortlist(self):
        positive = ['abdominal_pain', 'diarrhoea', 'nausea', 'vomiting']
        self.assertEqual(useful_questions(suggest(positive), positive, [], []), [])
        respiratory = ['sore_throat', 'nausea', 'cough', 'blocked_nose']
        self.assertIn('regurgitation', [q['symptom'] for q in useful_questions(
            suggest(respiratory), respiratory, [], [])])


if __name__ == '__main__':unittest.main()
