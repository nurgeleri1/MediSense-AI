"""Symptoms and red flags in messages that mention a medicine (2026-12).

Any drug answer (also "unknown product") must not swallow explicitly reported symptoms: they
go through the normal safety/assessment flow with the drug text in front. Red flags still win.
"""
import unittest

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from .turkish_nlp import extract
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    from turkish_nlp import extract


def first(text):
    chat = new_conversation()
    return chat, respond(chat, text, suggest)


class DrugMentionTests(unittest.TestCase):
    def test_symptoms_after_a_new_medicine_are_assessed(self):
        chat, message = first('yeni başladığım ilaçtan sonra karnım kramp yapıyor, midem bulanıyor')
        self.assertEqual(chat['facts'].get('abdominal_cramps'), 'var')
        self.assertEqual(chat['facts'].get('nausea'), 'var')
        self.assertNotIn(message['status'], ('drug_unknown', 'drug_information'))
        self.assertIn('Bulantı', message['text'])
        self.assertNotIn('anlayamadım', message['text'])

    def test_allergic_reaction_after_medicine_is_emergency(self):
        _, message = first('ilacı içtikten sonra dudaklarım şişti nefes alamıyorum')
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])

    def test_red_flag_with_medicine_is_not_hidden(self):
        _, message = first('ilaç içtikten sonra göğsüm ağrıyor')
        self.assertIn(message['status'], ('safety_clarification', 'emergency'))
        _, message = first('ilacımı aldım, sol kolum uyuştu')
        self.assertEqual(message['status'], 'emergency')

    def test_symptom_with_a_known_drug_is_recorded(self):
        chat, _ = first('parasetamol aldım ama başım hâlâ ağrıyor')
        self.assertEqual(chat['facts'].get('headache'), 'var')

    def test_drug_question_without_symptoms_is_unchanged(self):
        _, message = first('parasetamol ne işe yarar')
        self.assertEqual(message['status'], 'drug_information')

    def test_persistence_fillers_in_headache(self):
        for text in ('başım hâlâ ağrıyor', 'başım yine ağrıyor', 'kafam sürekli ağrıyor'):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'].get('headache'), 'var')


if __name__ == '__main__':
    unittest.main()
