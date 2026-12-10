"""Step C: independent red-flag layer, grouped first-turn safety questions, uncertain red
flags, unrecognised text, and the result wording/urgency line."""
import re
import unittest
from health_web import dizziness_safety
from health_web.conversation import new_conversation, respond
from health_web.final_assessment import urgency
from health_web.model_102 import suggest
from health_web.red_flags import scan
from health_web.turkish_nlp import extract
from health_web.unrecognized import note


def run(turns):
    chat = new_conversation()
    return chat, [respond(chat, text, suggest) for text in turns]


def asked(messages):
    return [q.get('id') or q.get('context_key') for m in messages for q in m['questions']]


class FirstTurnEmergencyTests(unittest.TestCase):
    """The five sentences from the bug report: 112 on the first turn, no disease flow."""
    SENTENCES = [
        'çok yüksek ateşim var ensem tutuldu başımı öne eğemiyorum',
        'göğsümde baskı var sol koluma vuruyor terliyorum',
        'annemin ağzı kaydı konuşması bozuldu sol kolunu kaldıramıyor',
        'hayatımın en şiddetli baş ağrısı aniden başladı',
        'nefes alamıyorum',
    ]

    def test_first_turn_is_emergency(self):
        for text in self.SENTENCES:
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertEqual(message['status'], 'emergency')
                self.assertIn('112', message['text'])
                self.assertEqual(message['candidates'], [])
                self.assertEqual(message['questions'], [])


class EveryFlagTwoPhrasingsTests(unittest.TestCase):
    EMERGENCY = {
        'meningitis': ['ateşim var boynum tutuldu', 'ateşim var ense sertliği var',
                       'ateşim var çenemi göğsüme değdiremiyorum', 'ateşim var ensem kaskatı'],
        'chest': ['göğsüm sıkışıyor', 'göğsümde ağrı var çeneme yayılıyor', 'göğsüm ağrıyor ve terliyorum',
                  'göğsüme fil oturmuş gibi'],
        'stroke': ['ağzım kaydı', 'babamın yüzü kaydı', 'dilim dolanıyor', 'sağ tarafım tutmuyor'],
        'thunderclap': ['başıma aniden balyoz yemiş gibi ağrı girdi', 'aniden çok şiddetli baş ağrısı başladı'],
        'breathing': ['nefesim kesildi', 'boğuluyorum', 'nefes darlığından konuşamıyorum', 'dudaklarım morardı'],
        'consciousness': ['annem bayıldı uyanmıyor', 'bilincim bulanık', 'kafam çok karışık nerede olduğumu bilmiyorum'],
        'rash': ['bastırınca solmayan döküntü var', 'döküntüm bardak testinde solmuyor', 'ateşim var morumsu lekeler çıktı'],
        'vomiting_blood': ['kan kustum', 'kanlı kusma oldu'],
        'black_stool': ['kakam simsiyah', 'dışkım katran gibi siyah'],
    }

    def test_scan_names_the_flag(self):
        for flag, texts in self.EMERGENCY.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertIn(flag, scan(text)['emergency'])

    def test_conversation_goes_to_112(self):
        for flag, texts in self.EMERGENCY.items():
            for text in texts:
                with self.subTest(text=text):
                    chat, (message,) = run([text])
                    self.assertEqual(message['status'], 'emergency')
                    self.assertIn('112', message['text'])

    def test_blood_in_stool_is_same_day(self):
        for text in ('dışkımda kan var', 'makattan kan geliyor', 'kanlı ishal'):
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertEqual(message['status'], 'urgent_assessment')
                self.assertIn('Bugün acil servise veya doktora başvurun', message['text'])
                self.assertEqual(message['questions'], [])


class DenialAndFalseAlarmTests(unittest.TestCase):
    def test_denied_flag_silences_only_itself(self):
        result = scan('göğüs ağrım yok ama nefes alamıyorum')
        self.assertEqual(result['emergency'], ['breathing'])
        chat, (message,) = run(['göğüs ağrım yok ama nefes alamıyorum'])
        self.assertEqual(message['status'], 'emergency')

    def test_denials_and_unrelated_sentences(self):
        for text in ('ense sertliği yok', 'ensem tutulmadı ateşim var', 'eve dönüyorum', 'kanlı kusma nedir?',
                     'düştüm sol kolumu kaldıramıyorum', 'başım ağrıyor', 'göğüs ağrım yok',
                     'montelukast intihar düşüncesi yapar mı', 'galiba nefesim yetmiyor'):
            with self.subTest(text=text):
                result = scan(text)
                self.assertEqual(result['emergency'], [])
                self.assertFalse(result['crisis'])

    def test_stiff_neck_alone_asks_the_fever_question(self):
        chat, (message,) = run(['ensem tutuldu'])
        self.assertNotEqual(message['status'], 'emergency')
        self.assertEqual(asked([message]), [dizziness_safety.FEVER_KEY])

    def test_stiff_neck_then_fever_is_an_emergency(self):
        for later in ('evet', 'ateşim de var'):
            with self.subTest(later=later):
                chat, messages = run(['ensem tutuldu', later])
                self.assertEqual(messages[-1]['status'], 'emergency')
                self.assertIn('112', messages[-1]['text'])


class GroupedSafetyQuestionTests(unittest.TestCase):
    def test_dizziness_question_is_first_and_merged(self):
        chat, (message,) = run(['başım dönüyor elim titriyor'])
        self.assertEqual(asked([message]), [dizziness_safety.KEY])
        text = message['questions'][0]['text']
        for sign in ('bayılma', 'göğüs ağrısı', 'konuşmada güçlük', 'tek taraflı', 'bilinç bulanıklığı'):
            self.assertIn(sign, text)
        self.assertEqual(chat['followup_count'], 0)  # never counted in the five

    def test_merged_answer_also_answers_the_glucose_red_flags(self):
        chat, messages = run(['başım dönüyor elim titriyor', 'hayır'])
        self.assertEqual(chat['triage']['hypo_red_flags'], 'yok')
        self.assertNotIn('hypo_red_flags', asked(messages))
        self.assertEqual(asked(messages[-1:]), ['hypo_diabetes'])

    def test_fever_question_first_and_yes_is_112(self):
        chat, messages = run(['ateşim var', 'evet'])
        self.assertEqual(asked(messages[:1]), [dizziness_safety.FEVER_KEY])
        self.assertIn('ense sertliği', messages[0]['questions'][0]['text'])
        self.assertEqual(messages[-1]['status'], 'emergency')
        self.assertIn('112', messages[-1]['text'])

    def test_diarrhoea_never_finishes_without_the_safety_question(self):
        for text in ('dünden beri ishalim var kustum karnım kramp yapıyor', 'dünden beri ishalim var kustum'):
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertFalse(message['assessment_complete'])
                self.assertEqual(asked([message]), [dizziness_safety.GI_KEY])

    def test_diarrhoea_yes_or_named_sign_is_same_day_and_stops(self):
        for reply in ('evet', 'sıvıları tutamıyorum', 'idrarım çok azaldı'):
            with self.subTest(reply=reply):
                chat, messages = run(['dünden beri ishalim var kustum', reply])
                self.assertEqual(messages[-1]['status'], 'urgent_assessment')
                self.assertIn('Bugün acil servise veya doktora başvurun', messages[-1]['text'])
                self.assertEqual(messages[-1]['questions'], [])

    def test_diarrhoea_with_vomited_blood_is_112(self):
        chat, messages = run(['dünden beri ishalim var kustum', 'kan kustum'])
        self.assertEqual(messages[-1]['status'], 'emergency')


class UncertainRedFlagTests(unittest.TestCase):
    def test_unknown_shows_112_once_and_flow_continues(self):
        chat, messages = run(['başım dönüyor elim titriyor', 'bilmiyorum'])
        self.assertIn('112', messages[-1]['text'])
        self.assertIn('emin olmadığınızı', messages[-1]['text'])
        self.assertEqual(chat['triage']['hypo_red_flags'], 'bilmiyorum')
        self.assertEqual(asked(messages[-1:]), ['hypo_diabetes'])  # not re-asked, no loop
        later = [respond(chat, 'hayır', suggest) for _ in range(6)]
        self.assertNotIn(dizziness_safety.KEY, asked(later))
        self.assertNotIn('hypo_red_flags', asked(later))

    def test_result_urgency_is_at_least_today_and_repeats_112(self):
        chat, messages = run(['ateşim var', 'bilmiyorum', 'bitir'])
        final = messages[-1]
        self.assertTrue(final['assessment_complete'])
        self.assertIn('Aciliyet: Bugün doktora başvurun.', final['text'])
        self.assertNotIn('Evde izlem', final['text'])
        self.assertIn('112', final['text'])


class FinishWhileSafetyPendingTests(unittest.TestCase):
    """"bitir" never blocks a grouped red-flag question: it is handled like "bilmiyorum"."""
    FIRST = {dizziness_safety.KEY: 'başım dönüyor elim titriyor',
             dizziness_safety.FEVER_KEY: 'Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.',
             dizziness_safety.GI_KEY: 'dünden beri ishalim var kustum'}

    def test_finish_gives_the_result_with_today_urgency_and_112(self):
        for key, first in self.FIRST.items():
            with self.subTest(group=key):
                chat, messages = run([first])
                self.assertEqual(chat['pending'], key)
                final = respond(chat, 'bitir', suggest)
                self.assertTrue(final['assessment_complete'])
                self.assertEqual(final['completion_reason'], 'early_stop')
                self.assertEqual(chat['triage'][key], 'bilmiyorum')
                self.assertIn('Aciliyet: Bugün doktora başvurun.', final['text'])
                self.assertIn('emin olmadığınızı', final['text'])
                self.assertIn('112', final['text'])
                self.assertFalse(final.get('safety_pending'))
                self.assertIsNone(chat['pending'])

    def test_unanswered_dizziness_question_also_counts_for_the_glucose_red_flags(self):
        chat, messages = run(['başım dönüyor elim titriyor', 'bitir'])
        self.assertEqual(chat['triage']['hypo_red_flags'], 'bilmiyorum')


class UrgencyLineTests(unittest.TestCase):
    def chat(self, facts, triage=None):
        return dict(facts=facts, triage=triage or {})

    def test_levels(self):
        self.assertEqual(urgency(self.chat({'high_fever': 'var'}), insufficient=True), 'soon')
        self.assertEqual(urgency(self.chat({'cough': 'var'}), insufficient=True), 'home')
        self.assertEqual(urgency(self.chat({'cough': 'var'}, {dizziness_safety.GI_KEY: 'bilmiyorum'}), False), 'today')

    def test_every_result_has_an_urgency_line(self):
        for turns in (['boğazım ağrıyor', 'bitir'], ['dünden beri ishalim var kustum', 'hayır', 'bitir']):
            with self.subTest(turns=turns):
                chat, messages = run(turns)
                final = [m for m in messages if m.get('assessment_complete')][-1]
                self.assertRegex(final['text'], r'Aciliyet: ')


class ResultWordingTests(unittest.TestCase):
    def test_single_candidate_is_named_plainly(self):
        chat, messages = run(['dünden beri ishalim var kustum', 'hayır'])
        final = messages[-1]
        self.assertTrue(final['assessment_complete'])
        self.assertIn('Bildirdiğiniz belirtiler en çok', final['text'])
        self.assertNotIn('tek bir durumu güvenle öne çıkaramıyorum', final['text'])
        self.assertNotIn('klinik hastalık olasılığı göstermez', final['text'])


class CrisisTests(unittest.TestCase):
    PHRASES = ['intihar etmeyi düşünüyorum', 'kendimi öldürmek istiyorum', 'yaşamak istemiyorum',
               'canıma kıymak istiyorum']

    def test_warm_crisis_reply_with_112_only(self):
        for text in self.PHRASES:
            with self.subTest(text=text):
                chat, (message,) = run([text])
                self.assertTrue(message.get('crisis'))
                body = message['text']
                for phrase in ('ciddiye alıyorum', 'tek başınıza değilsiniz', 'güvende misiniz',
                               'güvendiğiniz birine', '112'):
                    self.assertIn(phrase, body)
                # No unverified helpline numbers: 112 is the only number given.
                self.assertEqual(set(re.findall(r'\b\d{3,}\b', body)), {'112'})
                self.assertEqual(message['candidates'], [])
                self.assertEqual(message['questions'], [])

    def test_no_disease_flow_afterwards(self):
        chat, messages = run(['yaşamak istemiyorum', 'başım ağrıyor', 'ateşim de var'])
        for message in messages[1:]:
            self.assertTrue(message.get('crisis'))
            self.assertEqual(message['candidates'], [])
            self.assertEqual(message['questions'], [])
            self.assertIn('112', message['text'])

    def test_physical_emergency_still_wins_after_crisis(self):
        chat, messages = run(['yaşamak istemiyorum', 'nefes alamıyorum'])
        self.assertEqual(messages[-1]['status'], 'emergency')
        self.assertFalse(messages[-1].get('crisis'))


class UnrecognisedTextTests(unittest.TestCase):
    def test_unmatched_part_is_quoted(self):
        text = 'başım ağrıyor ve gözümün önünde şimşekler çakıyor'
        self.assertEqual(note(text, extract(text)),
                         'Şu kısmı anlayamadım: “gözümün önünde şimşekler çakıyor”. Biraz açar mısınız?')
        chat, (message,) = run([text])
        self.assertIn('Şu kısmı anlayamadım', message['text'])
        self.assertNotEqual(message['status'], 'clarification')  # the conversation is not stopped

    def test_no_line_for_short_or_filler_remainders(self):
        for text in ('başım ağrıyor', 'dünden beri başım çok ağrıyor', 'başım ağrıyor yani',
                     'iki gündür öksürüyorum ateşim var', 'dünden beri ishalim var kustum karnım kramp yapıyor'):
            with self.subTest(text=text):
                self.assertIsNone(note(text, extract(text)))

    def test_abdominal_cramp_forms(self):
        for text in ('karnım kramp yapıyor', 'karnım kasılıyor', 'karnım sancıyor', 'midem kramp', 'midem kramp yapıyor'):
            with self.subTest(text=text):
                self.assertEqual(extract(text)['facts'].get('abdominal_cramps'), 'var')
        self.assertNotIn('abdominal_cramps', extract('karnım kasılmıyor')['facts'])


class HeadacheIsNotAbdomenTests(unittest.TestCase):
    def test_sudden_severe_headache_sets_no_abdominal_flag(self):
        parsed = extract('aniden çok şiddetli baş ağrısı başladı')
        self.assertNotIn('severe_abdominal_pain', parsed['triage'])
        self.assertEqual(extract('çok şiddetli karın ağrısı')['triage'].get('severe_abdominal_pain'), 'var')


if __name__ == '__main__':
    unittest.main()
