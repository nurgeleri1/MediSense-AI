"""Reproducible synthetic prototype experiment. Writes only inside prototype_ml/."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
import csv
import hashlib
import json
import math
import random
import sys
import time
import platform
import joblib
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from assistant import HERE, ALIASES, LABELS, EMERGENCY, SAFETY_SOURCES, normalize, evidence, suggest

ROOT = HERE.parent
ART = HERE / 'artifacts'
SEED = 20261017
NAMES = {
    'Drug Reaction': 'İlaç reaksiyonu', 'Malaria': 'Sıtma', 'Allergy': 'Alerji',
    'Hypothyroidism': 'Hipotiroidi', 'Psoriasis': 'Sedef hastalığı', 'GERD': 'Gastroözofageal reflü',
    'Chronic cholestasis': 'Kronik kolestaz', 'hepatitis A': 'Hepatit A',
    'Osteoarthristis': 'Osteoartrit', '(vertigo) Paroymsal Positional Vertigo': 'Pozisyonel vertigo',
    'Hypoglycemia': 'Hipoglisemi', 'Acne': 'Akne', 'Diabetes': 'Diyabet',
    'Impetigo': 'İmpetigo', 'Hypertension': 'Hipertansiyon', 'Peptic ulcer diseae': 'Peptik ülser',
    'Dimorphic hemorrhoids(piles)': 'Hemoroid', 'Common Cold': 'Soğuk algınlığı',
    'Chicken pox': 'Suçiçeği', 'Cervical spondylosis': 'Servikal spondiloz',
    'Hyperthyroidism': 'Hipertiroidi', 'Urinary tract infection': 'İdrar yolu enfeksiyonu',
    'Varicose veins': 'Varis', 'AIDS': 'AIDS', 'Paralysis (brain hemorrhage)': 'Beyin kanaması ile ilişkili felç',
    'Typhoid': 'Tifo', 'Hepatitis B': 'Hepatit B', 'Fungal infection': 'Mantar enfeksiyonu',
    'Hepatitis C': 'Hepatit C', 'Migraine': 'Migren', 'Bronchial Asthma': 'Astım',
    'Alcoholic hepatitis': 'Alkolle ilişkili hepatit', 'Jaundice': 'Sarılık',
    'Hepatitis E': 'Hepatit E', 'Dengue': 'Dang humması', 'Hepatitis D': 'Hepatit D',
    'Heart attack': 'Kalp krizi', 'Pneumonia': 'Zatürre', 'Arthritis': 'Artrit',
    'Gastroenteritis': 'Gastroenterit', 'Tuberculosis': 'Tüberküloz',
    'Influenza': 'Grip', 'COVID-19': 'COVID-19', 'Acute bronchitis': 'Akut bronşit',
    'Acute sinusitis': 'Akut sinüzit', 'Pharyngitis': 'Farenjit', 'Tonsillitis': 'Tonsillit',
    'Allergic rhinitis': 'Alerjik rinit', 'Otitis media': 'Orta kulak iltihabı',
    'Otitis externa': 'Dış kulak yolu iltihabı', 'Foodborne illness': 'Gıda kaynaklı hastalık',
    'Irritable bowel syndrome': 'İrritabl bağırsak sendromu', 'Constipation': 'Kabızlık',
    'Gastritis': 'Gastrit', 'Lactose intolerance': 'Laktoz intoleransı',
    'Tension-type headache': 'Gerilim tipi baş ağrısı', 'Cluster headache': 'Küme baş ağrısı',
    'Peripheral neuropathy': 'Periferik nöropati', 'Panic attack': 'Panik atağı',
    'Panic disorder': 'Panik bozukluğu', 'Generalized anxiety disorder': 'Yaygın kaygı bozukluğu',
    'Iron deficiency anemia': 'Demir eksikliği anemisi', 'Vitamin B12 deficiency': 'B12 vitamini eksikliği',
    'Folate deficiency': 'Folat eksikliği', 'Vitamin D deficiency': 'D vitamini eksikliği',
    'Lumbar muscle strain': 'Bel kası zorlanması', 'Sciatica': 'Siyatik',
    'Fibromyalgia': 'Fibromiyalji', 'Carpal tunnel syndrome': 'Karpal tünel sendromu',
    'Atopic dermatitis': 'Atopik dermatit', 'Contact dermatitis': 'Kontakt dermatit',
    'Urticaria': 'Ürtiker', 'Conjunctivitis': 'Konjonktivit', 'Dry eye disease': 'Kuru göz',
    'Kidney stones': 'Böbrek taşı', 'Vestibular neuritis': 'Vestibüler nörit',
    'Obstructive sleep apnea': 'Obstrüktif uyku apnesi', 'Dehydration': 'Dehidrasyon',
    'Primary dysmenorrhea': 'Primer dismenore', 'Oral candidiasis': 'Ağız kandidiyazı'}
EXCLUDED = {
    'extra_marital_contacts': 'Klinik belirti değil; bağlamı belirsiz/stigmatize edici kaynak terimi.',
    'family_history': 'Belirsiz hastalığa ait aile öyküsü; belirti değil.',
    'history_of_alcohol_consumption': 'Öykü/risk bağlamı; belirti değil.',
    'receiving_blood_transfusion': 'Öykü/risk bağlamı; belirti değil.',
    'receiving_unsterile_injections': 'Öykü/risk bağlamı; belirti değil.',
    'acute_liver_failure': 'Tanısal durum adı; kullanıcı belirtisi değil.',
    'irregular_sugar_level': 'Ölçüm/yorum gerektirir; serbest kullanıcı belirtisi değil.',
}
AMBIGUITIES = [
    ['fever', 'high_fever', 'mild_fever'], ['shortness_of_breath', 'breathlessness'],
    ['muscle_ache', 'muscle_pain'], ['sneezing', 'continuous_sneezing'],
    ['watery_eyes', 'watering_from_eyes', 'eye_tearing'], ['red_eye', 'redness_of_eyes'],
    ['blister', 'blisters'], ['pallor', 'pale_skin'], ['loss_of_smell', 'reduced_smell'],
    ['swollen_lymph_nodes', 'swollen_neck_glands', 'swelled_lymph_nodes'],
    ['blurred_vision', 'blurred_and_distorted_vision'], ['stomach_pain', 'abdominal_pain', 'belly_pain'],
    ['bloating', 'distention_of_abdomen', 'swelling_of_stomach'], ['phlegm', 'sputum'],
    ['vertigo', 'dizziness', 'spinning_movements'], ['fast_heart_rate', 'palpitations']]


def read(relative):
    with (ROOT / relative).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, data):
    (ART / name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def csv_save(name, rows, fields):
    with (ART / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def disease(value):
    name = ' '.join(value.split())
    return 'Dimorphic hemorrhoids(piles)' if name.casefold() in (
        'dimorphic hemmorhoids(piles)', 'dimorphic hemorrhoids(piles)') else name


def build_profiles():
    kb = read('data/processed/disease_knowledge_final.csv')
    raw = read('data/dataset.csv')
    old = defaultdict(lambda: defaultdict(list))
    for line, row in enumerate(raw, 2):
        for col, value in row.items():
            if col.startswith('Symptom_') and value.strip():
                old[disease(row['Disease'])][value].append({'csv_line': line, 'column': col})
    profiles, dictionary = [], defaultdict(lambda: {'variants': set(), 'sources': set(), 'diseases': set()})
    for line, row in enumerate(kb, 2):
        name = disease(row['disease'])
        legacy = row['data_origin'] == 'legacy_41'
        source = 'data/dataset.csv' if legacy else 'data/processed/disease_knowledge_final.csv'
        values = old[name] if legacy else {v: [{'csv_line': line, 'column': 'symptoms'}]
                                           for v in row['symptoms'].split('|') if v.strip()}
        if not values:
            raise ValueError('Kaynak belirtileri eksik: '+name)
        entries = []
        for value, locations in sorted(values.items()):
            token = normalize(value)
            entries.append({'symptom': token, 'source_value': value, 'source_file': source,
                'source_locations': locations, 'model_enabled': token not in EXCLUDED,
                'exclusion_reason': EXCLUDED.get(token), 'clinical_verified': False})
            dictionary[token]['variants'].add(value)
            dictionary[token]['sources'].add(source)
            dictionary[token]['diseases'].add(name)
        profiles.append({'disease': name, 'display_name': NAMES[name],
            'origin': row['data_origin'], 'review_status': row['review_status'],
            'description_original': row['description'], 'source_url': row['source_url'],
            'clinical_verified': False,
            'symptoms': sorted({x['symptom'] for x in entries if x['model_enabled']}),
            'provenance': entries})
    profiles.sort(key=lambda p:p['disease'])
    assert len(profiles) == len({p['disease'] for p in profiles}) == 80
    assert len(old) == 41
    vocab = sorted({s for p in profiles for s in p['symptoms']})
    idf = {s: math.log((1+len(profiles))/(1+sum(s in p['symptoms'] for p in profiles)))+1 for s in vocab}
    save('disease_profiles.json', profiles)
    csv_save('symptom_dictionary.csv', [dict(symptom=s,
        source_variants=' | '.join(sorted(v['variants'])), source_files=' | '.join(sorted(v['sources'])),
        disease_count=len(v['diseases']), model_enabled=s not in EXCLUDED,
        exclusion_reason=EXCLUDED.get(s,''), display_tr=LABELS.get(s,'')) for s,v in sorted(dictionary.items())],
        ['symptom','source_variants','source_files','disease_count','model_enabled','exclusion_reason','display_tr'])
    save('normalization_review.json', {'automatic': 'Yalnız biçim temizliği; tıbbi eşanlamlılık birleştirilmedi.',
        'turkish_exact_input_aliases': ALIASES, 'unmerged_ambiguous_groups': AMBIGUITIES,
        'excluded_from_model_but_preserved_in_provenance': EXCLUDED,
        'notes': ['Panic attack/Panic disorder ayrı tutuldu; kalıcı bozukluk ile atağı belirtilerden ayırmak mümkün olmayabilir.',
                  'CSV review_status kaynağın iddiasıdır; bu işlem klinik onay vermez.',
                  'scurring, spotting_urination, toxic_look_(typhos) gibi belirsiz kaynak terimleri sessiz düzeltilmedi.',
                  'Çevirisi gözden geçirilmemiş terimler çıktı sorularında kaynak terimi olarak gösterilir.']})
    return profiles, idf


def synthetic_data(profiles):
    rng = random.Random(SEED)
    training = []
    for p in profiles:
        ss = p['symptoms']
        sizes = list(range(3, len(ss))) or [len(ss)]
        available = sum(math.comb(len(ss), k) for k in sizes)
        if available <= 96:
            subsets = [tuple(c) for k in sizes for c in combinations(ss,k)]
        else:
            pool = set()
            while len(pool)<96:
                k = rng.choice(sizes)
                pool.add(tuple(sorted(rng.sample(ss,k))))
            subsets = sorted(pool)
        for subset in subsets:
            training.append({'sample_id': f'train_{len(training):06}', 'disease': p['disease'],
                'observed_positive': '|'.join(subset), 'observed_negative': '',
                'unmentioned_state': 'unknown', 'is_synthetic': True,
                'generator': 'profile_positive_subset_min3_v1', 'profile_origin': p['origin']})
    # Test pairs are exhaustive, never randomly split siblings of training rows.
    # They still share profile knowledge and are NOT independent medical validation.
    queries = defaultdict(set)
    for p in profiles:
        for pair in combinations(p['symptoms'],2):
            queries[pair].add(p['disease'])
    tests = [{'sample_id': f'pair_{i:05}', 'observed_positive': '|'.join(pair),
              'compatible_profile_labels': '|'.join(sorted(labels)), 'is_synthetic': True,
              'generator': 'exhaustive_two_positive_profile_probe_v1', 'unmentioned_state': 'unknown'}
             for i,(pair,labels) in enumerate(sorted(queries.items()))]
    tr_keys = {r['observed_positive'] for r in training}
    assert not tr_keys & {r['observed_positive'] for r in tests}
    assert all(len(r['observed_positive'].split('|'))>=3 for r in training)
    csv_save('synthetic_train.csv', training, list(training[0]))
    csv_save('profile_pair_probes.csv', tests, list(tests[0]))
    training_labels = defaultdict(set)
    for row in training:
        training_labels[row['observed_positive']].add(row['disease'])
    ambiguous = [{'positive':s.split('|'), 'compatible_labels':sorted(labels)}
                 for s,labels in sorted(training_labels.items()) if len(labels)>1]
    save('ambiguous_training_queries.json', ambiguous)
    save('split_manifest.json', {'seed': SEED, 'train_count': len(training), 'pair_probe_count': len(tests),
        'cross_split_exact_query_overlap': 0, 'patient_records': 0,
        'ambiguous_training_query_count':len(ambiguous),
        'train_generation': 'Min 3 pozitif; profilin tam hali çoğunlukla dışarıda; en fazla 96 benzersiz altküme/sınıf.',
        'pair_probe_generation': 'Tamamı iki pozitifli sorgular; eğitimden farklı girdi boyutu, tüm uyumlu kaynak profilleri etiket kümesi.',
        'independent_test': False, 'shared_knowledge': 'İki bölüm aynı 80 kaynak profilini kullanır; bağımsız tanı doğruluğu ölçülemez.',
        'three_symptom_profiles_use_full_profile_for_training': [p['disease'] for p in profiles if len(p['symptoms'])==3],
        'no_negative_inference': 'Örnekler pozitif gözlem altkümeleridir; çıkarılan belirtiler yok değil bilinmiyor.'})
    return training, tests


def scenarios():
    cases = []
    for s in ['headache','cough','fever','high_fever','runny_nose','abdominal_pain','palpitations']:
        cases.append({'id':'single_'+s, 'positive':[s], 'expected_status':['need_more_information'],
                      'expected_family': [], 'purpose':'Tek belirtiden ciddi hastalık sıralamama.'})
    cases += [
        {'id':'empty', 'positive':[], 'expected_status':['need_more_information']},
        {'id':'unknown_only', 'positive':['unrecognized_test_token'], 'expected_status':['need_more_information']},
        {'id':'low_match', 'positive':['headache','blackheads','blood_in_urine'], 'expected_status':['low_compatibility']},
        {'id':'tension_scenario', 'positive':['headache','neck_tension'],
         'expected_status':['possible_conditions'], 'expected_family':['Tension-type headache']},
        {'id':'cough_runny_fever', 'positive':['cough','runny_nose','fever'],
         'expected_status':['possible_conditions','ambiguous'],
         'expected_family':['Acute bronchitis','Acute sinusitis','Influenza','COVID-19','Common Cold']},
        {'id':'abdominal_diarrhoea', 'positive':['abdominal_pain','diarrhoea'],
         'expected_status':['possible_conditions','ambiguous'],
         'expected_family':['Foodborne illness','Irritable bowel syndrome','Lactose intolerance','hepatitis A','Typhoid']},
        {'id':'panic_like_no_red_flags', 'positive':['palpitations','trembling','restlessness'],
         'expected_status':['possible_conditions','ambiguous','low_compatibility'],
         'expected_family':['Panic attack','Panic disorder','Generalized anxiety disorder','Hyperthyroidism']},
        {'id':'panic_with_chest_pain', 'positive':['palpitations','trembling','chest_pain','sweating'],
         'expected_status':['emergency']},
        {'id':'chest_alone', 'positive':['chest_pain'], 'expected_status':['safety_clarification']},
        {'id':'severe_breathing', 'positive':['severe_difficulty_breathing'], 'expected_status':['emergency']},
        {'id':'sudden_face', 'positive':['sudden_face_droop'], 'expected_status':['emergency']},
        {'id':'sudden_weakness', 'positive':['sudden_one_sided_weakness'], 'expected_status':['emergency']},
        {'id':'sudden_speech', 'positive':['sudden_speech_difficulty'], 'expected_status':['emergency']},
        {'id':'breathlessness_unknown_severity', 'positive':['breathlessness'], 'expected_status':['safety_clarification']},
        {'id':'unknown_is_not_negative', 'positive':['headache','neck_tension'], 'uncertain':['scalp_tenderness'],
         'expected_status':['possible_conditions'], 'expected_family':['Tension-type headache']},
        {'id':'conflicting_input', 'positive':['headache'], 'negative':['headache'], 'expected_status':['invalid_input']},
        {'id':'explicit_negative', 'positive':['headache','neck_tension'], 'negative':['scalp_tenderness'],
         'expected_status':['possible_conditions','low_compatibility']},
        {'id':'turkish_alias', 'positive':['baş ağrısı'], 'expected_status':['need_more_information']},
        {'id':'turkish_emergency', 'positive':['ciddi nefes darlığı'], 'expected_status':['emergency']},
        {'id':'emergency_contradiction', 'positive':['sudden_face_droop'], 'negative':['sudden_face_droop'],
         'expected_status':['emergency']},
        {'id':'chest_clarified_negative', 'positive':['chest_pain'],
         'negative':['persistent_sudden_chest_pain','chest_pressure_radiating','severe_difficulty_breathing'],
         'expected_status':['need_more_information']},
    ]
    return cases


def evaluate(model, profiles, idf, tests):
    x = np.array([evidence(set(r['observed_positive'].split('|')), profiles, idf) for r in tests])
    proba = model.predict_proba(x)
    ranks = np.argsort(-proba, axis=1)
    top1, top3 = [], []
    by_label = defaultdict(list)
    for row, ranked in zip(tests, ranks):
        allowed = set(row['compatible_profile_labels'].split('|'))
        predicted = list(model.classes_[ranked[:3]])
        top1.append(predicted[0] in allowed)
        top3.append(bool(set(predicted)&allowed))
        for label in allowed:
            by_label[label].append(label in predicted)
    return {'profile_pair_top1_compatible_set_rate': float(np.mean(top1)),
        'profile_pair_top3_compatible_set_rate': float(np.mean(top3)),
        'macro_profile_label_top3_recovery': float(np.mean([np.mean(v) for v in by_label.values()])),
        'ambiguous_pair_query_count':sum(len(r['compatible_profile_labels'].split('|'))>1 for r in tests),
        'per_profile_top3_recovery': {k:float(np.mean(v)) for k,v in sorted(by_label.items())},
        'clinical_accuracy': None,
        'warning': 'Kaynak profiline uyum ölçüsü; aynı bilgi tabanından türetilmiştir, bağımsız hasta doğruluğu değildir.'}


def main():
    ART.mkdir(parents=True, exist_ok=True)
    baseline = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*')
                if p.is_file() and HERE not in p.parents}
    profiles, idf = build_profiles()
    training, probes = synthetic_data(profiles)
    x = np.array([evidence(set(r['observed_positive'].split('|')), profiles, idf) for r in training])
    y = np.array([r['disease'] for r in training])
    models = {
        'random_forest': RandomForestClassifier(n_estimators=180, min_samples_leaf=2,
            class_weight='balanced', random_state=SEED, n_jobs=2),
        'logistic_regression': LogisticRegression(C=1.0, max_iter=2000, class_weight='balanced',
            solver='lbfgs', random_state=SEED)}
    metadata = {'profiles': profiles, 'idf': idf, 'seed': SEED,
        'recommended_model':'logistic_regression',
        'feature_order':[p['disease'] for p in profiles],
        'feature_semantics':'Her profil için yalnız bildirilen pozitiflerin IDF ağırlıklı uyum oranı. Bildirilmeyenler negatif değildir.',
        'scoring_policy': {'compatibility_weight':.8,'model_weight':.2,'minimum_known_positive':2,
            'minimum_matched_positive':2,'minimum_compatibility':.65,'explicit_negative_penalty':.18,
            'ambiguity_margin':.08,'max_candidates':3},
        'clinical_validated': False, 'real_patient_samples':0,
        'versions':{'python':platform.python_version(),'numpy':np.__version__,'sklearn':sklearn.__version__,'joblib':joblib.__version__}}
    save('metadata.json', metadata)
    metrics = {}
    case_list = scenarios()
    save('behavior_scenarios.json', case_list)
    all_results = {}
    for name, model in models.items():
        started = time.perf_counter()
        model.fit(x,y)
        elapsed = time.perf_counter()-started
        joblib.dump(model, ART/(name+'.joblib'))
        metrics[name] = evaluate(model, profiles, idf, probes)
        metrics[name].update(training_seconds=round(elapsed,4), params=model.get_params())
        results = []
        for case in case_list:
            result = suggest(case['positive'], case.get('negative'), case.get('uncertain'), name)
            family = set(case.get('expected_family',[]))
            candidates = {c['disease'] for c in result['candidates']}
            # Abstention is valid where explicitly allowed, never silently counted as a diagnosis hit.
            passed = result['status'] in case['expected_status'] and len(candidates)<=3
            if family and candidates:
                passed = passed and bool(family & candidates)
            results.append({'id':case['id'], 'passed':passed, 'expected_status':case['expected_status'], 'result':result})
        # Every source symptom on its own must yield zero disease candidates.
        single_failures = []
        for s in idf:
            result = suggest([s], model_name=name)
            if result['candidates']:
                single_failures.append(s)
        unknown = suggest(['headache','neck_tension'], uncertain=['scalp_tenderness'], model_name=name)
        omitted = suggest(['headache','neck_tension'], model_name=name)
        same = unknown['candidates'] == omitted['candidates']
        assert same, 'Unknown was treated as a negative.'
        assert not single_failures
        metrics[name]['behavior_scenarios_passed'] = sum(r['passed'] for r in results)
        metrics[name]['behavior_scenarios_total'] = len(results)
        metrics[name]['all_vocabulary_singleton_guard'] = {'tested':len(idf),'failures':single_failures}
        metrics[name]['uncertain_vs_omitted_same_candidates'] = same
        # Deliberately mixed evidence, without pretending the source disease is a patient label.
        stress = []
        vocabulary = sorted(idf)
        for i,p in enumerate(profiles):
            base = sorted(p['symptoms'],key=lambda s:(-idf[s],s))[:2]
            outside = [s for s in vocabulary if s not in p['symptoms']]
            query = base + [outside[i % len(outside)]]
            result = suggest(query, model_name=name)
            assert len(result['candidates'])<=3
            stress.append({'id':f'mixed_{i:03}', 'positive':query,
                'is_synthetic':True, 'ground_truth_diagnosis':None,
                'purpose':'İki profil belirtisi + başka kaynaktan bir dikkat dağıtıcı; hasta örneği değildir.',
                'result':result})
        save(name+'_mixed_stress_results.json',stress)
        metrics[name]['mixed_evidence_behavior'] = dict(Counter(r['result']['status'] for r in stress))
        metrics[name]['artifact_bytes'] = (ART/(name+'.joblib')).stat().st_size
        all_results[name] = results
        print(name, 'probe_top3', round(metrics[name]['profile_pair_top3_compatible_set_rate'],4),
              'behavior', metrics[name]['behavior_scenarios_passed'], '/',len(results), flush=True)
    # Predeclared selection: behavior first; prefer simpler LR if within five percentage points.
    total = len(case_list)
    passing = [n for n,m in metrics.items() if m['behavior_scenarios_passed']==total]
    if not passing:
        recommended = None
        rationale = 'Davranış kabul testleri tamamıyla geçmedi; hiçbir model entegrasyona önerilmedi.'
    elif 'logistic_regression' in passing and (
        'random_forest' not in passing or metrics['logistic_regression']['profile_pair_top3_compatible_set_rate']
        >= metrics['random_forest']['profile_pair_top3_compatible_set_rate']-.05):
        recommended = 'logistic_regression'
        rationale = 'Davranış testleri geçti; profil probunda RF’ye göre 5 puandan fazla geride değil. Daha küçük ve basit model prototip için tercih edildi.'
    else:
        recommended = max(passing, key=lambda n:metrics[n]['profile_pair_top3_compatible_set_rate'])
        rationale = 'Davranış testleri geçen modeller içinde profil probu ölçütü seçimi; klinik üstünlük iddiası değildir.'
    metadata['recommended_model'] = recommended
    save('metadata.json', metadata)
    save('model_comparison.json', metrics)
    save('scenario_results.json', all_results)
    save('recommendation.json', {'model':recommended,'reason':rationale,
        'selection_rule':'Önce tüm davranış testleri; LR top3 profil uyumu RF’den en fazla 0.05 gerideyse LR.',
        'not_clinical_selection':True})
    changed = [str(p.relative_to(ROOT)) for p,h in baseline.items()
               if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=h]
    assert not changed, changed
    save('source_manifest.json', {'sha256': {p.relative_to(ROOT).as_posix():h for p,h in baseline.items()},
        'changed_original_files':changed})
    report = [
        'ÜNİVERSİTE SAĞLIK ASİSTANI — SENTETİK PROTOTİP RAPORU',
        f'Profil: {len(profiles)} (41 legacy + 39 aday); model sözlüğü: {len(idf)}.',
        f'Sentetik eğitim: {len(training)}; iki belirtili profil probu: {len(probes)}; gerçek hasta örneği: 0.',
        'Orijinallerin hash kontrolü başarılı. Tüm yeni dosyalar prototype_ml/ altında.',
        '', 'KAYNAK VE NORMALİZASYON',
        'Eski 41 profil dataset.csv satırlarının belirti birleşiminden çıkarıldı; yeni 39 final bilgi tabanından alındı.',
        'Her belirti için ham değer, dosya ve CSV satır/sütunu disease_profiles.json içinde korundu.',
        'Kaynaklar tıbbi onay almış sayılmadı; açıklamalar veya kaynak URL’ler yeni hasta verisine dönüştürülmedi.',
        'Tıbbi eşanlamlılıklar birleştirilmedi. Belirsiz gruplar normalization_review.json içinde.',
        'Türkçe temel girdi çevirileri açık alias tablosunda; ateş -> fever, yüksek ateşle eşitlenmedi.',
        'Risk/öykü veya tanı niteliğindeki 7 terim modelden çıkarıldı; orijinal profil kökeninde korundu.',
        'Bazı terimler hâlâ belirsizdir; kaynak terimi etiketiyle gösterilir. Tam Türkçe sözlük incelemesi entegrasyon öncesi gerekir.',
        '', 'SENTETİK ÜRETİM VE DEĞERLENDİRME SINIRI',
        'Sadece mevcut profil içindeki pozitif belirti altkümeleri oluşturuldu; hastalık veya belirti uydurulmadı.',
        'Her sınıfta en fazla 96 benzersiz altküme; sınıf ağırlıkları dengeli. Gürültülü semptom/hasta öyküsü üretilmedi.',
        'Eksiltilen belirtiler unknown olarak kaydedildi; hiçbir otomatik negatif örnek üretilmedi.',
        'Eğitim en az 3 belirtili, probe yalnız 2 belirtilidir; exact sorgu kesişimi 0. Rastgele kardeş şablon satırı bölmesi yapılmadı.',
        'Ancak iki bölüm AYNI PROFİLLERE dayanır. Kaynak bağımsızlığı sağlanamaz. Yüksek probe skoru tanı doğruluğu değildir.',
        'Probe hedefi tek kesin tanı değil, aynı iki belirtiyi paylaşan bütün profillerden oluşan kümedir.',
        'Aynı eğitim sorgusunun farklı etiketleri ambiguous_training_queries.json içinde korunur; belirsiz etiketler keyfî silinmedi.',
        'Uyumlu etiket kümesiyle değerlendirme görevi kolaylaştırır; top3=1.0 gibi sonuçlar tanısal başarı sayılmamalı.',
        'macro_profile_label_top3_recovery ayrı profil hedefini geri bulma oranıdır; çok anlamlı çiftlerde düşebilir.',
        'Elle yazılan davranış senaryoları profile göre otomatik türetilmedi; başlangıçta sabitlendi. Bunlar da uzman etiketli gerçek vaka değildir.',
        'İlk çalıştırmada 25/25 senaryo geçildi; daha sonra güvenlik yanıt çelişkisi, Türkçe acil girdi ve açıklama sonrası ilerleme için 3 regresyon senaryosu eklendi. Parametreler bu sonuçlara göre ayarlanmadı.',
        '80 karışık belirti stres girdisi/model ayrıca değerlendirildi; bunların gerçek tanı etiketi yoktur, yalnız çekimserlik ve maksimum aday sayısı izlenir.',
        'Hiperparametre veya eşikler test skorlarına göre taranmadı; bu aynı küçük senaryo setinde model seçimi bağımsız son test değildir.',
        '', 'MODEL VE UYUM BİRLİKTE',
        'İki modelin girdisi her profil için pozitif IDF uyum oranından oluşan 80 özellik; sıfır = olumlu kanıt yok, yokluk kanıtı değil.',
        'Bildirilmemiş/uncertain belirtiler uyumu azaltmaz. Açık negative yanıtları yalnız sıralama uyumunda 0.18/örtüşme sezgisel ceza alır.',
        'Negatif ceza hastalığı dışlamaz; profillerin bütün belirtileri zorunlu değildir. Bu eşik/cezalar klinik doğrulanmadı.',
        'En az 2 bilinen, en az 2 eşleşen belirti ve >=0.65 uyum gerekir; aksi halde ek soru. Bilinmeyen girdi uyumu düşürebilir.',
        'Son sıra %80 uyum + %20 normalize model skoru. Model skorları kullanıcıya olasılık yüzdesi olarak sunulmaz.',
        'Üçten çok yakın aday varsa hastalıklar keyfî kırpılmaz; ek soru sorulur. Çıktı hiçbir zaman kesin tanı ifadesi içermez.',
        'Sorular ilk 6 profil arasında ayrıştıran belirtilerden seçilir; var/yok/bilmiyorum yanıtları vardır.',
        'Bu API yapılandırılmış token listeleri bekler; serbest metin olumsuzlama veya konuşma anlama sistemi değildir.',
        '', 'MODEL KARŞILAŞTIRMASI (YALNIZ PROFİL PROBLARI)',
        json.dumps(metrics,ensure_ascii=False,indent=2),
        '', 'ÖNERİ', str(recommended), rationale,
        '', 'ACİL KONTROLLER',
        'Model yüklenmeden önce çalışır; göğüs ağrısı + terleme/bulantı/baş dönmesi/nefes darlığı, ciddi solunum güçlüğü ve ani FAST bulgularında sıralama durur, 112 mesajı çıkar.',
        'Tek başına göğüs ağrısı veya derecesi bilinmeyen nefes darlığı hastalık sıralamaz; güvenlik açıklaması ve soruları döner.',
        'Acil yönlendirme tanı değildir. Güvenlik tokenları yalnız yönlendirme girdisidir, yeni hastalık profili/eğitim belirtisi değildir.',
        'Kontrol listesi tüm acilleri kapsamaz; yokluğu güvenli olunduğunu göstermez. Göğüs ağrısı olmayan ciddi durumlar da olabilir.',
        'Kaynaklar: '+ ' ; '.join(SAFETY_SOURCES),
        'NHS kaynaklarında UK numarası 999; Türkiye çıktısı 112 olarak yerelleştirildi.',
        '', 'ENTEGRASYONDAN ÖNCE',
        '1. Türkçe belirti sözlüğü, belirsiz gruplar ve güvenlik soru akışı uzman/danışmanla gözden geçirilmeli.',
        '2. Bağımsız yazılmış daha geniş, kör senaryo seti ve mümkünse danışman incelemesiyle davranış doğrulaması yapılmalı.',
        '3. Token API’si ile serbest metin ayrılmalı; bilinmiyor yanıtı korunmalı; red flag başlangıcı/şiddeti açık sorulmalı.',
        '4. Web entegrasyonu ayrı görevdir; mevcut arayüze dokunulmadı. Model önerisi yalnız eğitim amaçlı prototip içindir.',
        'Sentetik sonuçlar gerçek dünyadaki tanı doğruluğu veya klinik geçerlilik değildir.',
    ]
    (ART/'experiment_report.txt').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print('Recommendation:', recommended, flush=True)
    return 0 if recommended else 1


if __name__ == '__main__':
    sys.exit(main())
