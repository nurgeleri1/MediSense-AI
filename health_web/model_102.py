"""Cached, inference-only adapter for the approved 102-class Logistic Regression."""
from pathlib import Path
from functools import lru_cache
import hashlib
import importlib.util
import json
import joblib
import numpy as np
try:
    from .mapping_102 import FEATURES, FEATURE_LABELS, ALIASES, POSITIVE_ONLY, CLARIFICATIONS, DISEASE_LABELS
    from .labels import LABELS
    from .web_safety import emergency as expanded_emergency
    from .symptom_compatibility import assess, questions as compatibility_questions, knowledge as compatibility_knowledge, reference
except ImportError:
    from mapping_102 import FEATURES, FEATURE_LABELS, ALIASES, POSITIVE_ONLY, CLARIFICATIONS, DISEASE_LABELS
    from labels import LABELS
    from web_safety import emergency as expanded_emergency
    from symptom_compatibility import assess, questions as compatibility_questions, knowledge as compatibility_knowledge, reference

HERE=Path(__file__).resolve().parent
MODEL_DIR=HERE/'models_102'
DATA=HERE/'data/medisense_secili_hastaliklar.csv'

@lru_cache(maxsize=1)
def legacy_safety():
    path=HERE.parent/'prototype_ml/assistant.py'
    spec=importlib.util.spec_from_file_location('_medisense_legacy_safety',path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(),str(path),'exec'),module.__dict__)
    return module

@lru_cache(maxsize=1)
def load_bundle():
    meta_path=MODEL_DIR/'metadata.json'; model_path=MODEL_DIR/'logistic_regression.joblib'
    meta=json.loads(meta_path.read_text(encoding='utf-8'))
    support=json.loads((HERE/'model_support_102.json').read_text(encoding='utf-8'))
    for path,key in [(meta_path,'metadata_sha256'),(model_path,'model_sha256'),(DATA,'dataset_sha256')]:
        with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        if digest!=support[key]:raise ValueError('102 model support fingerprint mismatch: '+path.name)
    model=joblib.load(model_path)
    features=meta['feature_names']; classes=list(model.classes_)
    if len(features)!=263 or len(set(features))!=263 or model.n_features_in_!=len(features):
        raise ValueError('Invalid 102 feature dimensions')
    if classes!=meta['disease_names'] or len(classes)!=102 or classes!=support['disease_names']:
        raise ValueError('Invalid 102 class order')
    if support['feature_names']!=features or not set(FEATURES.values())<=set(features):
        raise ValueError('102 feature order or mapping mismatch')
    if set(classes)!=set(DISEASE_LABELS):raise ValueError('Missing disease translations')
    freq=np.asarray(support['frequencies'],dtype=float)
    if freq.shape!=(102,263) or not np.isfinite(freq).all() or np.any((freq<0)|(freq>1)):
        raise ValueError('Invalid question statistics')
    return model,meta,freq

def map_tokens(tokens,positive=False):
    mapping=dict(FEATURES,**ALIASES)
    if positive:mapping.update(POSITIVE_ONLY)
    return {mapping[token] for token in tokens if token in mapping}

def safety(positive,negative):
    extra=expanded_emergency(positive)
    if extra:return extra
    # Reuse the existing rules verbatim; add aliases only for newly exposed features.
    aliases={'sharp_chest_pain':'chest_pain','burning_chest_pain':'chest_pain',
             'chest_tightness':'chest_pain','difficulty_breathing':'breathlessness'}
    pos=set(positive)|{aliases[t] for t in positive if t in aliases}
    original=legacy_safety().safety(pos,set(negative))
    if original and original['status']=='emergency':return original
    refs=[reference({'source':'palpitations'})]
    if 'palpitations' in pos:
        if 'palpitation_red_flags' in pos or pos&{'chest_pain','shortness_of_breath','breathlessness'}:
            return dict(status='emergency',candidates=[],questions=[],sources=refs,
                        message='Çarpıntıyla birlikte bildirilen acil bulgular değerlendirme gerektirir. 112’yi arayın; sohbetin sonucunu beklemeyin.')
        if 'palpitation_red_flags' not in negative:
            return dict(status='safety_clarification',candidates=[],sources=refs,questions=[{
                'symptom':'palpitation_red_flags',
                'text':'Çarpıntıyla birlikte göğüs ağrısı, nefes darlığı veya bayılacak gibi olma var mı?',
                'sources':refs}],message='Önce çarpıntıya eşlik eden acil bulguları netleştirelim.')
    return original

def suggest(positive,negative=None,uncertain=None,model_name='logistic_regression'):
    for values in (positive,negative,uncertain):
        if values is not None and (not isinstance(values,(list,tuple,set)) or any(not isinstance(t,str) for t in values)):
            raise ValueError('Expected symptom token lists')
    if model_name!='logistic_regression':raise ValueError('Only the approved Logistic Regression is served')
    pos,neg,unk=set(positive),set(negative or []),set(uncertain or [])
    urgent=safety(pos,neg)
    if urgent:return dict(urgent,backend='models_102')
    if pos&neg or pos&unk or neg&unk:return dict(status='invalid_input',candidates=[],questions=[],message='Çelişen belirti yanıtlarını netleştirin.',backend='models_102')
    p,n,u=map_tokens(pos,True),map_tokens(neg),map_tokens(unk)
    if p&n or p&u or n&u:return dict(status='invalid_input',candidates=[],questions=[],message='Aynı model özelliğine ait çelişen ifadeleri netleştirin.',backend='models_102')
    unmapped=sorted(pos-set(FEATURES)-set(ALIASES)-set(POSITIVE_ONLY)-set(compatibility_knowledge()['context_labels']))
    common=dict(backend='models_102',clinical_probability=False,unanswered_are_absent=False,
                negative_scoring_applied=False,unknown_input=unmapped,
                mapping_clarifications=[CLARIFICATIONS[t] for t in unmapped if t in CLARIFICATIONS])
    # 2026-12-08: an approved single specific sign that is a catalog label but not an LR feature
    # (e.g. silvery scales) is still assessed by the source layer; the LR is evaluated on an empty
    # input only to keep a stable candidate order. The model itself is unchanged.
    try:
        from .symptom_compatibility import SIGNATURES
    except ImportError:
        from symptom_compatibility import SIGNATURES
    signature_only=not p and bool(pos & {t for req,_,_ in SIGNATURES.values() for t in req})
    if not p and not signature_only:
        return dict(common,status='need_more_information',candidates=[],questions=[],
                    message='Modelde güvenle eşlenmiş olumlu belirti yok. Yakınmalarınızı netleştirelim.')
    model,meta,_=load_bundle(); index={name:i for i,name in enumerate(meta['feature_names'])}
    vector=np.zeros((1,len(index)),dtype=np.uint8)
    for name in p:vector[0,index[name]]=1
    scores=model.predict_proba(vector)[0]
    order=np.argsort(-scores,kind='stable').tolist()
    ranked=assess([str(model.classes_[i]) for i in order],pos,neg,unk)
    score_by_disease={str(model.classes_[i]):float(scores[i]) for i in order}
    for item in ranked:item['model_score']=score_by_disease[item['disease']]
    candidates=[item for item in ranked if item['compatibility']=='supported'][:3]
    followups=compatibility_questions(ranked,pos,neg,unk)
    try:
        from .followup_prompts import question_text
    except ImportError:
        from followup_prompts import question_text
    for question in followups:question['text']=question_text(question['symptom'],LABELS)
    return dict(common,status='possible_conditions' if candidates else 'need_more_information',
                candidates=candidates,questions=followups,candidate_audit=ranked,
                ranking_policy='source_supported_coverage_then_model_rank',
                message='Kaynaklı belirti ilişkileriyle değerlendirilen model adaylarıdır; kesin tanı veya klinik hastalık olasılığı değildir.')
