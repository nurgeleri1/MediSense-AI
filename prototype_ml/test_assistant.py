"""Behavioral invariants for the prototype; no model training."""
import json
from pathlib import Path
import unittest
from assistant import HERE, EMERGENCY, normalize, suggest


class AssistantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((HERE/'artifacts/metadata.json').read_text(encoding='utf-8'))

    def test_every_single_source_symptom_abstains(self):
        for token in self.meta['idf']:
            result = suggest([token])
            self.assertEqual(result['candidates'], [], token)

    def test_safety_without_model_artifacts(self):
        for token in EMERGENCY:
            result = suggest([token], artifacts=HERE/'nonexistent_artifacts')
            self.assertEqual(result['status'], 'emergency')
            self.assertEqual(result['candidates'], [])

    def test_emergency_cannot_be_suppressed_by_conflicting_answer(self):
        self.assertEqual(suggest(['sudden_face_droop'], ['sudden_face_droop'])['status'], 'emergency')

    def test_panic_label_never_bypasses_safety(self):
        result = suggest(['palpitations','trembling','chest_pain','sweating'])
        self.assertEqual(result['status'],'emergency')
        self.assertEqual(result['candidates'],[])

    def test_missing_and_uncertain_are_not_negative(self):
        for name in ('logistic_regression','random_forest'):
            a = suggest(['headache','neck_tension'], model_name=name)
            b = suggest(['headache','neck_tension'], uncertain=['scalp_tenderness'], model_name=name)
            self.assertEqual(a['candidates'],b['candidates'])
            self.assertFalse(b['unanswered_are_absent'])
            self.assertNotIn('scalp_tenderness',[q['symptom'] for q in b['questions']])

    def test_explicit_negative_changes_only_reported_evidence(self):
        a = suggest(['headache','neck_tension'])
        b = suggest(['headache','neck_tension'], negative=['scalp_tenderness'])
        da = {c['disease']:c for c in a['candidates']}
        db = {c['disease']:c for c in b['candidates']}
        self.assertLess(db['Tension-type headache']['compatibility'],da['Tension-type headache']['compatibility'])
        self.assertEqual(db['Tension-type headache']['explicit_conflicts'], ['scalp_tenderness'])

    def test_synonyms_are_not_silently_merged(self):
        self.assertNotEqual(normalize('fever'),normalize('high_fever'))
        self.assertNotEqual(normalize('shortness_of_breath'),normalize('breathlessness'))
        self.assertEqual(normalize(' dischromic _patches '),'dischromic_patches')

    def test_turkish_safety_aliases(self):
        self.assertEqual(suggest(['ciddi nefes darlığı'])['status'],'emergency')
        self.assertEqual(suggest(['ani konuşma güçlüğü'])['status'],'emergency')

    def test_unknown_token_is_never_ignored_as_known(self):
        result = suggest(['headache','novel_unknown_token'])
        self.assertEqual(result['candidates'],[])
        self.assertIn('novel_unknown_token',result['unknown_input'])

    def test_conflicting_non_emergency_input(self):
        self.assertEqual(suggest(['headache'],['headache'])['status'],'invalid_input')
        with self.assertRaises(ValueError):
            suggest('headache')
        with self.assertRaises(ValueError):
            suggest([None])

    def test_safety_answers_allow_progress(self):
        a = suggest(['chest_pain'])
        self.assertEqual(a['status'],'safety_clarification')
        negative = [q['symptom'] for q in a['questions']]
        b = suggest(['chest_pain'],negative=negative)
        self.assertEqual(b['status'],'need_more_information')

    def test_saved_scenario_results_and_recommendation(self):
        results = json.loads((HERE/'artifacts/scenario_results.json').read_text(encoding='utf-8'))
        for name, cases in results.items():
            for case in cases:
                self.assertTrue(case['passed'],(name,case['id']))
                self.assertLessEqual(len(case['result']['candidates']),3)
        self.assertIn(self.meta['recommended_model'],('logistic_regression','random_forest'))

    def test_generated_data_and_source_hashes(self):
        import csv
        import hashlib
        def rows(name):
            with (HERE/'artifacts'/name).open(encoding='utf-8-sig',newline='') as f:
                return list(csv.DictReader(f))
        training = rows('synthetic_train.csv')
        probes = rows('profile_pair_probes.csv')
        profiles = {p['disease']:set(p['symptoms']) for p in self.meta['profiles']}
        self.assertEqual(len(profiles),80)
        self.assertEqual(len({r['disease'] for r in training}),80)
        self.assertFalse({r['observed_positive'] for r in training}&{r['observed_positive'] for r in probes})
        for row in training:
            self.assertTrue(set(row['observed_positive'].split('|')) <= profiles[row['disease']])
            self.assertEqual(row['observed_negative'],'')
            self.assertEqual(row['unmentioned_state'],'unknown')
            self.assertEqual(row['is_synthetic'],'True')
        manifest = json.loads((HERE/'artifacts/source_manifest.json').read_text(encoding='utf-8'))
        for relative,digest in manifest['sha256'].items():
            self.assertEqual(hashlib.sha256((HERE.parent/relative).read_bytes()).hexdigest(),digest,relative)


if __name__ == '__main__':
    unittest.main()
