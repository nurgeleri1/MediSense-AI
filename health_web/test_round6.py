"""Round 6 (2026-12-08): negation scope in lists, red flags next to a denial, food context,
single-specific-sign results, "Erkek misiniz?" and black-stool triage (NHS -> Türkiye levels)."""
import unittest

try:
    from .turkish_nlp import extract
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from . import general_questions, red_flags
except ImportError:
    from turkish_nlp import extract
    from conversation import new_conversation, respond
    from model_102 import suggest
    import general_questions, red_flags


def facts(text):
    return extract(text)['facts']


def play(text, answer='hayır', turns=12):
    chat = new_conversation()
    message = respond(chat, text, suggest)
    asked = [q.get('id') for q in message.get('questions', [])]
    for _ in range(turns):
        if message.get('assessment_complete') or message['status'] in ('emergency', 'urgent_assessment'):
            break
        if not message.get('questions'):
            break
        message = respond(chat, answer, suggest)
        asked += [q.get('id') for q in message.get('questions', [])]
    return chat, message, asked


class NegationScope(unittest.TestCase):
    """A denial negates only its own item, never earlier list items that have their own 'var'."""

    CASES = {
        'ishal ve bulantım var ateşim yok': dict(diarrhoea='var', nausea='var', fever='yok'),
        'ishal, bulantı var ama ateş yok': dict(diarrhoea='var', nausea='var', fever='yok'),
        'ateşim yok ama ishal ve bulantım var': dict(diarrhoea='var', nausea='var', fever='yok'),
        'ishalim var bulantım yok': dict(diarrhoea='var', nausea='yok'),
        'ishal ve bulantı yok': dict(diarrhoea='yok', nausea='yok'),
        'ne ishal ne bulantı var': dict(diarrhoea='yok', nausea='yok'),
        'koku alamıyorum ama ateşim yok': dict(loss_of_smell='var', fever='yok'),
        'başım ağrıyor ateşim yok öksürüğüm var': dict(headache='var', fever='yok', cough='var'),
    }

    def test_each_item_keeps_its_own_polarity(self):
        for text, expected in self.CASES.items():
            with self.subTest(text=text):
                got = facts(text)
                for token, value in expected.items():
                    self.assertEqual(got.get(token), value, got)

    def test_reported_case_reads_diarrhoea_as_present(self):
        got = facts('yediğim bi şey dokundu galiba sabahtan beri ishal ve bulantım var ateşim yok')
        self.assertEqual((got.get('diarrhoea'), got.get('nausea'), got.get('fever')), ('var', 'var', 'yok'))


class RedFlagsNextToDenial(unittest.TestCase):
    def test_chest_pain_with_sweating_is_emergency(self):
        _, message, _ = play('göğsüm ağrıyor ve terliyorum ateşim yok')
        self.assertEqual(message['status'], 'emergency')

    def test_bloody_diarrhoea_rule_still_applies(self):
        _, message, _ = play('kanlı ishal ve kusmam var ateşim yok')
        self.assertEqual(message['status'], 'urgent_assessment')
        self.assertIn('blood_in_stool', red_flags.scan('kanlı ishal ve kusmam var ateşim yok')['urgent_today'])

    def test_stiff_neck_with_headache_gets_safety_question(self):
        self.assertEqual(facts('ensem tutuldu ve başım çok ağrıyor öksürüğüm yok').get('neck_tension'), 'var')
        _, _, asked = play('ensem tutuldu ve başım çok ağrıyor öksürüğüm yok')
        self.assertIn('fever_red_flags', asked)


class FoodContext(unittest.TestCase):
    def test_food_phrases_are_read(self):
        for text in ('yediğim bir şey dokundu ishalim var', 'zehirlendim ishalim var',
                     'bozuk bir şey yedim karnım ağrıyor', 'dışarıda yedikten sonra kustum'):
            with self.subTest(text=text):
                self.assertEqual(facts(text).get('food_exposure'), 'var')

    def test_galiba_only_makes_its_own_phrase_uncertain(self):
        got = facts('yediğim bi şey dokundu galiba sabahtan beri ishal ve bulantım var ateşim yok')
        self.assertEqual(got.get('food_exposure'), 'bilmiyorum')
        self.assertEqual(got.get('diarrhoea'), 'var')

    def test_reported_case_supports_gastroenteritis_and_asks_gi_question(self):
        chat, message, asked = play('yediğim bi şey dokundu galiba sabahtan beri ishal ve bulantım var ateşim yok')
        self.assertIn('gi_red_flags', asked)
        self.assertIn('infectious gastroenteritis', [c['disease'] for c in message.get('candidates') or []])
        self.assertNotIn('Yakınmanın bir yiyecekten', message['text'].split('Bildirdiğiniz belirtiler')[-1][:200])

    def test_food_poisoning_with_gut_symptoms_is_not_emergency(self):
        _, message, _ = play('zehirlendim ishalim var')
        self.assertNotEqual(message['status'], 'emergency')

    def test_bare_or_chemical_poisoning_stays_emergency(self):
        for text in ('zehirlendim', 'çamaşır suyu içtim zehirlendim'):
            with self.subTest(text=text):
                _, message, _ = play(text)
                self.assertEqual(message['status'], 'emergency')


class SignatureResults(unittest.TestCase):
    CASES = {
        'dirseğimde gümüşi pullu kaşıntılı plaklar var': ('psoriasis', 'Sedef hastalığı'),
        'dudağımın kenarında bal rengi kabuklu yaralar var': ('impetigo', 'İmpetigo'),
        'sağ kasıkta şişlik var ıkınınca çıkıyor yatınca kayboluyor': ('inguinal hernia', 'Kasık fıtığı'),
    }

    def test_single_specific_sign_names_the_condition_cautiously(self):
        for text, (disease, name) in self.CASES.items():
            with self.subTest(text=text):
                _, message, _ = play(text)
                self.assertIn(disease, [c['disease'] for c in message.get('candidates') or []])
                self.assertIn('en çok ' + name + ' ile uyumlu', message['text'])
                self.assertIn('kesin tanı değildir', message['text'])

    def test_reducible_groin_lump_needs_groin_word(self):
        self.assertNotIn('groin_lump_reducible', facts('ıkınınca çıkıyor yatınca kayboluyor'))
        self.assertEqual(facts('sağ kasıkta şişlik var').get('groin_mass'), 'var')

    def test_mass_note_on_signature_mass_results(self):
        for text in ('el bileğimde nohut büyüklüğünde şişlik var',
                     'sağ kasıkta şişlik var ıkınınca çıkıyor yatınca kayboluyor'):
            with self.subTest(text=text):
                _, message, _ = play(text)
                self.assertIn('Yeni çıkan veya büyüyen şişlikleri doktorunuza gösterin.', message['text'])


class SexQuestion(unittest.TestCase):
    def test_anatomy_question_wording(self):
        audit = [dict(compatibility='needs_clarification', missing_discriminators=['prostate_context'],
                      matched_symptoms=['a', 'b'], display_name='X', sources=[])]
        question = general_questions.anatomy_question(audit, {}, {}, [])
        self.assertEqual(question['text'], 'Erkek misiniz?')
        self.assertIsNone(general_questions.anatomy_question(audit, {}, {'sex': 'female'}, []))


class BlackStoolLevels(unittest.TestCase):
    def test_nhs_levels_mapping_is_explicit(self):
        self.assertEqual(red_flags.NHS_TO_TURKIYE,
                         {'999_or_AE': '112', 'urgent_GP_or_111': 'today', 'see_a_GP': 'appointment'})

    def test_black_stool_alone_is_today(self):
        _, message, _ = play('dışkım simsiyah')
        self.assertEqual(message['status'], 'urgent_assessment')

    def test_black_stool_with_dizziness_fainting_or_vomiting_blood_is_112(self):
        for text in ('dışkım simsiyah başım dönüyor', 'dışkım simsiyah ve bayıldım', 'dışkım simsiyah kan kustum'):
            with self.subTest(text=text):
                _, message, _ = play(text)
                self.assertEqual(message['status'], 'emergency')

    def test_consciousness_rule_cites_sepsis_and_fainting(self):
        ids = {s['id'] for s in red_flags.EMERGENCY_TEXT['consciousness'][1]}
        self.assertEqual(ids, {'fainting_safety', 'sepsis_safety'})

if __name__ == '__main__':
    unittest.main()
