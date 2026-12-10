"""Body site x verb table (site_verbs.py), "gibi" intensifiers and one-limb numbness (2026-12).

The table is a hand-checked explicit mapping. Pairs with no model token are listed as unmapped and
never recorded. Chest, head, abdomen and throat keep their own logic. One arm/leg/face numbness
is recorded as "numbness" and handled by the stroke rule (sudden -> 112, plain -> stroke question).
"""
import unittest

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from .labels import LABELS
    from . import red_flags, site_verbs
    from .turkish_nlp import extract, polarity
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    from labels import LABELS
    import red_flags, site_verbs
    from turkish_nlp import extract, polarity


def facts(text):
    return extract(text)['facts']


def first(text):
    chat = new_conversation()
    return chat, respond(chat, text, suggest)


class TableIntegrityTests(unittest.TestCase):
    def test_every_mapped_token_is_a_model_feature(self):
        for site, groups in site_verbs.TABLE.items():
            for group, token in groups.items():
                with self.subTest(site=site, group=group):
                    self.assertIn(group, site_verbs.VERBS)
                    if token is not None:
                        self.assertIn(token, LABELS)

    def test_sites_with_their_own_logic_are_not_in_the_table(self):
        for site in ('gogus', 'bas', 'karin', 'mide', 'bogaz'):
            self.assertNotIn(site, site_verbs.TABLE)

    def test_one_limb_and_face_numbness_is_plain_numbness_in_the_table(self):
        # 2026-12-08: recorded as "numbness"; the stroke rule runs separately (see OneLimbNumbnessTests).
        for site in ('kol', 'bacak', 'yuz'):
            self.assertEqual(site_verbs.TABLE[site]['uyusma'], 'numbness')

    def test_unmapped_pairs_are_listed(self):
        unmapped = site_verbs.unmapped()
        for pair in (('dis', 'kanama'), ('bel', 'tutulma'), ('ayak', 'uyusma'), ('cene', 'agri')):
            self.assertIn(pair, unmapped)
        self.assertIn(('dis', 'kanama'), site_verbs.unmapped_mentions('disim kaniyor'))


class RecognitionTests(unittest.TestCase):
    CASES = {
        'Kulağım zonkluyor': 'ear_pain', 'kulağımda akıntı var': 'ear_discharge', 'dişim kanıyor': None,
        'Gözlerim yanıyor': 'eye_burning', 'göz kapağım şişti': 'eyelid_swelling',
        'diş etlerim kanıyor': 'bleeding_gums', 'boynumda şişlik var': 'neck_swelling',
        'omuzum tutuldu': 'shoulder_stiffness', 'sırtım kramp giriyor': 'back_cramps',
        'böğrümde ağrı var': 'flank_pain', 'böğrüm sızlıyor': 'flank_pain',
        'kasığım şişti': 'groin_mass', 'dizlerim ağrıyor': 'knee_pain', 'dizim çok fena şişti': 'knee_swelling',
        'dirseğim ağrıyor': 'elbow_pain', 'bileğim şişti': 'wrist_swelling', 'ayak bileğim ağrıyor': 'ankle_pain',
        'parmaklarım şişti': 'hand_or_finger_swelling', 'ayak parmağım ağrıyor': 'foot_or_toe_pain',
        'bacağım karıncalanıyor': 'tingling', 'kolum karıncalanıyor': 'tingling', 'ellerim karıncalanıyor': 'tingling',
        'bacaklarımda kramp var': 'leg_cramps', 'kalçam ağrıyor': 'hip_pain', 'kaslarım kramp giriyor': 'cramps',
        'yanaklarım kızardı': 'skin_redness', 'çenem şişti': 'jaw_swelling', 'her yerim kaşınıyor': 'itching',
        'başım kaşınıyor': 'itchy_scalp', 'popom kaşınıyor': 'itching_of_anus', 'testisim ağrıyor': 'testicular_pain',
        'ağzım acıyor': 'mouth_pain', 'burnum kanıyor': 'nosebleed', 'elim uyuştu': 'hand_numbness',
    }

    def test_table_phrases(self):
        for text, token in self.CASES.items():
            with self.subTest(text=text):
                found = facts(text)
                if token is None:
                    self.assertEqual(found, {})
                else:
                    self.assertEqual(found.get(token), 'var')

    def test_denials(self):
        self.assertEqual(facts('dizimde hiç ağrı yok').get('knee_pain'), 'yok')
        self.assertEqual(facts('kulağımda kaşıntı yok'), {'ear_itching': 'yok'})

    def test_negated_verb_matches_nothing(self):
        for text in ('dizim ağrımıyor', 'kulağım kaşınmıyor', 'bacağım şişmedi'):
            with self.subTest(text=text):
                self.assertNotIn('var', facts(text).values())


class FalseMatchTests(unittest.TestCase):
    def test_dizziness_is_not_headache(self):
        found = facts('başım dönüyor')
        self.assertEqual(found.get('dizziness'), 'var')
        self.assertNotIn('headache', found)

    def test_abdominal_swelling_is_not_joint_swelling(self):
        found = facts('karnım şişti')
        for token in ('knee_swelling', 'swelling_joints', 'hand_or_finger_swelling', 'swollen_legs'):
            self.assertNotIn(token, found)
        self.assertEqual(facts('karnım şişti, dizim de şişti'), {'knee_swelling': 'var'})

    def test_chest_pain_keeps_the_red_flag_path(self):
        _, message = first('göğsüm ağrıyor')
        self.assertIn(message['status'], ('safety_clarification', 'emergency'))

    def test_stiff_neck_is_not_joint_stiffness(self):
        self.assertNotIn('joint_stiffness', facts('ensem tutuldu'))
        self.assertNotIn('joint_stiffness', facts('boynum tutuldu'))

    def test_burned_hand_is_not_a_burning_symptom(self):
        found = facts('elim yandı')
        self.assertNotIn('burning_micturition', found)
        self.assertNotIn('eye_burning', found)
        self.assertNotIn('heartburn', found)

    def test_work_sentence_gives_only_lower_back_pain(self):
        self.assertEqual(facts('işe gidiyorum, belim ağrıyor'), {'lower_back_pain': 'var'})

    def test_month_kasim_is_not_a_muscle(self):
        self.assertEqual(facts('kasım ayında başladı'), {})

    def test_ankle_is_not_wrist_and_toe_is_not_finger(self):
        self.assertEqual(facts('ayak bileğim ağrıyor'), {'ankle_pain': 'var'})
        self.assertEqual(facts('ayak parmağım şişti'), {'foot_or_toe_swelling': 'var'})


class GibiTests(unittest.TestCase):
    def test_listed_intensifiers_are_not_uncertainty(self):
        for text in ('belimde bıçak gibi ağrı var', 'dizimde iğne gibi ağrı var', 'sırtım deli gibi ağrıyor'):
            with self.subTest(text=text):
                self.assertEqual(list(facts(text).values()), ['var'])
        for text in ('bicak gibi agri var', 'tas gibi agri', 'mengene gibi sikiyor', 'kum dolu gibi batiyor'):
            with self.subTest(text=text):
                self.assertEqual(polarity(text), 'var')

    def test_other_gibi_stays_uncertain(self):
        self.assertEqual(polarity('agri var gibi'), 'bilmiyorum')
        self.assertEqual(facts('belimde ağrı var gibi'), {'lower_back_pain': 'bilmiyorum'})
        self.assertEqual(facts('ateşim var gibi'), {'fever': 'bilmiyorum'})


class OneLimbNumbnessTests(unittest.TestCase):
    """2026-12-08 decision (replaces "every unsided numbness -> 112"): sudden or with another stroke
    sign -> 112; plain -> the grouped stroke question; a position that explains it -> normal flow.
    Further cases: test_numbness_and_new_red_flags.py."""
    def test_sudden_arm_leg_face_numbness_is_stroke_emergency(self):
        for text in ('bacağım birden uyuştu', 'aniden kolum uyuştu', 'yüzüm bir anda uyuştu', 'bacağımda aniden uyuşma var'):
            with self.subTest(text=text):
                self.assertIn('stroke', red_flags.scan(text, facts(text), {})['emergency'])
                _, message = first(text)
                self.assertEqual(message['status'], 'emergency')
                self.assertIn('112', message['text'])

    def test_plain_arm_leg_face_numbness_gets_the_stroke_question(self):
        for text in ('bacağım uyuştu', 'kolum uyuştu', 'yüzüm uyuştu', 'bacağımda uyuşma var', 'bacağım uyuşuyo'):
            with self.subTest(text=text):
                scan = red_flags.scan(text, facts(text), {})
                self.assertEqual(scan['emergency'], [])
                self.assertIn('limb_numbness_reported', scan['questions'])
                _, message = first(text)
                self.assertNotEqual(message['status'], 'emergency')
                self.assertEqual(message['questions'][0]['id'], 'numbness_red_flags')

    def test_denied_or_both_legs_or_hand_is_not_stroke(self):
        for text in ('bacağım uyuşmadı', 'bacağımda uyuşma yok', 'bacaklarım uyuştu', 'elim uyuştu'):
            with self.subTest(text=text):
                self.assertNotIn('stroke', red_flags.scan(text, facts(text), {})['emergency'])
                self.assertNotEqual(extract(text)['triage'].get('stroke_limb_warning'), 'var')

    def test_leg_tingling_is_not_stroke(self):
        self.assertEqual(facts('bacağım karıncalanıyor'), {'tingling': 'var'})
        self.assertNotIn('stroke', red_flags.scan('bacağım karıncalanıyor', {}, {})['emergency'])


if __name__ == '__main__':
    unittest.main()
