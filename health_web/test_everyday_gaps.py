"""Everyday-language gaps from the scenario report (user decision, 2026-12-08).

- words between site and verb, coordinated sites, chained verbs, a bare verb in the next clause;
- genitive sites with a sub-part, accusative sites with a movement, "baldır" as part of the leg;
- new sensations: ear blockage / ringing / humming, dry and gritty eyes, hard-to-start urine;
- a "gibi" that describes a shape ("nohut gibi şişlik") is not uncertainty;
- low mood / loss of interest is recognised and followed by a gentle self-harm question that leads
  to the crisis flow on "yes".
Visual lesion descriptions are deliberately left for later.
"""
import unittest

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from . import dizziness_safety, red_flags
    from .turkish_nlp import extract
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    import dizziness_safety, red_flags
    from turkish_nlp import extract


def facts(text):
    return extract(text)['facts']


def talk(*texts):
    chat = new_conversation()
    messages = [respond(chat, text, suggest) for text in texts]
    return chat, messages[-1]


class Base(unittest.TestCase):
    def assert_facts(self, cases):
        for text, expected in cases.items():
            with self.subTest(text=text):
                found = facts(text)
                for token in expected:
                    self.assertEqual(found.get(token), 'var', found)


class BetweenWordsAndClausesTests(Base):
    def test_time_words_between_site_and_verb(self):
        self.assert_facts({'belim yıllardır ağrıyo': ['lower_back_pain'],
                           'kulağım yıllardır arada akıyo': ['ear_discharge'],
                           'dizim geceleri çok ağrıyor': ['knee_pain']})

    def test_coordinated_sites_get_the_verb(self):
        self.assert_facts({'boynum ve belim yıllardır ağrıyo': ['neck_pain', 'lower_back_pain'],
                           'dizim ve dirseğim şişti': ['knee_swelling', 'elbow_swelling']})

    def test_two_verbs_in_a_row(self):
        self.assert_facts({'ellerim kızardı kaşınıyo': ['itching']})

    def test_bare_verb_clause_inherits_the_last_site(self):
        self.assert_facts({'ön dişim kırıldı şekli bozuldu, rengi de koyulaştı, ağrıyo': ['toothache'],
                           'ayak başparmağımın tırnağı ete battı, kenarı şişti, ayakkabı giyince acıyo':
                               ['foot_or_toe_swelling', 'foot_or_toe_pain'],
                           'kafamda kepek çok arttı, yağlı sarımsı pullar var, kaşınıyo': ['itchy_scalp']})

    def test_no_carry_over_across_another_body_part(self):
        found = facts('dizim şişti, karnım da ağrıyor')
        self.assertNotIn('knee_pain', found)
        self.assertEqual(found.get('knee_swelling'), 'var')

    def test_carried_uncertainty_is_kept(self):
        self.assertEqual(facts('dişim kırıldı, ağrıyor gibi').get('toothache'), 'bilmiyorum')


class SiteFormTests(Base):
    def test_genitive_with_sub_part(self):
        self.assert_facts({'dirseğimin ucu şişti': ['elbow_swelling'],
                           'bileğimin üstünde fındık gibi bi şişlik çıktı': ['wrist_mass'],
                           'ağzımın içinde dilimde beyaz lekeler var, yemek yerken acıyo': ['mouth_pain']})

    def test_accusative_with_a_movement(self):
        self.assert_facts({'omzumu kaldırınca ağrıyo': ['shoulder_pain'], 'dizimi bükünce ağrıyor': ['knee_pain']})
        self.assertEqual(facts('kolumu kaldıramıyorum'), {})

    def test_calf_is_part_of_the_leg(self):
        self.assert_facts({'gece baldırıma kramp giriyo': ['leg_cramps'], 'baldırım ağrıyor': ['leg_pain']})


class NewSensationTests(Base):
    def test_ear(self):
        self.assert_facts({'duştan sonra kulağım tıkandı': ['plugged_ear'], 'kulaklarım tıkalı': ['plugged_ear'],
                           'kulağım çınlıyo': ['ringing_in_ear'], 'kulağım uğulduyo': ['ringing_in_ear'],
                           'kulağımda çınlama var': ['ringing_in_ear']})

    def test_eye(self):
        self.assert_facts({'gözlerim kupkuru': ['dry_eyes'], 'gözümde kuruluk var': ['dry_eyes'],
                           'gözlerim kupkuru, bilgisayara bakınca batıyo kum var gibi': ['dry_eyes', 'gritty_eyes']})

    def test_urine_hard_to_start(self):
        self.assert_facts({'çişim zor başlıyo': ['urinary_hesitancy'], 'idrarım geç başlıyor': ['urinary_hesitancy']})

    def test_denials(self):
        self.assertEqual(facts('kulağımda çınlama yok').get('ringing_in_ear'), 'yok')
        self.assertNotIn('dry_eyes', facts('kuru öksürüğüm var'))


class GibiTests(Base):
    def test_shape_gibi_is_not_uncertainty(self):
        self.assertEqual(facts('üst göz kapağımda nohut gibi bi şişlik var').get('eyelid_mass'), 'var')
        self.assertEqual(facts('sol testisimde solucan torbası gibi şişlik var').get('scrotal_swelling'), 'var')
        self.assertEqual(facts('yüzümde elektrik çarpar gibi saniyelik ağrılar oluyo').get('facial_pain'), 'var')

    def test_predicate_gibi_stays_uncertain(self):
        self.assertEqual(facts('ateşim var gibi').get('fever'), 'bilmiyorum')
        self.assertEqual(facts('dizimde şişlik var gibi').get('knee_swelling'), 'bilmiyorum')


class MoodTests(unittest.TestCase):
    def test_low_mood_and_loss_of_interest_are_recognised(self):
        found = facts('hiçbi şeyden zevk almıyom, hep bi mutsuzluk var içimde')
        self.assertEqual(found.get('loss_of_interest'), 'var')
        self.assertEqual(found.get('persistent_low_mood'), 'var')
        self.assertEqual(facts('canım hiçbir şey yapmak istemiyor').get('loss_of_interest'), 'var')

    def test_gentle_self_harm_question_is_asked(self):
        _, message = talk('hiçbir şeyden zevk almıyorum')
        self.assertNotEqual(message['status'], 'emergency')
        question = message['questions'][0]
        self.assertEqual(question['id'], dizziness_safety.MOOD_KEY)
        self.assertIn('teşekkür', question['text'])

    def test_yes_leads_to_the_crisis_flow(self):
        for reply in ('evet', 'evet bazen', 'bazen aklımdan geçiyor'):
            with self.subTest(reply=reply):
                chat, message = talk('hiçbir şeyden zevk almıyorum', reply)
                self.assertEqual(message['status'], 'emergency')
                self.assertTrue(message.get('crisis'))
                self.assertIn('112', message['text'])
                self.assertEqual(message['text'], red_flags.CRISIS_TEXT)
                self.assertTrue(chat.get('crisis_mode'))

    def test_no_continues_the_normal_flow(self):
        chat, message = talk('hiçbir şeyden zevk almıyorum', 'hayır')
        self.assertNotEqual(message['status'], 'emergency')
        self.assertFalse(chat.get('crisis_mode'))

    def test_unsure_gets_the_gentle_note(self):
        _, message = talk('hiçbir şeyden zevk almıyorum', 'bilmiyorum')
        self.assertIn(dizziness_safety.MOOD_UNRESOLVED_NOTE, message['text'])

    def test_direct_suicidal_words_still_go_straight_to_crisis(self):
        _, message = talk('hiçbir şeyden zevk almıyorum, artık yaşamak istemiyorum')
        self.assertTrue(message.get('crisis'))


if __name__ == '__main__':
    unittest.main()
