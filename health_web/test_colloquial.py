"""Everyday-Turkish normalisation layer (colloquial.py) and its effect on extraction and red flags."""
import unittest

try:
    from .colloquial import normalize
    from .turkish_nlp import extract, fold, spelling
    from . import red_flags
    from .unrecognized import leftover
except ImportError:
    from colloquial import normalize
    from turkish_nlp import extract, fold, spelling
    import red_flags
    from unrecognized import leftover


def norm(text):
    return spelling(fold(text))


class NormalizeTests(unittest.TestCase):
    def test_spoken_verb_endings(self):
        for spoken, written in (('ağrıyo', 'agriyor'), ('kaşınıyo', 'kasiniyor'), ('karıncalanıyo', 'karincalaniyor'),
                                ('sıkışıyo', 'sikisiyor'), ('alamıyom', 'alamiyorum'), ('ağrıyon', 'agriyorsun'),
                                ('ağrıyosun', 'agriyorsun'), ('gidiyoz', 'gidiyoruz'), ('ağrıyodu', 'agriyordu'),
                                ('başlıyo', 'basliyor'), ('ağrımıyo', 'agrimiyor'), ('dönüyom', 'donuyorum')):
            with self.subTest(spoken=spoken):
                self.assertEqual(norm(spoken), written)

    def test_already_written_forms_and_nouns_are_unchanged(self):
        for text in ('ağrıyor', 'ağrıyorum', 'radyo', 'stüdyo', 'tokyo', 'mayo', 'yok', 'iyiyim', 'işe gidiyorum',
                     'işten eve dönüyorum', 'bilgi', 'biraz', 'bir'):
            with self.subTest(text=text):
                self.assertEqual(norm(text), fold(text))
                self.assertEqual(normalize(fold(text)), fold(text))

    def test_shortenings_and_everyday_words(self):
        for text, expected in (('bi ağrı', 'bir agri'), ('bişey yok', 'bir sey yok'), ('bsm', 'basim'),
                               ('çişimi yaparken', 'idrar yaparken'), ('işerken', 'idrar yaparken'),
                               ('işeyemiyorum', 'idrar yapamiyorum'), ('çişimde kan', 'idrarimda kan'),
                               ('kakamda kan', 'diskimda kan')):
            with self.subTest(text=text):
                self.assertEqual(norm(text), expected)


class ExtractionTests(unittest.TestCase):
    def facts(self, text):
        return extract(text)['facts']

    def test_everyday_forms_are_recognised(self):
        for text, token in (('kafam çatlıyor', 'headache'), ('bsm agriyo', 'headache'), ('midem bulaniyo', 'nausea'),
                            ('işerken yanıyo', 'burning_micturition'), ('sık sık işiyorum', 'frequent_urination'),
                            ('üşüyorum titriyorum', 'chills'), ('geceleri elim uyuşup karıncalanıyo', 'hand_numbness')):
            with self.subTest(text=text):
                self.assertEqual(self.facts(text).get(token), 'var')

    def test_negated_spoken_forms_are_not_present(self):
        for text, token in (('başım ağrımıyo', 'headache'), ('midem bulanmıyo', 'nausea')):
            with self.subTest(text=text):
                self.assertNotEqual(self.facts(text).get(token), 'var')

    def test_false_matches(self):
        for text, token in (('işten eve dönüyom sesim titriyo', 'dizziness'),
                            ('işten eve dönüyom sesim titriyo', 'trembling'),
                            ('işe gidiyom', 'frequent_urination'), ('radyo dinliyom', 'headache'),
                            ('dudaklarım çatlıyor', 'headache'), ('üşüyorum titriyorum ateşim var', 'trembling')):
            with self.subTest(text=text, token=token):
                self.assertNotEqual(self.facts(text).get(token), 'var')
        self.assertEqual(self.facts('işe gidiyom'), {})

    def test_shivering_with_fever_keeps_the_fever(self):
        result = self.facts('titreme ile ateş çıktı')
        self.assertEqual(result.get('chills'), 'var')
        self.assertEqual(result.get('fever'), 'var')


class RedFlagLayerTests(unittest.TestCase):
    def test_spoken_forms_reach_the_red_flag_layer(self):
        for text in ('nefes alamıyom', 'annem nefes alamıyo', 'göğsüm sıkışıyo koluma vuruyo',
                     'ensem tutuldu ateşim var', 'ensem tutuldu ateşim çıkıyo'):
            with self.subTest(text=text):
                facts = extract(text)['facts']
                self.assertTrue(red_flags.scan(text, facts, {})['emergency'])


class UnrecognisedTextTests(unittest.TestCase):
    def test_one_word_turned_into_two_keeps_original_words(self):
        text = 'işerken yanıyo, dün akşam pazarda gezerken başladı'
        part = leftover(text, extract(text))
        self.assertIsNotNone(part)
        self.assertNotIn('işerken', part)
        self.assertIn('pazarda', part)


if __name__ == '__main__':
    unittest.main()
