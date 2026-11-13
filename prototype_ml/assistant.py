"""University prototype: observed evidence ranking, never a diagnosis service."""
from pathlib import Path
import json
import math
import re
import joblib
import numpy as np

HERE = Path(__file__).resolve().parent
SAFETY_SOURCES = [
    'https://www.nhs.uk/symptoms/chest-pain/',
    'https://www.nhs.uk/symptoms/shortness-of-breath/',
    'https://www.nhs.uk/conditions/stroke/symptoms/',
    'https://www.112.gov.tr/112-acm-projesi',
]
# Only spelling/format transformations. No medical synonym is silently merged.
ALIASES = {'bas_agrisi': 'headache', 'baş_ağrısı': 'headache',
           'oksuruk': 'cough', 'öksürük': 'cough', 'ates': 'fever', 'ateş': 'fever',
           'burun_akintisi': 'runny_nose', 'burun_akıntısı': 'runny_nose',
           'karin_agrisi': 'abdominal_pain', 'karın_ağrısı': 'abdominal_pain',
           'carpinti': 'palpitations', 'çarpıntı': 'palpitations',
           'gogus_agrisi': 'chest_pain', 'göğüs_ağrısı': 'chest_pain',
           'nefes_darligi': 'breathlessness', 'nefes_darlığı': 'breathlessness',
           'ciddi_nefes_darlığı': 'severe_difficulty_breathing',
           'ciddi_nefes_darligi': 'severe_difficulty_breathing',
           'ani_tek_taraflı_güçsüzlük': 'sudden_one_sided_weakness',
           'ani_konuşma_güçlüğü': 'sudden_speech_difficulty',
           'aniden_yüzde_kayma': 'sudden_face_droop'}
LABELS = {'headache': 'baş ağrısı', 'cough': 'öksürük', 'fever': 'ateş',
    'high_fever': 'yüksek ateş', 'runny_nose': 'burun akıntısı',
    'abdominal_pain': 'karın ağrısı', 'palpitations': 'çarpıntı',
    'chest_pain': 'göğüs ağrısı', 'breathlessness': 'nefes darlığı',
    'shortness_of_breath': 'nefes darlığı', 'nausea': 'bulantı',
    'vomiting': 'kusma', 'fatigue': 'yorgunluk', 'sweating': 'terleme',
    'dizziness': 'baş dönmesi', 'sore_throat': 'boğaz ağrısı',
    'neck_tension': 'boyunda gerginlik', 'scalp_tenderness': 'saçlı deride hassasiyet',
    'trembling': 'titreme', 'restlessness': 'huzursuzluk',
    'diarrhoea': 'ishal', 'itching': 'kaşıntı', 'skin_rash': 'deri döküntüsü',
    'blocked_nose': 'burun tıkanıklığı', 'ear_pain': 'kulak ağrısı',
    'muscle_ache': 'kas ağrısı', 'muscle_pain': 'kas ağrısı',
    'severe_difficulty_breathing': 'ciddi solunum güçlüğü',
    'sudden_face_droop': 'aniden yüzde kayma',
    'sudden_one_sided_weakness': 'aniden tek taraflı güçsüzlük',
    'sudden_speech_difficulty': 'aniden konuşma güçlüğü'}
EMERGENCY = {'severe_difficulty_breathing', 'unable_to_speak_due_to_breathlessness',
    'blue_lips', 'sudden_face_droop', 'sudden_one_sided_weakness',
    'sudden_speech_difficulty', 'sudden_severe_headache', 'loss_of_consciousness',
    'persistent_sudden_chest_pain', 'chest_pressure_radiating', 'coma'}
SAFETY_QUESTIONS = {
    'persistent_sudden_chest_pain': 'Göğüs ağrısı aniden başladı ve geçmiyor mu?',
    'chest_pressure_radiating': 'Göğüste baskı ya da kola, sırta veya çeneye yayılan ağrı var mı?',
    'severe_difficulty_breathing': 'Solunum güçlüğü ciddi mi; konuşmayı engelliyor mu?',
    'sudden_one_sided_weakness': 'Güçsüzlük aniden ve vücudun tek tarafında mı başladı?',
    'sudden_speech_difficulty': 'Konuşma güçlüğü aniden mi başladı?'}


def normalize(value):
    if not isinstance(value, str):
        raise ValueError('Belirti adları metin olmalı.')
    token = re.sub('_+', '_', re.sub(r'\s+', '_', value.strip().lower().replace('-', '_'))).strip('_')
    return ALIASES.get(token, token)


def display(token):
    # Preserve the source term when no reviewed Turkish translation exists.
    return LABELS.get(token, token.replace('_', ' ') + ' (kaynak terimi)')


def safety(positive, negative=None):
    """Runs before model loading; these are routing rules, not new disease features."""
    p = set(positive)
    red = p & EMERGENCY
    if 'chest_pain' in p and p & {'sweating', 'nausea', 'dizziness', 'breathlessness', 'shortness_of_breath'}:
        red.add('chest_pain_with_associated_symptoms')
    if red:
        return {'status': 'emergency', 'candidates': [], 'questions': [],
            'message': 'Acil değerlendirme gerektirebilecek bulgular var. Türkiye’de 112’yi arayın. Bu bir hastalık tanısı değildir.',
            'triggered_rules': sorted(red), 'sources': SAFETY_SOURCES}
    if p & {'chest_pain', 'breathlessness', 'shortness_of_breath',
            'weakness_of_one_body_side', 'slurred_speech'}:
        relevant = set()
        if 'chest_pain' in p:
            relevant.update(['persistent_sudden_chest_pain', 'chest_pressure_radiating', 'severe_difficulty_breathing'])
        if p & {'breathlessness', 'shortness_of_breath'}:
            relevant.add('severe_difficulty_breathing')
        if 'weakness_of_one_body_side' in p:
            relevant.add('sudden_one_sided_weakness')
        if 'slurred_speech' in p:
            relevant.add('sudden_speech_difficulty')
        unanswered = relevant - set(negative or [])
        if not unanswered:
            return None
        return {'status': 'safety_clarification', 'candidates': [],
            'questions': [{'symptom': s, 'text': t, 'answers': ['var', 'yok', 'bilmiyorum']}
                          for s, t in SAFETY_QUESTIONS.items() if s in unanswered],
            'message': 'Önce acil bulguları netleştirin. Yeni veya açıklanamayan göğüs ağrısı/nefes darlığı için sağlık değerlendirmesi alın. Ani felç bulguları ya da ciddi solunum güçlüğü varsa 112’yi arayın.',
            'sources': SAFETY_SOURCES}
    return None


def evidence(positive, profiles, idf):
    """Only reported positives contribute. Unreported tokens are not negatives."""
    denominator = sum(idf.get(s, max(idf.values())) for s in positive) or 1
    return np.array([sum(idf[s] for s in positive & set(p['symptoms'])) / denominator
                     for p in profiles], dtype=float)


def followups(ranked, positive, negative, uncertain, profiles):
    pool = ranked[:6]
    if not pool:
        return [{'symptom': None, 'text': 'Başka hangi yakınmalarınız var? Ne zaman başladı ve ne kadar şiddetli?',
                 'answers': ['serbest metin']}]
    symptoms = set().union(*(set(profiles[i]['symptoms']) for i in pool)) - positive - negative - uncertain
    scored = []
    for s in symptoms:
        prevalence = sum(s in profiles[i]['symptoms'] for i in pool) / len(pool)
        entropy = -(prevalence * math.log2(prevalence) + (1-prevalence)*math.log2(1-prevalence)) if 0 < prevalence < 1 else 0
        scored.append((entropy, s))
    questions = [{'symptom': s, 'text': display(s) + ' var mı?', 'answers': ['var', 'yok', 'bilmiyorum']}
                 for _, s in sorted(scored, key=lambda x: (-x[0], x[1]))[:3]]
    return questions or [{'symptom': None, 'text': 'Yakınmalarınızın başlangıcı, süresi ve şiddeti nedir?',
                          'answers': ['serbest metin']}]


def suggest(positive, negative=None, uncertain=None, model_name=None, artifacts=None):
    """Structured tokens, not a free-text NLP/negation parser. No UI side effects."""
    for values in (positive, negative, uncertain):
        if values is not None and (isinstance(values, str) or not isinstance(values, (list, tuple, set))):
            raise ValueError('Belirtileri metin listesi olarak iletin.')
        if values is not None and any(not isinstance(x, str) for x in values):
            raise ValueError('Belirti adları metin olmalı.')
    pos = {normalize(x) for x in positive if x.strip()}
    neg = {normalize(x) for x in (negative or []) if x.strip()}
    unk = {normalize(x) for x in (uncertain or []) if x.strip()}
    urgent = safety(pos, neg)
    # A contradictory answer must never suppress a reported emergency sign.
    if urgent and urgent['status'] == 'emergency':
        return urgent
    if pos & neg or pos & unk or neg & unk:
        return {'status': 'invalid_input', 'candidates': [], 'questions': [],
                'message': 'Aynı belirti için çelişen yanıtlar var; lütfen netleştirin.'}
    if urgent:
        return urgent
    directory = Path(artifacts) if artifacts else HERE / 'artifacts'
    meta = json.loads((directory / 'metadata.json').read_text(encoding='utf-8'))
    profiles, idf = meta['profiles'], meta['idf']
    unknown = sorted(pos - set(idf))
    scores = evidence(pos, profiles, idf)
    # Negatives are only explicit answers. Unknown/unreported signs never subtract.
    overlap = [pos & set(p['symptoms']) for p in profiles]
    conflicts = [neg & set(p['symptoms']) for p in profiles]
    compatibility = np.array([max(0, score - .18 * len(c)) for score,c in zip(scores, conflicts)])
    relevant = sorted((i for i in range(len(profiles)) if overlap[i]),
                      key=lambda i: (-compatibility[i], -len(overlap[i]), profiles[i]['disease']))
    common = {'unknown_input': unknown,
        'unanswered_are_absent': False, 'clinical_probability': False,
        'questions': followups(relevant, pos, neg, unk, profiles)}
    if len(pos - set(unknown)) < 2:
        return dict(common, status='need_more_information', candidates=[],
                    message='Tek belirti veya yetersiz bilgiyle durum sıralanmıyor. Ek belirtileri belirtin; bilmiyorsanız bilmiyorum seçin.')
    qualified = [i for i in relevant if len(overlap[i]) >= 2 and compatibility[i] >= .65]
    if not qualified:
        return dict(common, status='low_compatibility', candidates=[],
                    message='Bilinen profillerle yeterli uyum bulunamadı. Ek bilgi ve gerekirse sağlık değerlendirmesi gerekir.')
    name = model_name or meta['recommended_model']
    if name not in ('logistic_regression', 'random_forest'):
        raise ValueError('Bilinmeyen model.')
    model = joblib.load(directory / (name + '.joblib'))
    probs = dict(zip(model.classes_, model.predict_proba(scores.reshape(1,-1))[0]))
    max_prob = max(probs.values()) or 1
    combined = {i: .8 * compatibility[i] + .2 * float(probs[profiles[i]['disease']]) / max_prob
                for i in qualified}
    ordered = sorted(qualified, key=lambda i: (-combined[i], profiles[i]['disease']))
    # More than three equally supported alternatives: ask rather than truncate arbitrarily.
    comparable = [i for i in ordered if combined[ordered[0]]-combined[i] < .08]
    if len(comparable) > 3:
        return dict(common, status='ambiguous', candidates=[],
                    message='Birden fazla profil benzer düzeyde uyumlu; ayırmak için ek belirtiler gerekiyor.')
    candidates = []
    for i in ordered[:3]:
        p = profiles[i]
        matched = ', '.join(display(s) for s in sorted(overlap[i]))
        candidates.append({'disease': p['disease'], 'display_name': p['display_name'],
            'matched_symptoms': sorted(overlap[i]), 'explicit_conflicts': sorted(conflicts[i]),
            'compatibility': round(float(compatibility[i]),4),
            'explanation': f'{p["display_name"]}: bildirilen {matched} belirtileri kaynak profilinde yer alıyor. Yanıtlanmayan belirtiler bilinmiyor kabul edildi; bu eşleşme tanı koymaz.',
            'source_review_status': p['review_status']})
    return dict(common, status='possible_conditions', candidates=candidates,
                message='En fazla üç olası durum; kesin tanı veya hastalık olasılığı değildir. Yakınmalar sürüyor ya da kötüleşiyorsa sağlık değerlendirmesi alın.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--positive', nargs='*', default=[])
    parser.add_argument('--negative', nargs='*', default=[])
    parser.add_argument('--uncertain', nargs='*', default=[])
    args = parser.parse_args()
    print(json.dumps(suggest(args.positive, args.negative, args.uncertain), ensure_ascii=False, indent=2))
