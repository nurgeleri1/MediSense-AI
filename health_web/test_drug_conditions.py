"""Clinical presentation and drug-for-condition conversation regressions."""
import unittest
from unittest.mock import Mock
from urllib.parse import urlparse
try:
    from .app import create_app, existing_assistant
    from .conversation import new_conversation, respond
    from .drug_conditions import knowledge as indications
    from .medicines import knowledge as medicines
except ImportError:
    from app import create_app, existing_assistant
    from conversation import new_conversation, respond
    from drug_conditions import knowledge as indications
    from medicines import knowledge as medicines


def panic_result():
    return dict(status='possible_conditions',questions=[],candidates=[
        dict(disease='Panic disorder',display_name='Panik bozukluğu',matched_symptoms=['nausea','dizziness']),
        dict(disease='Panic attack',display_name='Panik atak',matched_symptoms=['nausea','dizziness'])])


class DrugConditionTests(unittest.TestCase):
    def setUp(self):
        self.chat=new_conversation()
        self.engine=Mock(return_value=panic_result())

    def send(self,text):
        return respond(self.chat,text,self.engine,existing_assistant().EMERGENCY)

    def test_reported_conversation_with_mocked_panic_candidates(self):
        first=self.send('midem bulanıyor başım dönüyor')
        self.assertEqual(first['candidates'],[])
        self.assertEqual(first['status'],'need_more_information')
        self.assertNotIn('Panik',first['text'])
        self.assertIn('daha fazla bilgi',first['text'])
        self.assertTrue(first['questions'])
        self.assertEqual(self.chat['last_candidates'],[])
        second=self.send('arveles içsem işe yarar mı')
        self.assertEqual(second['status'],'drug_for_condition')
        self.assertIn('Hangi yakınma veya hastalık',second['text'])
        self.assertNotIn('tam adı, gücü ve formu',second['text'])
        third=self.send('panik atak için işe yarar mı')
        self.assertEqual(third['status'],'drug_for_condition')
        self.assertIn('Arveles panik atak tedavisi için kullanılan bir ilaç değildir',third['text'])
        self.assertTrue(third['sources'])
        self.assertEqual(third['candidates'],[])
        self.assertFalse(third['is_diagnosis'])
        self.assertEqual(self.chat['facts'],{'nausea':'var','dizziness':'var'})
        self.engine.assert_called_once_with(['dizziness','nausea'],negative=[],uncertain=[],model_name='logistic_regression')

    def test_reported_conversation_with_real_lr_model(self):
        client=create_app().test_client()
        csrf=client.get('/api/bootstrap').json['csrf_token']
        answers=[]
        for text in ['midem bulanıyor başım dönüyor','arveles içsem işe yarar mı','panik atak için?']:
            response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
            self.assertEqual(response.status_code,200)
            answers.append(response.json['message'])
        self.assertGreaterEqual(len(answers[0]['candidates']),1)
        self.assertLessEqual(len(answers[0]['candidates']),3)
        self.assertNotIn('panic disorder',[c['disease'] for c in answers[0]['candidates']])
        self.assertNotIn('Panik bozukluğu:',answers[0]['text'])
        self.assertNotIn('Panik atağı:',answers[0]['text'])
        self.assertEqual(answers[-1]['status'],'drug_for_condition')
        self.assertIn('Arveles panik atak',answers[-1]['text'])

    def test_physical_panic_features_alone_do_not_create_psychiatric_suggestion(self):
        answer=self.send('Çarpıntım var ve titriyorum.')
        self.assertEqual(answer['candidates'],[])
        self.assertEqual(answer['status'],'need_more_information')
        self.assertNotIn('Panik atak:',answer['text'])

    def test_requested_onset_answer_stays_in_health_context(self):
        self.send('Midem bulanıyor başım dönüyor.')
        answer=self.send('3 gündür böyle.')
        self.assertEqual(answer['status'],'need_more_information')
        self.assertIn('süreyi de not ettim',answer['text'])
        self.assertEqual(answer['candidates'],[])
        self.assertEqual(self.chat['durations'],['3 gundur'])

    def test_other_supported_model_candidates_are_not_replaced_by_invented_names(self):
        self.engine.return_value['candidates'].append(dict(disease='Influenza',display_name='Grip',matched_symptoms=['cough','fatigue']))
        answer=self.send('Öksürüyorum ve halsizim.')
        self.assertEqual([c['disease'] for c in answer['candidates']],['Influenza'])

    def test_direct_arveles_panic_question_has_sourced_negative_indication(self):
        for text in ['Arveles panik atağa iyi gelir mi?', 'Arveles panik atak için kullanılır mı?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_for_condition')
                self.assertIn('kullanım alanları arasında yer almıyor',answer['text'])
                self.assertTrue(answer['sources'])
                self.assertNotIn('kullanabilirsiniz',answer['text'])
                self.assertIn('doktor veya eczacınıza',answer['text'])
        self.engine.assert_not_called()

    def test_parol_flu_and_cold_distinguish_symptoms_from_cure(self):
        for text in ['Parol gribe iyi gelir mi?', 'Parol soğuk algınlığı için işe yarar mı?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_for_condition')
                self.assertIn('ateş ve ağrı',answer['text'])
                self.assertIn('virüsü ortadan kaldırmaz',answer['text'])
                self.assertIn('standart',answer['text'])
                self.assertTrue(any(urlparse(s['url']).hostname=='www.nhs.uk' for s in answer['sources']))
        self.engine.assert_not_called()

    def test_augmentin_cold_and_flu_not_viral_treatment(self):
        for text in ['Augmentin soğuk algınlığına iyi gelir mi?', 'Augmentin gribe iyi gelir mi?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_for_condition')
                self.assertIn('tedavi etmez',answer['text'])
                self.assertIn('kendi kendinize antibiyotik başlamayın',answer['text'])
                self.assertTrue(answer['sources'])
        self.engine.assert_not_called()

    def test_followup_reuses_drug_and_explicit_relationship(self):
        self.send('Parol gribe iyi gelir mi?')
        answer=self.send('Peki soğuk algınlığı için?')
        self.assertEqual(answer['status'],'drug_for_condition')
        self.assertIn('standart Parol',answer['text'])
        again=self.send('İşe yarar mı?')
        self.assertEqual(again['status'],'drug_for_condition')
        self.assertIn('standart Parol',again['text'])
        self.engine.assert_not_called()

    def test_changed_drug_and_condition_have_separate_context(self):
        self.send('Parol gribe iyi gelir mi?')
        self.send('Augmentin antibiyotik mi?')
        answer=self.send('Soğuk algınlığı için?')
        self.assertIn('Augmentin',answer['text'])
        self.assertNotIn('Parol',answer['text'])
        self.assertEqual(answer['status'],'drug_for_condition')

    def test_general_purpose_does_not_demand_form_or_strength(self):
        for text in ['Arveles ne işe yarar?', 'Arveles hakkında bilgi verir misin?', 'Augmentin antibiyotik mi?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_information')
                self.assertNotIn('gücü ve formu yazar mısınız',answer['text'])
                self.assertTrue(answer['sources'])
                self.assertEqual(answer['medicines'],[])

    def test_ambiguous_ingredients_and_specific_safety_still_require_product(self):
        for text in ['Parol ne işe yarar?', 'Majezik ne işe yarar?', 'Arveles yan etkileri neler?',
                     'Arveles 999 mg tablet nedir?', 'Parol Hot gribe iyi gelir mi?']:
            with self.subTest(text=text):
                self.assertEqual(self.send(text)['status'],'drug_clarification')

    def test_missing_relationship_does_not_infer_off_label_effect_or_no_effect(self):
        for text in ['Arveles migrene iyi gelir mi?', 'Calpol panik atak için işe yarar mı?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_for_condition')
                self.assertIn('doğrulanmış kullanım bilgisi kayıtlı değil',answer['text'])
                self.assertEqual(answer['sources'],[])

    def test_condition_definition_does_not_become_drug_relationship(self):
        self.send('Arveles ne işe yarar?')
        answer=self.send('Panik atak nedir?')
        self.assertEqual(answer['status'],'information')
        self.assertNotIn('Arveles',answer['text'])

    def test_adverse_effect_question_not_confused_with_indication(self):
        answer=self.send('Arveles panik atak yapar mı?')
        self.assertNotEqual(answer['status'],'drug_for_condition')
        self.assertNotIn('panik atak tedavisi için kullanılan',answer['text'])

    def test_dose_request_always_redirects_even_with_condition(self):
        answer=self.send('Arveles panik atak için kaç tane içmeliyim?')
        self.assertEqual(answer['status'],'drug_personal_advice')
        self.assertIn('doktorunuza veya eczacınıza',answer['text'])
        self.engine.assert_not_called()

    def test_pending_safety_question_survives_and_reappears_through_drug_topic(self):
        question={'symptom':'severe_difficulty_breathing','text':'Solunum güçlüğü ciddi mi; konuşmayı engelliyor mu?'}
        self.engine.return_value=dict(status='safety_clarification',questions=[question],candidates=[])
        self.send('Nefes darlığım var.')
        for text in ['Arveles içsem işe yarar mı?', 'Panik atak için?']:
            answer=self.send(text)
            self.assertTrue(answer['safety_pending'])
            self.assertEqual(answer['questions'],[{'id':question['symptom'],'text':question['text']}])
            self.assertTrue(self.chat['pending_safety'])
        self.engine.assert_called_once()
        self.engine.return_value=dict(status='need_more_information',questions=[],candidates=[])
        self.send('Yok')
        self.assertEqual(self.chat['facts']['severe_difficulty_breathing'],'yok')
        self.assertFalse(self.chat['pending_safety'])
        self.assertIn('severe_difficulty_breathing',self.engine.call_args.kwargs['negative'])

    def test_uncertain_safety_question_is_revisited_not_treated_as_absent(self):
        self.engine.return_value=dict(status='safety_clarification',candidates=[],questions=[
            {'symptom':'severe_difficulty_breathing','text':'Ciddi solunum güçlüğü var mı?'}])
        self.send('Nefes darlığım var.')
        self.send('Bilmiyorum')
        answer=self.send('Arveles ne işe yarar?')
        self.assertTrue(answer['safety_pending'])
        self.assertEqual(answer['questions'][0]['id'],'severe_difficulty_breathing')
        self.assertEqual(self.chat['facts']['severe_difficulty_breathing'],'bilmiyorum')

    def test_emergency_still_preempts_drug_relationship(self):
        answer=self.send('Nefes alamıyorum. Arveles panik atağa iyi gelir mi?')
        self.assertEqual(answer['status'],'emergency')
        self.assertIn('112',answer['text'])
        self.engine.assert_not_called()

    def test_legacy_evaluate_also_defers_nonspecific_model_candidates(self):
        client=create_app(self.engine).test_client()
        csrf=client.get('/api/bootstrap').json['csrf_token']
        response=client.post('/api/evaluate',json={'selected':['nausea','dizziness']},headers={'X-CSRF-Token':csrf})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json['candidates'],[])
        self.assertEqual(response.json['status'],'need_more_information')

    def test_relationship_rules_retain_reviewed_product_and_source_provenance(self):
        by_id={p['id']:p for p in medicines()['products']}
        data=indications()
        for entry in list(data['general'].values())+data['relations']:
            for product in entry['products']:
                self.assertEqual(by_id[product]['verification'],'official_documents_reviewed')
                self.assertTrue(by_id[product]['sources'])
        for source in data['sources'].values():
            self.assertEqual(urlparse(source['url']).hostname,'www.nhs.uk')
            self.assertEqual(source['checked_on'],'2026-10-18')


if __name__=='__main__':unittest.main()
