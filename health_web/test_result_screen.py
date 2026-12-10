"""Result screen (2026-12-09): leader-first doctor advice, appointment urgency, situation context."""
import json
import unittest
from pathlib import Path

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from .health_recommendations import recommend
    from .final_assessment import urgency
    from . import doctor_assessment, turkish_nlp, unrecognized
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    from health_recommendations import recommend
    from final_assessment import urgency
    import doctor_assessment, turkish_nlp, unrecognized

HERE = Path(__file__).resolve().parent
ANEMIA = 'sürekli yorgunum merdiven çıkınca nefes nefese kalıyorum yüzüm soluk'


def play(first, reply='hayır', limit=14):
    chat = new_conversation()
    message = respond(chat, first, suggest)
    turns = 0
    while (turns < limit and not message.get('assessment_complete') and message.get('questions')
           and message['status'] not in ('emergency', 'urgent_assessment')):
        message = respond(chat, reply, suggest)
        turns += 1
    return chat, message


class AnemiaExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat, cls.message = play(ANEMIA)

    def test_anemia_leads(self):
        self.assertEqual(self.message['presentation']['lead_condition'], 'iron deficiency anemia')

    def test_no_other_candidates_doctor_warnings(self):
        text = self.message['text']
        self.assertNotIn('Zatürre olasılığı', text)
        self.assertNotIn('astım tedavisi', text)

    def test_urgency_is_appointment(self):
        self.assertEqual(self.message['urgency'], 'appointment')
        self.assertIn('Aciliyet: Doktor randevusu alın', self.message['text'])
        self.assertNotIn('Evde izlem', self.message['text'])

    def test_exertion_is_context_not_unclear(self):
        first = respond(new_conversation(), ANEMIA, suggest)
        self.assertNotIn('anlayamadım', first['text'])
        self.assertEqual(self.chat['context'].get('exertional'), 'var')
        self.assertEqual(self.chat['context'].get('exertional_symptoms'), 'breathlessness')
        self.assertIn('nefes darlığı: eforla ortaya çıkıyor', self.message['text'].lower())


class LeaderFirstDoctorAdvice(unittest.TestCase):
    FACTS = {'fatigue': 'var', 'breathlessness': 'var', 'pale_skin': 'var'}
    CANDIDATES = [{'disease': 'iron deficiency anemia'}, {'disease': 'pneumonia'}, {'disease': 'asthma'}]

    def test_without_leader_all_candidates_contribute(self):
        doctor = recommend(self.FACTS, self.CANDIDATES)['doctor']
        self.assertTrue(any('Zatürre' in d['text'] for d in doctor))

    def test_leader_drops_other_candidates_items(self):
        doctor = recommend(self.FACTS, self.CANDIDATES, leader='iron deficiency anemia')['doctor']
        self.assertFalse(any('Zatürre' in d['text'] or 'astım' in d['text'] for d in doctor))

    def test_leader_items_come_first(self):
        facts = {'cough': 'var', 'fever': 'var', 'breathlessness': 'var'}
        doctor = recommend(facts, [{'disease': 'pneumonia'}, {'disease': 'asthma'}], leader='pneumonia')['doctor']
        self.assertIn('Zatürre', doctor[0]['text'])
        self.assertFalse(any('astım' in d['text'] for d in doctor))
        # Symptom-based advice (cough) still shown: it matches a reported symptom.
        self.assertTrue(any('Öksürük' in d['text'] for d in doctor))

    def test_safety_warnings_never_filtered(self):
        facts = {'palpitations': 'var', 'fatigue': 'var'}
        with_leader = recommend(facts, [{'disease': 'iron deficiency anemia'}, {'disease': 'panic disorder'}],
                                leader='iron deficiency anemia')
        without = recommend(facts, [{'disease': 'iron deficiency anemia'}, {'disease': 'panic disorder'}])
        self.assertEqual([w['text'] for w in with_leader['warnings']], [w['text'] for w in without['warnings']])

    def test_leader_specific_rule_kept_for_leader(self):
        facts = {'heartburn': 'var'}
        cands = [{'disease': 'gastroesophageal reflux disease (gerd)'}, {'disease': 'esophagitis'}]
        ids = [d['id'] for d in recommend(facts, cands, leader='gastroesophageal reflux disease (gerd)')['doctor']]
        self.assertIn('reflux_help', ids)
        ids = [d['id'] for d in recommend(facts, cands, leader='esophagitis')['doctor']]
        self.assertNotIn('reflux_help', ids)


class AppointmentUrgency(unittest.TestCase):
    def chat(self, **facts):
        return {'facts': facts, 'triage': {}, 'durations': []}

    def test_listed_leaders_get_appointment(self):
        for disease in ('iron deficiency anemia', 'rheumatoid arthritis', 'chronic obstructive pulmonary disease (copd)'):
            self.assertEqual(urgency(self.chat(fatigue='var'), False, (), disease), 'appointment', disease)

    def test_conditional_pages_stay_home(self):
        for disease in ('common cold', 'tension headache', 'acne', None):
            self.assertEqual(urgency(self.chat(fatigue='var'), False, (), disease), 'home', disease)

    def test_higher_levels_are_not_lowered(self):
        chat = self.chat(fever='var')
        cands = [{'disease': 'pyelonephritis', 'compatibility': 'supported'}]
        self.assertEqual(urgency(chat, False, cands, 'pyelonephritis'), 'today')

    def test_dentist_wording(self):
        self.assertIn('Diş hekiminden randevu', doctor_assessment.text('dental caries'))

    def test_every_listed_disease_exists_and_has_a_dated_source(self):
        names = {c['disease'] for c in json.loads((HERE / 'conditions_102.json').read_text(encoding='utf-8'))['conditions']}
        self.assertEqual(set(doctor_assessment.CONDITIONS) - names, set())
        self.assertEqual(doctor_assessment.CHECKED_ON, '2026-12-09')
        for disease, (who, url, quote) in doctor_assessment.CONDITIONS.items():
            self.assertIn(who, ('doctor', 'dentist'))
            self.assertTrue(url.startswith('https://'), disease)
            self.assertTrue(quote, disease)

    def test_rheumatoid_arthritis_conversation(self):
        _, message = play('sabahları ellerimde ve parmak eklemlerimde tutukluk var, eklemlerim şişiyor ve ağrıyor')
        if message['presentation'].get('lead_condition') == 'rheumatoid arthritis':
            self.assertEqual(message['urgency'], 'appointment')
        # The situation word is never part of the "anlayamadım" quote.
        first = respond(new_conversation(), 'sabahları ellerimde ve parmak eklemlerimde tutukluk var', suggest)
        self.assertNotIn('“sabahları', first['text'])


class SituationContext(unittest.TestCase):
    CASES = [
        ('merdiven çıkınca nefesim daralıyor', 'exertional', 'breathlessness'),
        ('yürürken bacağım ağrıyor', 'exertional', 'leg_pain'),
        ('koşunca göğsüm sıkışıyor', 'exertional', 'chest_tightness'),
        ('yatınca öksürüyorum', 'lying_trigger', 'cough'),
        ('yemekten sonra midem yanıyor', 'worse_after_meals', 'heartburn'),
        ('sabahları başım ağrıyor', 'morning_pattern', 'headache'),
        ('geceleri öksürüyorum', 'night_pattern', 'cough'),
        ('nefesim daralıyor yürürken, öksürüğüm de var', 'exertional', 'breathlessness'),
    ]

    def test_recorded_with_its_complaint(self):
        for text, key, token in self.CASES:
            parsed = turkish_nlp.extract(text)
            self.assertEqual(parsed['context'].get(key), 'var', text)
            self.assertEqual(parsed['context'].get(key + '_symptoms'), token, text)
            self.assertIn(token, parsed['facts'], text)

    def test_never_a_symptom_fact(self):
        parsed = turkish_nlp.extract('merdiven çıkınca nefesim daralıyor')
        self.assertEqual(set(parsed['facts']), {'breathlessness'})

    def test_not_quoted_back_as_unclear(self):
        for text in [c[0] for c in self.CASES] + [ANEMIA, 'yemek yiyince karnım ağrıyor',
                                                 'sırt üstü yatınca öksürüğüm artıyor']:
            parsed = turkish_nlp.extract(text)
            self.assertIsNone(unrecognized.note(text, parsed), text)
            self.assertNotIn('anlayamadım', respond(new_conversation(), text, suggest)['text'], text)

    def test_real_unknown_words_still_quoted(self):
        # A real unknown run next to a situation word is still quoted back.
        text = 'sabahları başım ağrıyor ayrıca kulaklarımda garip tıkırdama sesleri duyuyorum'
        parsed = turkish_nlp.extract(text)
        part = unrecognized.leftover(text, dict(parsed, context={}))
        self.assertIsNotNone(part)
        self.assertNotIn('sabahları', part)

    def test_shown_in_result(self):
        _, message = play('yatınca öksürüyorum')
        if message.get('assessment_complete'):
            self.assertIn('öksürük: yatınca ortaya çıkıyor', message['text'].lower())


if __name__ == '__main__':
    unittest.main()
