"""Evidence-based completion regressions using the unchanged local model."""
import unittest
from unittest.mock import patch
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
from health_web.response_presentation import supported_leader, advice_sections


class FollowupCompletionTests(unittest.TestCase):
    def test_five_question_limit_with_remaining_discriminators(self):
        chat = new_conversation()
        tokens = ['cough', 'blocked_nose', 'sneezing', 'hoarse_voice', 'muscle_pain', 'fever']
        raw = dict(status='possible_conditions', candidates=[], questions=[], candidate_audit=[])
        with patch('health_web.conversation.useful_questions', return_value=[
                dict(symptom=t, text=t+'?') for t in tokens]):
            message = respond(chat, 'Boğazım ağrıyor', lambda *a, **k: raw)
            for _ in range(5):
                self.assertTrue(message['questions'])
                message = respond(chat, 'Yok', lambda *a, **k: raw)
        self.assertEqual(chat['followup_count'], 5)
        self.assertEqual(chat['asked'], tokens[:5])
        self.assertTrue(message['assessment_complete'])
        self.assertEqual(message['completion_reason'], 'question_limit')
        self.assertIsNone(chat['pending'])
        self.assertTrue(all(chat['facts'][t] == 'yok' for t in tokens[:5]))

    def test_example_continues_after_two_answers_and_stops_by_five(self):
        chat = new_conversation()
        message = respond(chat, 'Boğaz ağrısı ve bulantı var', suggest)
        asked = []
        for index in range(5):
            token = chat['pending']
            self.assertIsNotNone(token)
            self.assertNotIn(token, asked)
            asked.append(token)
            message = respond(chat, 'Var', suggest)
            if index == 1:
                self.assertFalse(message.get('assessment_complete', False))
                self.assertTrue(message['questions'])
            if message.get('assessment_complete'):
                break
        self.assertEqual(asked[:2], ['cough', 'blocked_nose'])
        self.assertTrue(message['assessment_complete'])
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertFalse(message['questions'])
        for token in ('sore_throat', 'nausea', 'cough', 'blocked_nose'):
            self.assertEqual(chat['facts'][token], 'var')

    def test_unknown_answer_is_preserved_and_not_reasked(self):
        chat = new_conversation()
        respond(chat, 'Boğaz ağrısı ve bulantı var', suggest)
        token = chat['pending']
        message = respond(chat, 'Bilmiyorum', suggest)
        self.assertEqual(chat['facts'][token], 'bilmiyorum')
        self.assertNotEqual(chat['pending'], token)
        self.assertNotIn(token, [q['id'] for q in message['questions']])

    def test_no_discriminators_finishes_without_filler_question(self):
        chat = new_conversation()
        raw = dict(status='possible_conditions', candidates=[], questions=[], candidate_audit=[])
        message = respond(chat, 'Boğazım ağrıyor', lambda *a, **k: raw)
        self.assertTrue(message['assessment_complete'])
        self.assertEqual(chat['followup_count'], 0)

    def test_uncovered_lower_rank_does_not_veto_documented_leader(self):
        top = dict(disease='a', compatibility='supported', matched_symptoms=['x', 'y'], model_rank=1)
        unknown = dict(disease='b', compatibility='not_covered', model_rank=20)
        self.assertEqual(supported_leader([top, unknown]), top)
        self.assertIsNone(supported_leader([dict(top, model_rank=21), unknown]))
        rival = dict(disease='c', compatibility='needs_clarification', matched_symptoms=['x', 'z'])
        self.assertIsNone(supported_leader([top, rival]))

    def test_advice_keeps_thresholds_and_deduplicates_across_sections(self):
        advice = dict(care=[dict(text='Dinlenin. Üç gün sürerse başvurun.')], avoid=[],
                      doctor=[dict(text='Üç gün sürerse başvurun. On gün sürerse tekrar başvurun.')],
                      warnings=[dict(text='Acil durumda 112’yi arayın.')])
        text = '\n'.join(s['text'] for s in advice_sections(advice))
        self.assertEqual(text.count('Üç gün sürerse başvurun.'), 1)
        self.assertIn('On gün sürerse tekrar başvurun.', text)
        self.assertIn('112', text)


if __name__ == '__main__':
    unittest.main()
