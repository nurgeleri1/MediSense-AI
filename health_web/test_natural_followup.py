"""Natural followup and source presentation regressions; not clinical validation."""
import unittest
from unittest.mock import patch
try:
    from .app import create_app
    from .turkish_nlp import extract
    from .model_102 import suggest
    from .health_recommendations import recommend
    from .source_links import unique_sources, document_key
except ImportError:
    from app import create_app
    from turkish_nlp import extract
    from model_102 import suggest
    from health_recommendations import recommend
    from source_links import unique_sources, document_key

FIRST='Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.'
SECOND='Evet, kaslarım da ağrıyor ve kendimi çok yorgun hissediyorum.'


class NaturalFollowupTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
        self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        result=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(result.status_code,200,result.json)
        return result.json

    def test_positive_negative_unknown_and_extra_symptom_extraction(self):
        cases=[('Evet, kaslarım ağrıyor',{'muscle_pain':'var'}),
               (SECOND,{'muscle_pain':'var','fatigue':'var'}),
               ('Hayır, kaslarım da ağrımıyor ve öksürüyorum.',{'muscle_pain':'yok','cough':'var'}),
               ('Emin değilim, kaslarım da ağrıyor gibi.',{'muscle_pain':'bilmiyorum'}),
               ('Evet, kaslarım da ağrıyor; ayrıca midem bulanıyor.',{'muscle_pain':'var','nausea':'var'})]
        for text,facts in cases:
            with self.subTest(text=text):self.assertEqual(extract(text,'muscle_pain')['facts'],facts)

    def test_two_turn_regression_updates_evidence_and_advances_question(self):
        self.send(FIRST)
        first=self.send('Hayır')  # grouped fever red-flag question first (step C)
        self.assertEqual(first['chat']['active_question'],'muscle_pain')
        self.assertEqual(first['message']['questions'][0]['text'],'Kaslarınızda ağrı var mı?')
        target=(recommend.__module__.rsplit('.',1)[0]+'.conversation.recommend') if '.' in recommend.__module__ else 'conversation.recommend'
        with patch(target,wraps=recommend) as advice:
            second=self.send(SECOND)
        advice.assert_called_once()
        facts={i['id']:i['value'] for i in second['chat']['observations']}
        self.assertEqual(facts,{'sore_throat':'var','fever':'var','fatigue':'var','muscle_pain':'var'})
        self.assertEqual(len(second['chat']['observations']),4)
        self.assertEqual(advice.call_args.args[0]['muscle_pain'],'var')
        self.assertNotEqual(second['chat']['active_question'],'muscle_pain')
        self.assertNotIn('Son mesajımdaki kısa soruya yanıt',second['message']['text'])
        expected=suggest(list(facts))
        self.assertEqual([c['disease'] for c in second['message']['candidates']],[c['disease'] for c in expected['candidates']])
        flu=next(c for c in second['message']['candidates'] if c['disease']=='flu')
        self.assertIn('Kas ağrısı',flu['matched_symptoms'])
        self.assertIn('Kas ağrısı',second['message']['text'])
        for q in second['message']['questions']:self.assertNotIn(q['id'],facts)
        # Re-evaluation can legitimately return the same existing safe advice.
        self.assertTrue(second['message']['recommendations']['care'])

    def test_negative_and_unknown_answers_keep_original_facts_and_are_not_reasked(self):
        for reply,value in [('Hayır, kaslarım ağrımıyor.','yok'),
                            ('Emin değilim, kaslarım da ağrıyor gibi.','bilmiyorum')]:
            with self.subTest(reply=reply):
                client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token']
                def send(text):return client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf}).json
                send(FIRST);response=send(reply)
                facts={f['id']:f['value'] for f in response['chat']['observations']}
                self.assertEqual(facts['muscle_pain'],value)
                self.assertEqual(facts['fever'],'var');self.assertEqual(facts['sore_throat'],'var')
                self.assertEqual(facts['fatigue'],'var')
                self.assertNotIn('muscle_pain',[q['id'] for q in response['message']['questions']])
                self.assertNotIn('Son mesajımdaki kısa soruya yanıt',response['message']['text'])

    def test_additional_symptom_does_not_confirm_unrelated_question(self):
        result=extract('Evet, gözlerim sulanıyor.','eye_one_then_other')
        self.assertEqual(result['facts'],{'watery_eyes':'var'})

    def test_duplicate_mentions_produce_one_observation(self):
        self.send(FIRST)
        result=self.send('Evet, kaslarım da ağrıyor; kas ağrım var, halsizim ve yorgunum.')
        ids=[i['id'] for i in result['chat']['observations']]
        self.assertEqual(ids.count('muscle_pain'),1);self.assertEqual(ids.count('fatigue'),1)

    def test_question_reason_is_separate_from_text(self):
        self.send(FIRST)
        message=self.send('Hayır')['message'];q=message['questions'][0]  # after the fever red-flag question
        self.assertTrue(q['reason']);self.assertTrue(q['related_conditions'])
        self.assertNotIn(q['reason'],q['text']);self.assertNotIn(q['reason'],message['text'])

    def test_url_deduplication_preserves_distinct_query_documents(self):
        a={'id':'a','url':'https://www.nhs.uk/conditions/flu/','title':'First','checked_on':'2026-10-19'}
        b=dict(a,id='b',url='https://www.nhs.uk/conditions/flu#care')
        c=dict(a,id='a',url='https://example.org/doc?id=1')
        d=dict(a,id='a',url='https://example.org/doc?id=2')
        self.assertEqual(unique_sources([a,b,c,d]),[a,c,d])

    def test_chat_sources_have_unique_document_urls(self):
        self.send(FIRST);message=self.send(SECOND)['message']
        for refs in (message['sources'],message['recommendations']['sources']):
            self.assertEqual(len(refs),len({document_key(r) for r in refs}))


if __name__=='__main__':unittest.main()
