"""Source evidence, model separation and the four reported chat regressions."""
import unittest
from unittest.mock import patch
import numpy as np
try:
    from .app import create_app
    from .model_102 import load_bundle, suggest, map_tokens
    from .symptom_compatibility import assess, knowledge, reference
    from .turkish_nlp import extract
    from .labels import LABELS
    from .mapping_102 import DISEASE_LABELS
except ImportError:
    from app import create_app
    from model_102 import load_bundle, suggest, map_tokens
    from symptom_compatibility import assess, knowledge, reference
    from turkish_nlp import extract
    from labels import LABELS
    from mapping_102 import DISEASE_LABELS


class EvidenceTests(unittest.TestCase):
    def audit(self,pos,neg=(),unk=()):
        return {r['disease']:r for r in assess(list(DISEASE_LABELS),pos,neg,unk)}

    def test_every_relation_has_real_source_and_known_symptom_tokens(self):
        for rule in knowledge()['rules']:
            with self.subTest(disease=rule['disease']):
                ref=reference(rule)
                self.assertTrue(ref['checked_on'])
                self.assertTrue(ref['sections'])
                self.assertTrue(ref['url'].startswith(('https://www.nhs.uk/','https://www.cdc.gov/',
                    'https://medlineplus.gov/','https://www.niddk.nih.gov/','https://my.clevelandclinic.org/',
                    'https://www.mayoclinic.org/','https://www.nei.nih.gov/','https://www.nimh.nih.gov/',
                    'https://www.niams.nih.gov/','https://www.ninds.nih.gov/','https://www.msdmanuals.com/')))
                for field in ('support','questions','anchor_any','anchor_all','less_support_if_present'):
                    self.assertFalse(set(rule.get(field,[]))-set(LABELS))

    def test_all_102_considered_and_model_scores_are_unchanged(self):
        model,meta,_=load_bundle()
        vector=np.zeros((1,263),dtype=np.uint8)
        for feature in map_tokens(['sore_throat','fever','fatigue'],True):vector[0,meta['feature_names'].index(feature)]=1
        scores=model.predict_proba(vector)[0]
        result=suggest(['sore_throat','fever','fatigue'])
        audit={r['disease']:r for r in result['candidate_audit']}
        self.assertEqual(set(audit),set(model.classes_))
        for i,disease in enumerate(model.classes_):self.assertEqual(audit[disease]['model_score'],scores[i])
        self.assertGreater(audit['flu']['model_rank'],3)
        self.assertEqual(result['candidates'][0]['disease'],'flu')

    def test_synthetic_frequencies_do_not_drive_matches_or_questions(self):
        model,meta,freq=load_bundle()
        before=suggest(['sore_throat','fever'])
        module=suggest.__module__
        with patch(module+'.load_bundle',return_value=(model,meta,np.ones_like(freq))):
            after=suggest(['sore_throat','fever'])
        self.assertEqual(before,after)

    def test_missing_is_not_negative_and_no_fictional_eye_relation(self):
        r=self.audit(['sore_throat','fever'])
        self.assertEqual(r['conjunctivitis']['matched_symptoms'],[])
        self.assertEqual(r['laryngitis']['compatibility'],'needs_clarification')
        self.assertIn('hoarse_voice',r['laryngitis']['missing_discriminators'])
        self.assertEqual(r['laryngitis']['denied_discriminators'],[])
        self.assertEqual(r['laryngitis']['explicit_conflicts'],[])

    def test_yes_no_unknown_remain_distinct_without_score_penalty(self):
        missing=self.audit(['sore_throat'])['laryngitis']
        unknown=self.audit(['sore_throat'],unk=['hoarse_voice'])['laryngitis']
        denied=self.audit(['sore_throat'],neg=['hoarse_voice'])['laryngitis']
        yes=self.audit(['sore_throat','hoarse_voice'])['laryngitis']
        self.assertEqual(yes['compatibility'],'supported')
        self.assertEqual(missing['denied_discriminators'],[])
        self.assertEqual(unknown['uncertain_discriminators'],['hoarse_voice'])
        self.assertEqual(denied['denied_discriminators'],['hoarse_voice'])

    def test_no_disease_blacklist_and_same_tier_preserves_lr_order(self):
        first=assess(['conjunctivitis','conjunctivitis due to allergy'],['redness_of_eyes','itchy_eyes'])
        reverse=assess(['conjunctivitis due to allergy','conjunctivitis'],['redness_of_eyes','itchy_eyes'])
        self.assertEqual(first[0]['disease'],'conjunctivitis')
        self.assertEqual(reverse[0]['disease'],'conjunctivitis due to allergy')
        panic=self.audit(['palpitations','sweating','recurrent_panic_concern'])['panic disorder']
        self.assertEqual(panic['compatibility'],'supported')

    def test_uncovered_is_not_a_negative_diagnosis_and_does_not_fill_slots(self):
        with patch(assess.__module__+'.knowledge',return_value={'rules':[]}):
            unknown=assess(['diverticulitis'],['lower_abdominal_pain'])
        self.assertEqual(unknown[0]['compatibility'],'not_covered')
        self.assertEqual(unknown[0]['matched_symptoms'],[])
        self.assertEqual(unknown[0]['explicit_conflicts'],[])

    def test_explicit_viral_symptom_changes_support_without_exclusion_claim(self):
        a=self.audit(['sore_throat','fever'])['strep throat']
        b=self.audit(['sore_throat','fever','cough'])['strep throat']
        self.assertEqual(a['compatibility'],'supported')
        self.assertEqual(b['compatibility'],'needs_clarification')
        self.assertEqual(b['explicit_conflicts'],['cough'])
        self.assertIn('kesin dışlamaz',b['compatibility_note'])

    def test_alias_mentions_do_not_inflate_evidence_count(self):
        original=self.audit(['redness_of_eyes','itchy_eyes'])['conjunctivitis']
        duplicate=self.audit(['redness_of_eyes','red_eye','itchy_eyes'])['conjunctivitis']
        self.assertEqual(original,duplicate)

    def test_unknown_symptoms_are_not_invented_as_clinical_evidence(self):
        records=self.audit(['not_a_symptom'])
        self.assertTrue(all(not r['matched_symptoms'] for r in records.values()))


class ChatCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client()
        self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        response=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200,response.get_json())
        return response.json

    def test_throat_fever_fatigue(self):
        result=self.send('Boğazım ağrıyor, ateşim var, halsizim.')['message']
        self.assertEqual([c['disease'] for c in result['candidates']],['flu','common cold','strep throat'])
        self.assertEqual(result['candidates'][0]['matched_symptoms'],['Yorgunluk','Ateş','Boğaz ağrısı'])
        self.assertNotIn('Kabızlık',result['questions'][0]['text'])
        self.assertTrue(result['sources'])

    def test_cough_fever_throat(self):
        result=self.send('Öksürüyorum, ateşim var, boğazım ağrıyor.')['message']
        self.assertEqual([c['disease'] for c in result['candidates']],['flu','common cold','pneumonia'])
        self.assertNotIn('conjunctivitis',[c['disease'] for c in result['candidates']])

    def test_eye_redness_itch_and_informal_variant_are_health(self):
        for text in ['Göz kızarıklığı ve kaşıntı','Gözlerim kızarık ve kaşınıyor']:
            with self.subTest(text=text):
                facts=extract(text)['facts']
                self.assertEqual(facts,{'redness_of_eyes':'var','itchy_eyes':'var'})
                result=self.send(text)['message']
                self.assertEqual(result['status'],'possible_conditions')
                self.assertTrue({'conjunctivitis','conjunctivitis due to allergy'}<={c['disease'] for c in result['candidates']})
                self.assertLessEqual(len(result['candidates']),3)
                self.assertTrue(all(c['sources'] for c in result['candidates']))
                self.assertTrue(all(c['explanation'] and 'açıklama kayıtlı değil' not in c['explanation'] for c in result['candidates']))

    def test_eye_site_is_not_invented_for_arm_or_new_sentence(self):
        for text in ['Göz kızarıklığı ve kolumda kaşıntı','Göz kızarıklığı. Kaşıntı var.']:
            self.assertNotIn('itchy_eyes',extract(text)['facts'])
        self.assertEqual(extract('Göz kızarıklığı ve kaşıntı yok')['facts'],{'redness_of_eyes':'yok','itchy_eyes':'yok'})

    def test_palpitations_safety_then_source_supported_physical_candidates(self):
        first=self.send('Çarpıntım var, başım dönüyor ve terliyorum.')
        self.assertEqual(first['message']['status'],'safety_clarification')
        self.assertEqual(first['message']['candidates'],[])
        second=self.send('Hayır')
        self.assertEqual([c['disease'] for c in second['message']['candidates']],['hypoglycemia','iron deficiency anemia'])
        self.assertEqual(second['message']['questions'][0]['id'],'diabetes_medication_context')
        self.assertEqual(second['message']['candidates'][0]['matched_symptoms'],['Baş dönmesi','Çarpıntı','Terleme'])

    def test_safety_yes_and_unknown_during_drug_switch(self):
        self.send('Çarpıntım var, başım dönüyor ve terliyorum.')
        unknown=self.send('Emin değilim')['message']
        self.assertEqual(unknown['status'],'safety_clarification')
        self.assertEqual(unknown['candidates'],[])
        drug=self.send('Arveles panik atağa iyi gelir mi?')['message']
        self.assertEqual(drug['status'],'drug_for_condition')
        self.assertTrue(drug['safety_pending'])
        yes=self.send('Evet')['message']
        self.assertEqual(yes['status'],'emergency')
        self.assertEqual(yes['candidates'],[])
        self.assertIn('112',yes['text'])

    def test_each_symptom_answer_returns_at_most_three_with_sources(self):
        self.send('Boğazım ağrıyor, ateşim var, halsizim.')
        result=self.send('Emin değilim')['message']
        self.assertTrue(result['candidates'])
        self.assertLessEqual(len(result['candidates']),3)
        for item in result['candidates']:
            self.assertTrue(item['matched_symptoms'])
            self.assertTrue(item['sources'])
        self.assertNotIn('model_score',str(result))

    def test_off_topic_and_medication_questions_do_not_call_lr(self):
        model,_,_=load_bundle()
        with patch.object(model,'predict_proba',side_effect=AssertionError('Do not predict')):
            self.assertEqual(self.send('Python kodu yaz')['message']['status'],'out_of_scope')
            self.assertIn(self.send('Parol nedir?')['message']['status'],('drug_information','drug_clarification'))

    def test_diabetes_context_is_retained_without_creating_lr_features(self):
        first=self.send('Çarpıntım var, başım dönüyor ve terliyorum.')
        self.send('Hayır')
        result=self.send('İnsülin kullanıyorum')
        facts={f['id']:f['value'] for f in result['chat']['observations']}
        self.assertEqual(facts['diabetes_medication_context'],'var')
        self.assertEqual(map_tokens(['diabetes_medication_context']),set())
        self.assertTrue(result['message']['candidates'])

    def test_new_backend_evaluate_keeps_compatibility_separate_from_probability(self):
        response=self.client.post('/api/evaluate',json={'selected':['sore_throat','fever','fatigue']},
                                  headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json['candidates'][0]['disease'],'flu')
        self.assertEqual(response.json['candidates'][0]['compatibility_status'],'supported')
        self.assertNotIn('model_score',str(response.json))


if __name__=='__main__':unittest.main()
