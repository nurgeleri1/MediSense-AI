"""Unsided numbness and the four new red flags (user decisions, 2026-12-08; NHS sources in red_flags.py).

Numbness of one arm, leg or the face without a side:
- "aniden/birden" or another stroke sign -> 112;
- plain -> the grouped stroke question (sudden? face droop, speech, weakness on the same side);
- a position that explains it (bağdaş, üstüne yattım, uyanınca, uzun oturunca) -> normal flow.
Red flags:
- sudden testicle pain (torsion) -> 112;
- back pain + both-leg numbness/weakness, bladder/bowel control loss or saddle numbness (cauda
  equina) -> 112; saddle numbness alone -> question; bladder control loss alone -> not urgent;
- one-leg swelling with pain/warmth (DVT) -> question; with breathlessness/chest pain -> 112;
- sudden vision loss (also painless), sudden severe eye pain, eye pain with sudden blurring -> 112.
"""
import unittest

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from . import red_flags, dizziness_safety
    from .turkish_nlp import extract
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    import red_flags, dizziness_safety
    from turkish_nlp import extract


def talk(*texts):
    chat = new_conversation()
    messages = [respond(chat, text, suggest) for text in texts]
    return chat, messages[-1]


def scan(text):
    return red_flags.scan(text, extract(text)['facts'], {})


class Base(unittest.TestCase):
    def assert_emergency(self, *texts, key=None):
        for text in texts:
            with self.subTest(text=text):
                if key:
                    self.assertIn(key, scan(text)['emergency'])
                _, message = talk(text)
                self.assertEqual(message['status'], 'emergency')
                self.assertIn('112', message['text'])

    def assert_not_emergency(self, *texts):
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(scan(text)['emergency'], [])
                _, message = talk(text)
                self.assertNotEqual(message['status'], 'emergency')

    def assert_question(self, text, key):
        _, message = talk(text)
        self.assertNotEqual(message['status'], 'emergency')
        self.assertEqual(message['questions'][0]['id'], key)


class UnsidedNumbnessTests(Base):
    def test_sudden_or_with_another_stroke_sign_is_112(self):
        self.assert_emergency('birden kolum uyuştu', 'bacağım aniden uyuştu', 'yüzüm bir anda uyuştu',
                              'yüzüm uyuştu, konuşmam bozuldu', 'kolum uyuştu, ağzım kaydı', key='stroke')

    def test_plain_numbness_gets_the_stroke_question(self):
        for text in ('kolum uyuştu', 'bacağım uyuştu', 'yüzüm uyuştu', 'annemin kolu uyuştu'):
            with self.subTest(text=text):
                self.assert_question(text, dizziness_safety.NUMB_KEY)

    def test_yes_to_the_question_is_112_and_no_continues(self):
        _, message = talk('bacağım uyuştu', 'evet aniden başladı')
        self.assertEqual(message['status'], 'emergency')
        self.assertIn('112', message['text'])
        _, message = talk('kolum uyuştu', 'evet')
        self.assertEqual(message['status'], 'emergency')
        chat, message = talk('kolum uyuştu', 'hayır')
        self.assertNotEqual(message['status'], 'emergency')
        self.assertEqual(chat['triage'][dizziness_safety.NUMB_KEY], 'yok')

    def test_positional_context_is_normal_flow(self):
        for text in ('bağdaş kurdum, bacağım uyuştu', 'üstüne yatmışım, uyanınca kolum uyuşmuştu',
                     'uzun oturunca bacağım uyuşuyor', 'bağdaş kurmuştum, birden bacağım uyuştu'):
            with self.subTest(text=text):
                self.assertEqual(scan(text)['emergency'], [])
                self.assertEqual(scan(text)['questions'], [])
                chat, message = talk(text)
                self.assertNotEqual(message['status'], 'emergency')
                self.assertNotIn(dizziness_safety.NUMB_KEY, [q.get('id') for q in message.get('questions', [])])
                self.assertEqual(chat['facts'].get('numbness'), 'var')

    def test_position_does_not_hide_other_stroke_signs(self):
        self.assert_emergency('bağdaş kurdum, bacağım uyuştu, konuşmam bozuldu', key='stroke')

    def test_sided_numbness_stays_112(self):
        self.assert_emergency('sol kolum uyuştu', 'sağ bacağım uyuştu', key='stroke')

    def test_denied_plural_and_hand_do_not_ask(self):
        for text in ('bacağım uyuşmadı', 'kolumda uyuşma yok', 'bacaklarım uyuştu', 'elim uyuştu'):
            with self.subTest(text=text):
                self.assertNotIn('limb_numbness_reported', scan(text)['questions'])
                self.assertNotIn('stroke', scan(text)['emergency'])


class TesticularTorsionTests(Base):
    def test_sudden_testicle_pain_is_112(self):
        self.assert_emergency('testisimde aniden çok şiddetli ağrı başladı', 'yumurtam birden çok fena ağrımaya başladı',
                              'taşaklarım birden ağrıdı', 'testisim çok ağrıyor, bir anda başladı', key='testis')

    def test_false_matches(self):
        self.assert_not_emergency('testisim ağrıyor', 'yumurtalığım birden ağrımaya başladı',
                                  'yumurta yedim birden karnım ağrıdı', 'testisimde aniden ağrı yok')


class CaudaEquinaTests(Base):
    def test_back_pain_with_cauda_signs_is_112(self):
        self.assert_emergency('belim ağrıyor iki bacağım da uyuştu', 'belim ağrıyor, idrarımı tutamıyorum',
                              'belim ağrıyor, çişimi tutamıyorum', 'belim ağrıyor, makatımın çevresi uyuştu',
                              'bel ağrım var ve bacaklarım güçsüzleşti', 'belim çok ağrıyor, kasıklarım hissizleşti',
                              key='cauda_equina')

    def test_bladder_control_alone_is_not_112(self):
        self.assert_not_emergency('çişimi tutamıyorum', 'idrarımı tutamıyorum')
        self.assertEqual(extract('çişimi tutamıyorum')['facts'].get('involuntary_urination'), 'var')

    def test_saddle_numbness_alone_gets_a_question(self):
        self.assertEqual(scan('makatımın çevresi uyuştu')['emergency'], [])
        self.assert_question('makatımın çevresi uyuştu', dizziness_safety.CAUDA_KEY)
        _, message = talk('makatımın çevresi uyuştu', 'evet belim de ağrıyor')
        self.assertEqual(message['status'], 'emergency')

    def test_walking_leg_numbness_relieved_by_sitting_is_not_cauda_equina(self):
        # Neurogenic claudication (spinal stenosis): numb legs only while walking, eased by sitting.
        self.assert_not_emergency('belim ağrıyo, yürüyünce bacaklarım uyuşup güçsüzleşiyo, oturunca geçiyo')
        self.assert_emergency('belim ağrıyor, yürüyünce bacaklarım uyuşuyor, oturunca geçiyor, idrarımı tutamıyorum',
                              key='cauda_equina')

    def test_false_matches(self):
        self.assert_not_emergency('belim ağrıyor', 'belim ağrıyor, bacağım karıncalanıyor',
                                  'gece çişe kalkıyorum', 'belim ağrıyor, makatımda uyuşma yok')


class DvtTests(Base):
    def test_one_leg_swelling_with_pain_or_warmth_gets_the_question(self):
        for text in ('tek bacağım şişti, baldırım ağrıyor ve sıcak', 'sol baldırım şişti ve ağrıyor',
                     'bacağım şişti, sıcacık oldu'):
            with self.subTest(text=text):
                self.assertEqual(scan(text)['emergency'], [])
                self.assert_question(text, dizziness_safety.DVT_KEY)

    def test_with_breathlessness_or_chest_pain_is_112(self):
        self.assert_emergency('bacağım şişti ve ağrıyor, nefesim de daralıyor',
                              'baldırım şişti ağrıyor, göğsüm de ağrıyor', key='clot_lung')
        _, message = talk('sol baldırım şişti ve ağrıyor', 'evet nefes darlığım var')
        self.assertEqual(message['status'], 'emergency')

    def test_no_to_the_question_still_says_see_a_doctor_today(self):
        chat, _ = talk('sol baldırım şişti ve ağrıyor', 'hayır')
        self.assertEqual(chat['triage'][dizziness_safety.DVT_KEY], 'yok')
        self.assertTrue(dizziness_safety.unresolved(chat['triage']))
        self.assertIn(dizziness_safety.DVT_NOTE, dizziness_safety.unresolved_notes(chat['triage']))

    def test_false_matches(self):
        for text in ('iki bacağım da şişti', 'bacaklarım şişti ve ağrıyor', 'bacağım ağrıyor',
                     'düştüm, bacağım şişti ve ağrıyor', 'bacağımda kramp var'):
            with self.subTest(text=text):
                self.assertEqual(scan(text)['questions'], [])
                self.assertEqual(scan(text)['emergency'], [])


class EyeTests(Base):
    def test_sudden_vision_loss_is_112_also_without_pain(self):
        self.assert_emergency('gözüm aniden görmez oldu', 'birden gözüm görmüyor, ağrı yok',
                              'bir anda hiçbir şey göremiyorum', 'aniden görme kaybı oldu', key='eye')

    def test_sudden_severe_eye_pain_or_pain_with_sudden_blur_is_112(self):
        self.assert_emergency('gözüm aniden çok şiddetli ağrımaya başladı', 'gözüm ağrıyor, görmem aniden bulanıklaştı',
                              key='eye')

    def test_false_matches(self):
        self.assert_not_emergency('gözüm ağrıyor', 'gözlerim kaşınıyor, biraz bulanık', 'bulanık görmüyorum',
                                  'ayağa kalkınca gözlerim karardı', 'gözüm yavaş yavaş bulanıklaştı')


if __name__ == '__main__':
    unittest.main()
