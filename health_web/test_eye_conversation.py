"""Regression for reported eye symptoms and followup narratives."""
import unittest
try:
    from .app import create_app
    from .turkish_nlp import extract
    from .symptom_compatibility import canonical
except ImportError:
    from app import create_app
    from turkish_nlp import extract
    from symptom_compatibility import canonical


class EyeConversationTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
        self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        response=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200,response.json)
        return response.json

    def test_daily_eye_forms_and_denials(self):
        for subject in ['Gözüm','Gözlerim']:
            for phrase,token,value in [('kızarıyor','redness_of_eyes','var'),
                                      ('kızarmıyor','redness_of_eyes','yok'),
                                      ('sulanıyor','watery_eyes','var'),
                                      ('sulanmıyor','watery_eyes','yok')]:
                with self.subTest(subject=subject,phrase=phrase):
                    self.assertEqual(extract(subject+' '+phrase)['facts'],{token:value})

    def test_explicit_symptom_does_not_answer_unrelated_pending_question(self):
        self.assertEqual(extract('Evet, gözlerim sulanıyor.','eye_one_then_other')['facts'],{'watery_eyes':'var'})
        self.assertEqual(extract('Hayır, iki gözümde de aynı anda başladı.','eye_one_then_other')['facts'],{'eye_one_then_other':'yok'})

    def assert_narrative(self,result):
        message=result['message']
        self.assertTrue(message['candidates'])
        for candidate in message['candidates']:
            self.assertTrue(candidate['explanation'])
            if message.get('presentation',{}).get('mode')=='followup':
                self.assertNotIn(candidate['explanation'],message['text'])
            else:self.assertIn(candidate['explanation'],message['text'])
        self.assertTrue(message['sources'])

    def test_three_turn_eye_conversation_preserves_facts_and_explanations(self):
        first=self.send('Gözlerim kızarıyor ve kaşınıyor.')
        initial={o['id']:o['value'] for o in first['chat']['observations']}
        self.assertEqual(initial,{'redness_of_eyes':'var','itchy_eyes':'var'})
        self.assert_narrative(first)
        second=self.send('Evet, gözlerim sulanıyor.')
        self.assert_narrative(second)
        third=self.send('Hayır, iki gözümde de aynı anda başladı.')
        self.assert_narrative(third)
        final={o['id']:o['value'] for o in third['chat']['observations']}
        self.assertEqual(final['eye_one_then_other'],'yok')
        for token,value in initial.items():self.assertEqual(final[token],value)
        self.assertEqual(final['watery_eyes'],'var')
        for result in (first,second,third):
            known=canonical([o['id'] for o in result['chat']['observations']])
            for q in result['message']['questions']:
                if q.get('id'):self.assertFalse(canonical([q['id']]) & known)
        # With no change in ranking, summaries must still be in the displayed text.
        repeated=self.send('Başka ne olabilir?')
        self.assertFalse(repeated['message']['result_updated'])
        self.assert_narrative(repeated)

    def test_denied_eye_symptoms_are_not_asked_again(self):
        first=self.send('Gözlerim kızarıyor ama gözlerim kaşınmıyor.')
        later=self.send('Emin değilim')
        for result in (first,later):
            facts={o['id']:o['value'] for o in result['chat']['observations']}
            self.assertEqual(facts['redness_of_eyes'],'var')
            self.assertEqual(facts['itchy_eyes'],'yok')
            for q in result['message']['questions']:
                self.assertNotIn(q.get('id'),('redness_of_eyes','itchy_eyes'))


if __name__=='__main__':unittest.main()
