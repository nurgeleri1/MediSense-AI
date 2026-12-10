"""Round 7 (2026-12-09): general rules found in manual testing.

1 adjective forms of symptom nouns, 2 duration answers duration questions, 3 symptom-like messages
are clarified (not the information fallback), 4 chest burning in reflux context, 5 scalp wording,
6 doctor advice bullets.
"""
import unittest
try:
    from .turkish_nlp import extract, duration_answers, duration_question, duration_days
    from .health_scope import symptom_report
    from .turkish_nlp import fold
    from .response_presentation import advice_sections
    from .conversation import new_conversation, respond
    from .model_102 import suggest
except ImportError:
    from turkish_nlp import extract, duration_answers, duration_question, duration_days
    from health_scope import symptom_report
    from turkish_nlp import fold
    from response_presentation import advice_sections
    from conversation import new_conversation, respond
    from model_102 import suggest


def facts(text):
    return extract(text)['facts']


class AdjectiveForms(unittest.TestCase):
    def test_head_dependent_meaning(self):
        self.assertEqual(facts('kanlı balgam çıkarıyorum').get('blood_in_sputum'), 'var')
        self.assertEqual(facts('kanlı idrar yapıyorum').get('blood_in_urine'), 'var')
        self.assertEqual(facts('sulu dışkılama oluyor').get('diarrhoea'), 'var')
        self.assertEqual(facts('ateşli bir halsizlik var').get('fever'), 'var')

    def test_privative_denies(self):
        found = facts('balgamsız bir öksürüğüm var')
        self.assertEqual((found.get('cough'), found.get('sputum')), ('var', 'yok'))
        self.assertNotIn('thirst', facts('susuz kaldım'))

    def test_negation_and_uncertainty(self):
        self.assertEqual(facts('balgamlı öksürüğüm yok').get('sputum'), 'yok')
        self.assertEqual(facts('galiba balgamlı öksürüyorum').get('sputum'), 'bilmiyorum')

    def test_not_for_others_or_past(self):
        self.assertNotIn('fever', facts('geçen yıl ateşli bir hastalık geçirdim'))


class Duration(unittest.TestCase):
    def test_span(self):
        self.assertEqual(duration_days(['1 haftadir']), (7, 14))
        self.assertEqual(duration_days(['aylardir'])[0], 90)

    def test_short_duration_denies_pure_duration_anchor(self):
        self.assertEqual(duration_answers({'cough': 'var'}, ['1 haftadir']), {'persistent_respiratory': 'yok'})
        self.assertEqual(duration_answers({'cough': 'var'}, ['4 aydir']), {'persistent_respiratory': 'var'})
        self.assertEqual(duration_answers({'cough': 'var'}, ['haftalardir']), {})

    def test_recurrent_anchor_is_not_denied_but_reworded(self):
        self.assertNotIn('persistent_back_pain', duration_answers({'lower_back_pain': 'var'}, ['2 gundur']))
        self.assertIn('tekrar', duration_question('persistent_back_pain', ['2 gundur']))
        self.assertIn('3 aydan uzun', duration_question('persistent_respiratory', []))

    def test_not_asked_in_chat(self):
        chat = new_conversation()
        respond(chat, '1 haftadır balgamlı öksürüğüm var', suggest)
        self.assertEqual(chat['facts'].get('persistent_respiratory'), 'yok')
        self.assertNotIn('Uzun süredir devam eden', chat['messages'][-1]['text'])


class SymptomLikeMessages(unittest.TestCase):
    def test_reports(self):
        for text in ('oğlumun karnı şişti', 'bacağım tuhaf oldu', 'midem kazınıyor', 'kendimi garip hissediyorum'):
            self.assertTrue(symptom_report(fold(text)), text)

    def test_questions_and_general_topics(self):
        for text in ('Kolesterol nedir?', 'karın ağrısı neden olur', 'göz sağlığı için öneriler',
                     'kafam ağrırsa ne yapmalıyım'):
            self.assertFalse(symptom_report(fold(text)), text)

    def test_reply_is_clarification_with_area_question(self):
        chat = new_conversation()
        message = respond(chat, 'çocuğumun kafasında bir şey çıktı', suggest)
        self.assertEqual(message['status'], 'clarification')
        self.assertIn('anlayamadım', message['text'])
        self.assertIn('saçlı deride', message['questions'][0]['text'])


class ChestBurning(unittest.TestCase):
    def test_reflux_context(self):
        self.assertEqual(facts('yatınca göğsüm yanıyor').get('heartburn'), 'var')
        found = facts('yemekten sonra göğsüm yanıyor yemek geri geliyor')
        self.assertEqual((found.get('heartburn'), found.get('regurgitation')), ('var', 'var'))

    def test_warning_context_keeps_chest_pain(self):
        for text in ('yemekten sonra göğsüm yanıyor koluma vuruyor', 'koşunca göğsümde yanma oluyor', 'göğsüm yanıyor'):
            found = facts(text)
            self.assertEqual(found.get('burning_chest_pain'), 'var', text)
            self.assertNotIn('heartburn', found, text)

    def test_later_sweating_is_still_emergency(self):
        chat = new_conversation()
        respond(chat, 'yemekten sonra göğsüm yanıyor', suggest)
        self.assertEqual(respond(chat, 'şimdi de terliyorum', suggest)['status'], 'emergency')


class Scalp(unittest.TestCase):
    def test_scalp_words(self):
        self.assertEqual(facts('kafamda kel alanlar çıktı').get('scalp_bald_patch'), 'var')
        self.assertEqual(facts('kafasında saçsız yerler var').get('scalp_bald_patch'), 'var')
        self.assertEqual(facts('kafam pul pul oldu').get('flaky_scalp'), 'var')
        self.assertEqual(facts('kepeğim var').get('flaky_scalp'), 'var')


class DoctorBullets(unittest.TestCase):
    def test_separate_and_deduplicated(self):
        records = [{'text': 'Öksürük üç haftadan uzun sürerse, kanlı balgam veya göğüs ağrısı varsa doktora başvurun.'},
                   {'text': 'Ateş üç günden uzun sürerse doktora başvurun.'},
                   {'text': 'Öksürük üç haftayı aşıyorsa, kanlı balgam veya göğüs ağrısı varsa gecikmeden doktora başvurun.'}]
        section = next(s for s in advice_sections({'doctor': records}) if s['title'].startswith('Ne Zaman'))
        items = section['text'].split('\n')
        self.assertEqual(len(items), 2)
        self.assertNotIn('; ', section['text'])
        self.assertIn('gecikmeden', items[0])

    def test_different_thresholds_are_kept(self):
        records = [{'text': 'Ateş üç günden uzun sürerse doktora başvurun.'},
                   {'text': 'Ateş beş günden uzun sürerse doktora başvurun.'}]
        section = next(s for s in advice_sections({'doctor': records}) if s['title'].startswith('Ne Zaman'))
        self.assertEqual(len(section['text'].split('\n')), 2)


if __name__ == '__main__':
    unittest.main()


class DurationOnlyForReportedComplaint(unittest.TestCase):
    """2026-12-09 user decision: a duration answers an anchor only for a complaint the user reported."""

    def test_reported_abdominal_pain(self):
        chat = new_conversation()
        respond(chat, '2 gündür karnım ağrıyor', suggest)
        self.assertEqual(chat['facts'].get('pain_over_half_hour'), 'var')

    def test_confirmed_abdominal_pain_does_not_take_the_diarrhoea_duration(self):
        chat = new_conversation()
        respond(chat, '2 gündür ishalim var', suggest)
        respond(chat, 'hayır', suggest)  # grouped diarrhoea safety question
        chat['pending'] = 'abdominal_pain'
        chat.pop('active_followup', None)
        chat['messages'][-1]['questions'] = [{'id': 'abdominal_pain', 'text': 'Karın ağrısı var mı?'}]
        respond(chat, 'evet', suggest)
        self.assertEqual(chat['facts'].get('abdominal_pain'), 'var')
        self.assertNotIn('pain_over_half_hour', chat['facts'])

    def test_function_level(self):
        facts = {'abdominal_pain': 'var'}
        self.assertEqual(duration_answers(facts, ['2 gundur'], reported=set()), {})
        self.assertEqual(duration_answers(facts, ['2 gundur'], reported={'abdominal_pain'}),
                         {'pain_over_half_hour': 'var'})


class NoWarningConditionLost(unittest.TestCase):
    """2026-12-09: removing a repeated recommendation never drops a condition of its own."""

    def doctor_texts(self):
        import json, os
        here = os.path.dirname(os.path.abspath(__file__))
        rules = json.load(open(os.path.join(here, 'health_recommendations.json'), encoding='utf-8'))['rules']
        texts = [r['text'] for r in rules if r['category'] == 'doctor']
        try:
            from .medical_information import knowledge
        except ImportError:
            from medical_information import knowledge
        texts += [e['doctor'] for e in knowledge()['conditions'].values() if e.get('doctor')]
        return list(dict.fromkeys(texts))

    def test_every_condition_of_every_record_survives(self):
        try:
            from .response_presentation import conditions, covered
        except ImportError:
            from response_presentation import conditions, covered
        texts = self.doctor_texts()
        self.assertGreater(len(texts), 10)
        # All records together (the hardest case) and each pair in both orders.
        batches = [texts] + [[a, b] for a in texts for b in texts if a != b]
        for batch in batches:
            section = next(s for s in advice_sections({'doctor': [{'text': t} for t in batch]})
                           if s['title'].startswith('Ne Zaman'))
            for text in batch:
                for condition in conditions(text):
                    self.assertTrue(covered(condition, section['text']), (condition, section['text']))

    def test_cough_example_keeps_rapid_worsening(self):
        records = [{'text': 'Öksürük üç haftadan uzun sürerse, hızla kötüleşirse veya kanlı balgam, göğüs ağrısı ya da '
                            'solunum güçlüğü eşlik ederse sağlık değerlendirmesi alın.'},
                   {'text': 'Öksürük üç haftayı aşıyorsa, kanlı balgam, göğüs ağrısı veya nefes darlığı varsa '
                            'gecikmeden sağlık değerlendirmesi alın.'}]
        section = next(s for s in advice_sections({'doctor': records}) if s['title'].startswith('Ne Zaman'))
        self.assertEqual(len(section['text'].split('\n')), 1)
        for part in ('hızla kötüleşirse', 'solunum güçlüğü', 'gecikmeden'):
            self.assertIn(part, section['text'])
