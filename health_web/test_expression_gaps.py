"""Patterns for the 11 symptoms the scenario suite could not express (2026-12).

Each symptom: at least two everyday positive forms, an explicit "... yok" denial
(recorded as 'yok'), a negated verb that must not become 'var', and near-miss
sentences that must not produce the symptom at all.
"""
import unittest

try:
    from .turkish_nlp import extract
except ImportError:
    from turkish_nlp import extract

CASES = {
    'hand_numbness': dict(
        positive=['elim uyuşuyor', 'geceleri elim uyuşup karıncalanıyo', 'parmaklarım uyuşuyor',
                  'ellerimde uyuşma var'],
        denied=['elimde uyuşma yok'], negated_verb=['elim uyuşmuyor'],
        unrelated=['ayağım uyuşuyor', 'bacaklarım uyuşuyor', 'elim titriyor']),
    'joint_stiffness': dict(
        positive=['dizlerim tutuluyor', 'eklemlerimde sertlik var', 'sabah kalkınca dizim tutuluyo'],
        denied=['eklemlerimde sertlik yok'], negated_verb=['dizlerim tutulmuyor'],
        unrelated=['boynum tutuldu', 'ensem tutuldu', 'belim tutuldu']),
    'joint_warmth': dict(
        positive=['dizim sıcacık oldu', 'eklemimde sıcaklık var', 'eklem çevresinde sıcaklık var'],
        denied=['eklemimde sıcaklık yok'], negated_verb=['dizim ısınmıyor'],
        unrelated=['ateşim var', 'yüzüm sıcak', 'odam çok sıcak']),
    'recurrent_bowel_symptoms': dict(
        positive=['yıllardır karnım bi kabız bi ishal', 'bağırsaklarım sürekli bozuk',
                  'tuvalet alışkanlığım sürekli değişiyor'],
        denied=['bağırsaklarım sürekli bozuk değil'], negated_verb=[],
        unrelated=['ishalim var', 'kabızım', 'dün bir kere ishal oldum']),
    'recurrent_panic_concern': dict(
        positive=['panik ataklarım tekrarlıyor', 'yine atak gelecek diye korkuyorum',
                  'sık sık panik atak geçiriyorum'],
        denied=[], negated_verb=['panik ataklarım tekrarlamıyor'],
        unrelated=['mide ağrım tekrar olacak diye korkuyorum', 'panik atak nedir',
                   'yine geç kalacağım diye korkuyorum']),
    'scalp_bald_patch': dict(
        positive=['kafamda para büyüklüğünde saçsız bi yer çıktı', 'saçımın bir yeri tamamen döküldü',
                  'başımda kel bir bölge var'],
        denied=['kafamda saçsız bir yer yok'], negated_verb=[],
        unrelated=['kafamda kepek var', 'saçlarım dökülüyor', 'başım ağrıyor']),
    'soft_mobile_lump': dict(
        positive=['sırtımda deri altında yumuşak, elleyince oynayan bi şişlik var',
                  'cildimin altında hareketli bir yumru var', 'oynayan bir şişlik var'],
        denied=['oynayan bir şişlik yok'], negated_verb=[],
        unrelated=['yumuşak bir yatakta yattım', 'bileğim şişti', 'karnımda şişkinlik var']),
    'thick_discolored_nails': dict(
        positive=['ayak tırnaklarım kalınlaştı sarardı', 'tırnaklarımın rengi değişti',
                  'tırnakta kalınlaşma var'],
        denied=['tırnaklarımda kalınlaşma yok'], negated_verb=['tırnaklarım kalınlaşmadı'],
        unrelated=['tırnağımı kestim', 'tırnağım kırıldı', 'tırnak batması var']),
    'tooth_sensitivity': dict(
        positive=['dişlerim hassas', 'soğuk su içince sızlıyo', 'dişlerim kamaşıyor',
                  'tatlı yiyince dişim sızlıyor'],
        denied=['dişlerimde hassasiyet yok'], negated_verb=[],
        unrelated=['soğuk su içince boğazım sızlıyor', 'dişim ağrıyor', 'cildim hassas']),
    'waxy_stuck_on_patch': dict(
        positive=['sırtımda yapıştırılmış gibi duran kahverengi kabarık lekeler çıktı',
                  'mum gibi bir leke var', 'cilde yapışmış gibi duran oluşum var'],
        denied=['yapışmış gibi duran bir leke yok'], negated_verb=[],
        unrelated=['kahverengi bir benim var', 'cildimde leke var', 'mum yaktım']),
    'yellow_crust_ooze': dict(
        positive=['üstü sarı bal gibi kabuk bağladı', 'yarada sarı kabuklanma var',
                  'sarı bir sıvı sızdırıyor'],
        denied=['sarı kabuk yok'], negated_verb=[],
        unrelated=['sarı balgam çıkarıyorum', 'gözümde sarı çapak var', 'yaram kabuk bağladı']),
}


def facts(text):
    return extract(text)['facts']


class ExpressionGapTests(unittest.TestCase):
    def test_positive_forms(self):
        for token, case in CASES.items():
            for text in case['positive']:
                with self.subTest(token=token, text=text):
                    self.assertEqual(facts(text).get(token), 'var')

    def test_explicit_denial_is_recorded_as_absent(self):
        for token, case in CASES.items():
            for text in case['denied']:
                with self.subTest(token=token, text=text):
                    self.assertEqual(facts(text).get(token), 'yok')

    def test_negated_verb_is_never_present(self):
        for token, case in CASES.items():
            for text in case['negated_verb']:
                with self.subTest(token=token, text=text):
                    self.assertNotEqual(facts(text).get(token), 'var')

    def test_near_misses_do_not_produce_the_symptom(self):
        for token, case in CASES.items():
            for text in case['unrelated']:
                with self.subTest(token=token, text=text):
                    self.assertNotIn(token, facts(text))

    def test_descriptive_gibi_is_not_uncertainty_but_hedges_still_are(self):
        self.assertEqual(facts('üstü sarı bal gibi kabuk bağladı').get('yellow_crust_ooze'), 'var')
        self.assertEqual(facts('galiba sarı kabuk bağladı').get('yellow_crust_ooze'), 'bilmiyorum')
        self.assertEqual(facts('sanki sarı kabuk var gibi').get('yellow_crust_ooze'), 'bilmiyorum')

    def test_alternating_bowel_habit_keeps_diarrhoea_and_constipation(self):
        result = facts('yıllardır karnım bi kabız bi ishal, gaz şişkinlik bitmiyo')
        for token in ('recurrent_bowel_symptoms', 'constipation', 'diarrhoea', 'bloating'):
            with self.subTest(token=token):
                self.assertEqual(result.get(token), 'var')

    def test_stiff_neck_red_flag_is_not_joint_stiffness(self):
        result = facts('çok yüksek ateşim var ensem tutuldu başımı öne eğemiyorum')
        self.assertNotIn('joint_stiffness', result)


if __name__ == '__main__':
    unittest.main()
