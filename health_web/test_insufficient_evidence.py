"""Insufficient evidence, dizziness red flags and context retention; not clinical validation."""
import unittest
from unittest.mock import Mock
from health_web.conversation import new_conversation, respond
from health_web.model_102 import suggest
from health_web.assessment_policy import insufficient_evidence, nonspecific_only
from health_web import dizziness_safety

EXAMPLE = 'Aniden ayağa kalkınca başım dönüyor.'


def run(chat, answers, engine=suggest):
    messages = []
    for text in answers:
        messages.append(respond(chat, text, engine))
        if messages[-1].get('assessment_complete') or messages[-1]['status'] == 'emergency':
            break
    return messages


class PolicyTests(unittest.TestCase):
    def audit(self, *matched_sets):
        return dict(candidate_audit=[dict(disease='d%d' % i, compatibility='supported',
                                          matched_symptoms=list(m)) for i, m in enumerate(matched_sets)])

    def test_single_or_nonspecific_evidence_is_insufficient(self):
        self.assertTrue(insufficient_evidence(self.audit(['dizziness'])))
        self.assertTrue(insufficient_evidence(self.audit(['headache'])))
        self.assertTrue(insufficient_evidence(self.audit(['dizziness', 'nausea'])))
        self.assertTrue(nonspecific_only(self.audit(['dizziness'], ['nausea'])))

    def test_two_symptoms_with_one_specific_are_sufficient(self):
        self.assertFalse(insufficient_evidence(self.audit(['dizziness', 'trembling'])))
        self.assertFalse(insufficient_evidence(self.audit(['dizziness'], ['cough', 'fever'])))
        self.assertFalse(nonspecific_only(self.audit(['dizziness'], ['headache'])))

    def test_no_supported_candidate_keeps_existing_behaviour(self):
        self.assertFalse(insufficient_evidence(dict(candidate_audit=[])))
        self.assertFalse(nonspecific_only(dict(candidate_audit=[])))


class DizzinessConversationTests(unittest.TestCase):
    def test_example_ends_with_insufficient_information_not_a_candidate(self):
        chat = new_conversation()
        messages = run(chat, [EXAMPLE] + ['Hayır'] * 8)
        final = messages[-1]
        self.assertTrue(final['assessment_complete'])
        self.assertEqual(final['completion_reason'], 'insufficient_information')
        self.assertIn('yeterli bilgi bulunamadı', final['text'])
        self.assertNotIn('Kan şekeri düşüklüğü', final['text'])
        self.assertIsNone(final['presentation']['lead_condition'])
        # Only the general first point of contact; no candidate-derived department.
        self.assertIn([d['department'] for d in final.get('departments', [])], ([], ['Aile Hekimliği']))
        # No candidate name in any reply, including intermediate ones.
        for message in messages:
            self.assertEqual(message['candidates'], [], message['text'][:80])
        # Trigger and onset kept through the conversation and shown in the summary.
        self.assertEqual(chat['context'].get('positional_trigger'), 'standing_up')
        self.assertEqual(chat['context'].get('sudden_start'), 'var')
        self.assertIn('ayağa kalkınca', final['text'])
        self.assertIn('aniden', final['text'])

    def test_questions_are_distinct_limited_and_safety_follows_first_discriminator(self):
        chat = new_conversation()
        messages = run(chat, [EXAMPLE] + ['Hayır'] * 8)
        asked = [q['id'] for m in messages for q in m.get('questions', [])]
        self.assertEqual(len(asked), len(set(asked)))  # nothing asked twice
        self.assertEqual(asked.count(dizziness_safety.KEY), 1)
        # Step C: the grouped red-flag question is asked on the first turn, before any discriminator.
        self.assertEqual(asked.index(dizziness_safety.KEY), 0)
        self.assertEqual(asked[0], dizziness_safety.KEY)
        self.assertLessEqual(chat['followup_count'], 5)
        self.assertEqual(chat['followup_count'], len(asked) - 1)  # safety question not counted
        # The supported candidate's own documented discriminator is asked.
        self.assertIn('trembling', asked)

    def test_red_flag_yes_goes_to_emergency(self):
        chat = new_conversation()
        respond(chat, EXAMPLE, suggest)  # the red-flag question is asked first (step C)
        self.assertEqual(chat['pending'], dizziness_safety.KEY)
        engine = Mock(side_effect=AssertionError('Emergency must precede the model'))
        message = respond(chat, 'Evet', engine)
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        self.assertEqual(message['candidates'], [])
        self.assertEqual(chat['triage'][dizziness_safety.KEY], 'var')
        engine.assert_not_called()

    def test_red_flag_unknown_is_not_repeated_and_stays_visible(self):
        chat = new_conversation()
        respond(chat, EXAMPLE, suggest)  # the red-flag question is asked first (step C)
        message = respond(chat, 'Bilmiyorum', suggest)
        self.assertEqual(chat['triage'][dizziness_safety.KEY], 'bilmiyorum')
        self.assertIn('112', message['text'])
        messages = [message] + run(chat, ['Hayır'] * 6)
        asked = [q['id'] for m in messages for q in m.get('questions', [])]
        self.assertNotIn(dizziness_safety.KEY, asked)
        self.assertIn('emin olmadığınızı', messages[-1]['text'])

    def test_safety_and_context_are_never_model_inputs(self):
        engine = Mock(wraps=suggest)
        chat = new_conversation()
        run(chat, [EXAMPLE] + ['Hayır'] * 8, engine)
        self.assertTrue(engine.called)
        for call in engine.call_args_list:
            supplied = set(call.args[0]) | set(call.kwargs['negative']) | set(call.kwargs['uncertain'])
            self.assertNotIn(dizziness_safety.KEY, supplied)
            self.assertFalse(supplied & {'positional_trigger', 'sudden_start'})
        self.assertNotIn(dizziness_safety.KEY, chat['facts'])

    def test_existing_chest_emergency_keeps_priority(self):
        engine = Mock(side_effect=AssertionError('Emergency must precede the model'))
        message = respond(new_conversation(), 'Başım dönüyor ve göğsüm ağrıyor.', engine)
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        self.assertFalse(any(q.get('id') == dizziness_safety.KEY for q in message.get('questions', [])))
        engine.assert_not_called()

    def test_specific_evidence_still_shows_candidates(self):
        message = respond(new_conversation(), 'Boğazım ağrıyor, ateşim var ve öksürüyorum.', suggest)
        self.assertEqual(message['status'], 'possible_conditions')
        self.assertTrue(message['candidates'])

    def test_yes_to_documented_discriminator_reaches_existing_glucose_safety(self):
        chat = new_conversation()
        respond(chat, EXAMPLE, suggest)
        respond(chat, 'Hayır', suggest)  # merged dizziness/blood-sugar red-flag question (step C)
        self.assertEqual(chat['pending'], 'trembling')
        message = respond(chat, 'Evet', suggest)
        self.assertEqual(chat['facts']['trembling'], 'var')
        # Dizziness + trembling is the existing hypoglycaemia safety cluster; its red flags were
        # answered in the merged question, so the glucose sequence starts with the diabetes question.
        self.assertEqual(chat['triage']['hypo_red_flags'], 'yok')
        self.assertEqual(message['questions'][0]['id'], 'hypo_diabetes')


if __name__ == '__main__':
    unittest.main()
