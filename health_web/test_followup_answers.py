"""Parametric checks for a question-type layer, independent of disease ranking."""
import unittest
from health_web.followup_answers import describe, process
from health_web.turkish_nlp import extract


class TypedAnswerTests(unittest.TestCase):
    def parse(self,text,question):
        spec=describe(question)
        parsed=extract(text,question.get('id') if spec['type']=='binary' else None)
        result=process(text,parsed,spec)
        return result,parsed

    def test_binary_variants_across_symptoms(self):
        for token in ('fever','cough','sore_throat','dizziness','trembling'):
            for reply,value in [('Evet var','var'),('Hayır yok','yok'),('Bilmiyorum','bilmiyorum'),
                                ('Ara sıra oluyor','var'),('Mevcut','var'),('Pek emin değilim','bilmiyorum')]:
                with self.subTest(token=token,reply=reply):
                    result,parsed=self.parse(reply,dict(id=token,text='Var mı?'))
                    self.assertTrue(result['handled'])
                    self.assertEqual(parsed['facts'][token],value)

    def test_answer_and_new_symptom_without_unrelated_confirmation(self):
        result,parsed=self.parse('Evet, ayrıca öksürüyorum.',dict(id='fever',text='Ateş var mı?'))
        self.assertEqual(parsed['facts'],dict(fever='var',cough='var'))
        result,parsed=self.parse('Evet, gözlerim sulanıyor.',dict(id='eye_one_then_other',text='İki gözde mi?'))
        self.assertNotIn('eye_one_then_other',parsed['facts'])
        self.assertEqual(parsed['facts']['watery_eyes'],'var')

    def test_location_and_severity_are_context_for_different_sites(self):
        for key in ('abdominal_pain_location','headache_location'):
            for reply,site in [('Alt kısmı','alt'),('Sağda','sag')]:
                result,parsed=self.parse(reply,dict(context_key=key,text='Nerede?'))
                self.assertEqual(parsed['context'][key],site)
        for key in ('abdominal_severity','headache_severity'):
            for reply,value in [('Hafif','mild'),('Orta şiddetli ağrı var','moderate'),('Çok şiddetli','severe')]:
                result,parsed=self.parse(reply,dict(context_key=key,text='Şiddeti?'))
                self.assertEqual(parsed['context'][key],value)
                if key=='headache_severity':
                    self.assertNotIn('abdominal_severity',parsed['context'])
                    self.assertNotIn('severe_abdominal_pain',parsed['triage'])
            result,parsed=self.parse('Evet var',dict(context_key=key,text='Şiddeti?'))
            self.assertTrue(result['needs_clarification'])
            self.assertNotIn(key,parsed['context'])

    def test_onset_manner_and_time_are_separate_even_with_new_symptoms(self):
        question=dict(context_key='abdominal_onset',text='Ne zaman ve nasıl?')
        for reply,expected in [('Bu sabah aniden başladı, ayrıca öksürüyorum.',
                                dict(abdominal_onset='sudden',abdominal_onset_time='bu sabah')),
                               ('İki saat önce',dict(abdominal_onset_time='iki saat once')),
                               ('Yavaş yavaş',dict(abdominal_onset='gradual'))]:
            result,parsed=self.parse(reply,question)
            for key,value in expected.items():self.assertEqual(parsed['context'][key],value)
            if 'abdominal_onset' not in expected:self.assertNotIn('abdominal_onset',parsed['context'])
        for kind,reply in [('onset_time','aniden'),('onset_mode','bu sabah')]:
            result,parsed=self.parse(reply,dict(context_key='custom',question_type=kind,text='Başlangıç?'))
            self.assertTrue(result['needs_clarification'])

    def test_explanations_never_become_model_features(self):
        result,parsed=self.parse('İş yerindeyken oluyor.',dict(id='trigger_details',question_type='explanation',text='Tarif edin'))
        self.assertEqual(parsed['context']['trigger_details'],'İş yerindeyken oluyor.')
        self.assertNotIn('trigger_details',parsed['facts'])


if __name__=='__main__':unittest.main()
