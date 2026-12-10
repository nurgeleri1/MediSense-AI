"""Round 5 (2026-12-08): negative-verb complaints, label hierarchy, general questions,
missing expressions, duration use and the "Şu kısmı anlayamadım" note after a result."""
import unittest

try:
    from .turkish_nlp import extract, duration_class
    from .symptom_compatibility import assess, broaden
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from . import general_questions, red_flags
    from .final_assessment import urgency, urgency_text, URGENCY_LONG
except ImportError:
    from turkish_nlp import extract, duration_class
    from symptom_compatibility import assess, broaden
    from conversation import new_conversation, respond
    from model_102 import suggest
    import general_questions, red_flags
    from final_assessment import urgency, urgency_text, URGENCY_LONG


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


class NegativeVerbComplaints(unittest.TestCase):
    """The negative verb is the complaint; only a following denial can negate it."""

    def test_negative_verbs_are_the_complaint(self):
        cases = {
            'koku alamıyorum': 'loss_of_smell', 'koku alamıyom': 'loss_of_smell',
            'koku alma duyum yok': 'loss_of_smell', 'kulağım duymuyor': 'hearing_difficulty',
            'duyamıyorum': 'hearing_difficulty', 'göremiyorum': 'diminished_vision',
            'gözüm iyi görmüyor': 'diminished_vision', 'uyuyamıyorum': 'insomnia', 'uyku tutmuyor': 'insomnia',
            'uykuya dalamıyorum': 'insomnia', 'yemek yiyemiyorum': 'difficulty_eating',
            'kaka yapamıyorum': 'constipation', 'idrar yapamıyorum': 'retention_of_urine',
            'nefes alamıyorum': 'severe_difficulty_breathing', 'bacağımı hissetmiyorum': 'numbness',
            'ellerimi hissetmiyorum': 'loss_of_sensation', 'dizimi bükemiyorum': 'joint_stiffness',
        }
        for text, token in cases.items():
            with self.subTest(text=text):
                self.assertEqual(facts(text).get(token), 'var', facts(text))

    def test_swallowing_stays_in_triage(self):
        self.assertEqual(extract('yutamıyorum')['triage'].get('unable_to_swallow'), 'var')

    def test_following_denial_still_counts(self):
        found = facts('koku alamıyorum ama ateşim yok')
        self.assertEqual(found.get('loss_of_smell'), 'var')
        self.assertEqual(found.get('fever'), 'yok')
        self.assertEqual(facts('kabız değilim').get('constipation'), 'yok')
        self.assertEqual(facts('uykusuzluk yok').get('insomnia'), 'yok')

    def test_feel_negation_is_not_pain_hearing(self):
        self.assertNotIn('hearing_difficulty', facts('ağrı duymuyorum'))

    def test_unsided_feeling_loss_is_the_numbness_question(self):
        self.assertIn('limb_numbness_reported', red_flags.scan('bacağımı hissetmiyorum')['questions'])
        self.assertIn('stroke', red_flags.scan('aniden bacağımı hissetmiyorum')['emergency'])


class LabelHierarchy(unittest.TestCase):
    def test_specific_site_labels_feed_generic_catalog_labels(self):
        self.assertIn('joint_pain', broaden({'knee_pain'}))
        self.assertIn('swelling_joints', broaden({'wrist_swelling'}))
        self.assertIn('loss_of_sensation', broaden({'numbness'}))
        self.assertNotIn('joint_pain', broaden({'arm_pain'}))  # no strict "is a" parent

    def test_knee_pain_now_has_supported_joint_candidates(self):
        records = assess(['osteoarthritis', 'bursitis'], ['knee_pain', 'pain_worse_movement'])
        self.assertTrue(any(r['compatibility'] == 'supported' for r in records))


class GeneralQuestions(unittest.TestCase):
    def test_no_candidate_complaint_gets_site_questions(self):
        chat, message, asked = play('kolum ağrıyor')
        self.assertIn('swelling_joints', asked)
        self.assertIn('recent_injury', asked)
        self.assertLessEqual(sum(1 for t in asked if t in {q for g in general_questions.GROUPS for q, _ in g[2]}),
                             general_questions.LIMIT)

    def test_key_questions_for_reported_cough(self):
        chat, message, asked = play('öksürüyom balgam çıkarıyom')
        self.assertIn('fever', asked)
        self.assertIn('breathlessness', asked)

    def test_key_questions_only_for_reported_not_confirmed_complaints(self):
        self.assertEqual(general_questions.key_questions({'cough': 'var'}, {}, ['cough']), [])


class Expressions(unittest.TestCase):
    def test_movement_worse_rest_relieved(self):
        self.assertEqual(facts('dizim ağrıyo yürüdükçe artıyo dinlenince geçiyo').get('pain_worse_movement'), 'var')
        # Never for chest pain (stable angina wording stays with the chest flow).
        self.assertNotIn('pain_worse_movement', facts('yürüyünce göğsüm ağrıyor dinlenince geçiyor'))

    def test_size_wording_is_a_mass(self):
        self.assertEqual(facts('bileğimin üstünde fındık büyüklüğünde bir şişlik çıktı').get('wrist_mass'), 'var')
        found = facts('göz kapağımda nohut tanesi büyüklüğünde ağrısız şişlik var')
        self.assertEqual(found.get('eyelid_mass'), 'var')
        self.assertEqual(found.get('eyelid_pain'), 'yok')

    def test_facial_fullness_is_facial_pain(self):
        self.assertEqual(facts('yüzümde dolgunluk var').get('facial_pain'), 'var')

    def test_other_everyday_findings(self):
        cases = {
            'kulağım kaşınıyo dokununca acıyo': 'ear_itching', 'ağzım da kokuyo': 'bad_breath',
            'belimin yan tarafı ağrıyo': 'flank_pain', 'idrarım da yanıyo': 'burning_micturition',
            'su topladı': 'blisters', 'yeni bi krem sürdüm': 'contact_exposure',
            'kolumda halka şeklinde leke var': 'ring_shaped_rash', 'gümüş renkli pullar var': 'silvery_scales',
            'sarı kabuklu yaralar çıktı': 'yellow_crust_ooze', 'tırnağım batmış': 'ingrowing_nail',
            'sağ kaburgamın altı ağrıyo': 'right_upper_abdominal_pain', 'nabzım çok düşük': 'decreased_heart_rate',
            'aylardır sürekli bir endişe içindeyim': 'persistent_worry', 'saçlarım dökülüyo': 'hair_loss',
            'aşağıda kaşıntı var': 'vaginal_itching', 'beyaz kesik kesik akıntı var': 'thick_white_vaginal_discharge',
            'bazen ishal bazen kabızlık oluyo': 'recurrent_bowel_symptoms', 'yüzüm kızardı kaşınıyo': 'itching',
        }
        for text, token in cases.items():
            with self.subTest(text=text):
                self.assertEqual(facts(text).get(token), 'var', facts(text))

    def test_ankle_context_for_bare_wrist_word(self):
        found = facts('merdivende ayağım burkuldu bileğim şişti morardı')
        self.assertEqual(found.get('ankle_swelling'), 'var')
        self.assertEqual(found.get('bruising'), 'var')
        self.assertNotIn('wrist_swelling', found)


class Duration(unittest.TestCase):
    def test_duration_classes(self):
        self.assertEqual(duration_class(['3 aydir']), 'chronic')
        self.assertEqual(duration_class(['yillardir']), 'chronic')
        self.assertEqual(duration_class(['haftalardir']), 'long')
        self.assertEqual(duration_class(['2 gundur']), None)
        self.assertIn('yillardir', extract('dizim yıllardır ağrıyo')['durations'])

    def test_chronic_sinus_anchor_and_acute_conflict(self):
        chat, message, asked = play('3 aydır burnum tıkalı koku alamıyom yüzümde dolgunluk var')
        self.assertEqual(chat['facts'].get('sinus_over_three_months'), 'var')
        audit = {r['disease']: r for r in chat['last_assessment']['candidate_audit']}
        self.assertEqual(audit['chronic sinusitis']['compatibility'], 'supported')
        self.assertNotEqual(audit['acute sinusitis']['compatibility'], 'supported')
        self.assertIn('uzun süredir devam ettiği için doktor randevusu', message['text'])
        self.assertNotIn('birkaç gün içinde geçmezse', message['text'])

    def test_short_duration_keeps_home_text(self):
        chat = dict(facts={}, triage={}, durations=['2 gundur'])
        self.assertNotEqual(urgency_text(chat, 'home'), URGENCY_LONG)

    def test_fever_with_prompt_assessment_candidate_is_today(self):
        chat = dict(facts={'fever': 'var'}, triage={})
        self.assertEqual(urgency(chat, False, [dict(disease='pyelonephritis', compatibility='supported')]), 'today')
        self.assertEqual(urgency(dict(facts={}, triage={}), False,
                                 [dict(disease='pyelonephritis', compatibility='supported')]), 'home')


class NoteAfterResult(unittest.TestCase):
    def test_unclear_note_not_after_final_result(self):
        chat, message, asked = play('dizim yıllardır ağrıyo yürüdükçe artıyo dinlenince geçiyo')
        self.assertTrue(message.get('assessment_complete'))
        self.assertNotIn('Şu kısmı anlayamadım', message['text'])


class SexAgeAndMassNote(unittest.TestCase):
    """Round 5b (2026-12-08): sex/age read from the message; anatomy question only for a
    sex-specific candidate and never when stated; lump/swelling results carry a note."""

    def test_sex_and_age_are_read(self):
        self.assertEqual(extract('65 yaşındayım')['context'].get('age'), 65)
        self.assertEqual(extract('65 yaşında erkeğim')['context'], {'sex': 'male', 'age': 65})
        self.assertEqual(extract('kadınım aşağıda kaşıntı var')['context'].get('sex'), 'female')

    def test_anatomy_question_only_when_needed(self):
        chat, message, asked = play('65 yaşındayım gece 4 kere çişe kalkıyom idrarım zor başlıyo')
        self.assertIn('prostate_context', asked)
        for text in ('65 yaşında erkeğim gece 4 kere çişe kalkıyom idrarım zor başlıyo',
                     'kadınım gece 4 kere çişe kalkıyom idrarım zor başlıyo'):
            with self.subTest(text=text):
                self.assertNotIn('prostate_context', play(text)[2])
        self.assertNotIn('prostate_context', play('öksürüyom balgam çıkarıyom')[2])

    def test_stated_male_supports_prostate_candidate_and_is_not_listed_as_symptom(self):
        chat, message, asked = play('65 yaşında erkeğim gece 4 kere çişe kalkıyom idrarım zor başlıyo')
        self.assertIn('İyi huylu prostat büyümesi', message['text'])
        self.assertNotIn('Prostat anatomisinin bulunması', message['text'])
        self.assertIn('yaş: 65', message['text'])

    def test_mass_note_on_lump_results(self):
        chat, message, asked = play('bileğimin üstünde fındık büyüklüğünde bir şişlik çıktı')
        self.assertTrue(message.get('assessment_complete'))
        self.assertIn('Yeni çıkan veya büyüyen şişlikleri doktorunuza gösterin.', message['text'])
        chat, message, asked = play('öksürüyom balgam çıkarıyom')
        self.assertNotIn('büyüyen şişlikleri', message['text'])


if __name__ == '__main__':
    unittest.main()
