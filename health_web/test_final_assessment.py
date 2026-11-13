"""Five-answer and early-stop summary regressions; not clinical validation."""
import unittest
try:
    from .app import create_app
    from .model_102 import suggest
    from .response_presentation import supported_leader
except ImportError:
    from app import create_app
    from model_102 import suggest
    from response_presentation import supported_leader

FIRST='Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.'

class FinalAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client();self.token=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        r=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.token})
        self.assertEqual(r.status_code,200,r.json)
        return r.json

    def test_actual_respiratory_conversation_final_after_fifth_answer(self):
        result=self.send(FIRST)
        self.assertEqual(len(result['message']['candidates']),3)
        self.assertIn('Olası Hastalıklar',result['message']['text'])
        answers=['Evet kaslarımda ağrı var','Evet öksürüyorum','Evet burnum tıkalı',
                 'Evet hapşırma var','Evet sesim kısık']
        asked=[]
        for index,answer in enumerate(answers):
            asked.append(result['chat']['active_question'])
            result=self.send(answer)
            if index<4:self.assertNotEqual(result['message']['presentation']['mode'],'final')
        msg=result['message'];facts={i['id']:i['value'] for i in result['chat']['observations']}
        self.assertTrue(all(facts[k]=='var' for k in ('sore_throat','fever','fatigue','muscle_pain','cough','blocked_nose','sneezing','hoarse_voice')))
        self.assertEqual(msg['presentation']['mode'],'final')
        self.assertTrue(msg['assessment_complete']);self.assertTrue(result['chat']['assessment_complete'])
        self.assertIn('Değerlendirme tamamlandı',msg['text']);self.assertIn('Yeni bir belirti',msg['text'])
        self.assertEqual(msg['questions'],[]);self.assertIsNone(result['chat']['active_question'])
        self.assertEqual(len(set(asked)),5)
        self.assertIn('Size Önerilerim',msg['text']);self.assertIn('Ne Zaman Doktora Başvurmalısınız?',msg['text'])
        self.assertNotIn('biraz daha bilgiye ihtiyacım var',msg['text'])
        raw=suggest(list(facts))
        self.assertEqual(msg['presentation']['lead_condition'],(supported_leader(raw['candidate_audit']) or {}).get('disease'))
        self.assertNotIn('model_score',str(msg))

    def test_final_keeps_denials_and_unknowns_separate(self):
        result=self.send(FIRST)
        for answer in ['Evet','Hayır','Emin değilim','Hayır','Emin değilim']:
            result=self.send(answer)
        msg=result['message'];facts={f['id']:f['value'] for f in result['chat']['observations']}
        self.assertTrue(msg['assessment_complete'])
        self.assertIn('Olmadığını belirttikleriniz',msg['text'])
        self.assertIn('Emin olmadığınız belirtiler',msg['text'])
        raw=suggest([k for k,v in facts.items() if v=='var'],[k for k,v in facts.items() if v=='yok'],[k for k,v in facts.items() if v=='bilmiyorum'])
        self.assertEqual([c['disease'] for c in msg['candidates']],[c['disease'] for c in raw['candidates']])

    def test_early_stop_is_summary_and_safety_still_preempts(self):
        self.send(FIRST)
        stopped=self.send('bitir')['message']
        self.assertEqual(stopped['status'],'assessment_finished')
        self.assertEqual(stopped['completion_reason'],'early_stop')
        self.assertIn('Değerlendirme tamamlandı',stopped['text'])
        self.assertIn('Boğaz ağrısı',stopped['text'])
        self.assertNotIn('model_score',str(stopped))
        urgent=self.send('Göğsüm ağrıyor ve nefesim daralıyor.')['message']
        self.assertEqual(urgent['status'],'emergency');self.assertIn('112',urgent['text'])
        self.assertNotIn('Değerlendirme tamamlandı',urgent['text'])

    def test_new_symptom_after_final_recomputes_without_extra_questions(self):
        self.send(FIRST)
        for _ in range(5):self.send('Evet')
        result=self.send('Başım dönüyor.')
        self.assertIn('dizziness',{f['id'] for f in result['chat']['observations']})
        self.assertEqual(result['message']['presentation']['mode'],'final')
        self.assertIn('dizzy_avoid',{i['id'] for i in result['message']['recommendations']['avoid']})
        self.assertEqual(result['message']['questions'],[])

    def test_generic_repeated_update_messages_removed(self):
        self.send(FIRST)
        msg=self.send('Emin değilim')['message']
        self.assertNotIn('önceki önerilerin bazıları artık uygun değil',msg['text'])
        self.assertNotIn('önceki bakım ve başvuru önerileri geçerliliğini koruyor',msg['text'])

if __name__=='__main__':unittest.main()
