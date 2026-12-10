"""Transparent evidence tiers; never alter LR scores or infer absent symptoms."""
from functools import lru_cache
import json
from pathlib import Path
try:
    from .medical_information import source as medical_source
    from .mapping_102 import FEATURES, ALIASES, POSITIVE_ONLY, DISEASE_LABELS
    from .condition_catalog import entries
except ImportError:
    from medical_information import source as medical_source
    from mapping_102 import FEATURES, ALIASES, POSITIVE_ONLY, DISEASE_LABELS
    from condition_catalog import entries


@lru_cache(maxsize=1)
def knowledge():
    data=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
    rules=data['rules']
    byid={r['disease']:r for r in rules}
    for disease,entry in entries().items():
        if entry.get('verification_status')!='verified':continue
        if disease in byid:
            byid[disease].update({k:v for k,v in entry.items() if k not in {'support','questions','anchor_any','anchor_all','less_support_if_present'}})
        else:
            byid[disease]=dict(entry)
    data['rules']=rules=list(byid.values())
    if len({r['disease'] for r in rules})!=len(rules):raise ValueError('Duplicate compatibility rule')
    if any(r['disease'] not in DISEASE_LABELS for r in rules):raise ValueError('Unknown disease in compatibility rules')
    return data


def reference(rule):
    if rule.get('references'):return rule['references'][0]
    if 'existing_source' in rule:return medical_source(rule['existing_source'])
    key=rule['source'];data=knowledge()
    return dict(data['sources'][key],id='compatibility_'+key,checked_on=data['checked_on'])


def canonical(tokens,positive=False):
    # Equivalence aliases only; high fever implies fever only when positive.
    reverse={feature:token for token,feature in FEATURES.items()}
    mapping=dict(ALIASES)
    if positive:mapping.update(POSITIVE_ONLY)
    return {reverse.get(mapping.get(token),token) for token in tokens}


# Label hierarchy: a reported specific site label also counts as its generic
# catalog label (a knee is a joint), only for reported positives and only in
# this source layer; the LR input is never widened. Labels with no strict
# "is a" parent (arm_pain, swollen_legs, nosebleed, ...) are left unmapped.
BROADER={
    'knee_pain':('joint_pain',),'elbow_pain':('joint_pain',),'hip_pain':('joint_pain',),
    'ankle_pain':('joint_pain',),'wrist_pain':('joint_pain',),'shoulder_pain':('joint_pain',),
    'knee_swelling':('swelling_joints',),'elbow_swelling':('swelling_joints',),
    'ankle_swelling':('swelling_joints',),'wrist_swelling':('swelling_joints',),
    'hand_or_finger_swelling':('swelling_joints',),
    'hip_stiffness':('joint_stiffness',),'shoulder_stiffness':('joint_stiffness',),
    'arm_stiffness':('joint_stiffness',),'leg_stiffness':('joint_stiffness',),
    'back_cramps':('muscle_spasm',),'jaw_swelling':('facial_swelling',),
    'swollen_eye':('eyelid_swelling',),'itchy_eyelid':('itchy_eyes',),
    'numbness':('loss_of_sensation',),
}


# Duration-based acute/chronic split (round 5). NHS · Sinusitis (opened 2026-12-08): sinusitis
# "usually clears up on its own within 4 weeks"; ENT referral if it persists "after 3 months of
# treatment". A reported course of about three months or more is therefore an explicit conflict for
# the acute form only (it stays listed, no longer 'supported'). The page gives no 12-week definition.
CONTEXT_CONFLICTS={'acute sinusitis':('sinus_over_three_months',)}
# Reported context that the catalog source names as a cause (2026-12-08): contaminated food/drink
# for infectious gastroenteritis (NIDDK viral gastroenteritis, the rule's own source). Support only;
# it never anchors the rule by itself.
CONTEXT_SUPPORT={'infectious gastroenteritis':('food_exposure',),'inguinal hernia':('groin_lump_reducible',)}

# Single specific signs (user-approved list, 2026-12-08). One of these findings alone may name its
# condition ("en çok X ile uyumlu"); the general two-symptom rule is unchanged for everything else.
# Every page below was opened on 2026-12-08 and the quoted finding compared with the token.
def _src(id_, title, url):
    return dict(id='signature_'+id_, title=title, url=url, checked_on='2026-12-08')
SIGNATURES={
    # disease: (required positive tokens (any one of the first set), required denied tokens, source)
    'psoriasis':({'silvery_scales'},set(),_src('psoriasis','NHS · Psoriasis ("silvery-white scales")','https://www.nhs.uk/conditions/psoriasis/')),
    'impetigo':({'yellow_crust_ooze'},set(),_src('impetigo','NHS · Impetigo ("crusty, golden-brown patches")','https://www.nhs.uk/conditions/impetigo/')),
    'fungal infection of the skin':({'ring_shaped_rash'},set(),_src('ringworm','CDC · Ringworm ("red, itchy ring-shaped rash")','https://www.cdc.gov/ringworm/signs-symptoms/index.html')),
    'fungal infection of the hair':({'scalp_bald_patch'},set(),_src('scalp_ringworm','CDC · Ringworm ("scaly, itchy, circular, red bald spot")','https://www.cdc.gov/ringworm/signs-symptoms/index.html')),
    'inguinal hernia':({'groin_lump_reducible'},set(),_src('hernia','NHS · Hernia ("bigger when you cough… smaller when you lie down")','https://www.nhs.uk/conditions/hernia/')),
    'ingrown toe nail':({'ingrowing_nail'},set(),_src('ingrown_toenail','NHS · Ingrown toenail ("the nail grows into the toe")','https://www.nhs.uk/conditions/ingrown-toenail/')),
    'chalazion':({'eyelid_mass'},{'eyelid_pain'},_src('chalazion','Cleveland Clinic · Chalazion ("pain-free bump on your eyelid")','https://my.clevelandclinic.org/health/diseases/17657-chalazion')),
    'ganglion cyst':({'wrist_mass','hand_mass'},set(),_src('ganglion','NHS · Ganglion cyst ("usually appears on the wrist or hand")','https://www.nhs.uk/conditions/ganglion-cyst/')),
    'molluscum contagiosum':({'umbilicated_spots'},set(),_src('molluscum','NHS · Molluscum contagiosum ("white dimple in the middle")','https://www.nhs.uk/conditions/molluscum-contagiosum/')),
    'oral thrush (yeast infection)':({'white_mouth_patches'},set(),_src('oral_thrush','NHS · Oral thrush ("red inside with white patches")','https://www.nhs.uk/conditions/oral-thrush-mouth-thrush/')),
    'seborrheic keratosis':({'waxy_stuck_on_patch'},set(),_src('seb_keratosis','Cleveland Clinic · Seborrheic keratosis ("stuck on" appearance, waxy)','https://my.clevelandclinic.org/health/diseases/21721-seborrheic-keratosis')),
    'blepharitis':({'eyelash_crusts'},set(),_src('blepharitis','NHS · Blepharitis ("crusts around the roots of the eyelashes")','https://www.nhs.uk/conditions/blepharitis/')),
    'vaginal yeast infection':({'thick_white_vaginal_discharge'},set(),_src('thrush','NHS · Thrush ("white vaginal discharge (often like cottage cheese)")','https://www.nhs.uk/conditions/thrush-in-men-and-women/')),
    'diaper rash':({'nappy_area','diaper_rash'},set(),_src('nappy_rash','NHS · Nappy rash ("red or raw patches… nappy area")','https://www.nhs.uk/baby/caring-for-a-newborn/nappy-rash/')),
}


def broaden(tokens):
    tokens=set(tokens)
    return tokens|{parent for token in tokens for parent in BROADER.get(token,())}


def assess(order,positive,negative=(),uncertain=()):
    """Return every model candidate with auditable, non-probabilistic evidence."""
    pos=broaden(canonical(positive,True));neg=canonical(negative);unk=canonical(uncertain)
    rules={r['disease']:r for r in knowledge()['rules']}
    records=[]
    for rank,disease in enumerate(order,1):
        rule=rules.get(disease)
        item=dict(disease=disease,display_name=DISEASE_LABELS[disease],model_rank=rank,
                  matched_symptoms=[],explicit_conflicts=[],missing_discriminators=[],
                  denied_discriminators=[],sources=[],compatibility='not_covered')
        if rule:
            supported=canonical(list(rule['support'])+list(CONTEXT_SUPPORT.get(disease,())),True)
            matched=sorted(pos&supported)
            anchors_any=canonical(rule.get('anchor_any',[]))
            anchors_all=canonical(rule.get('anchor_all',[]))
            missing=(anchors_all-pos)| (anchors_any-pos if anchors_any and not pos&anchors_any else set())
            conflicts=(pos&canonical(list(rule.get('less_support_if_present',[]))+list(CONTEXT_CONFLICTS.get(disease,()))))
            status='supported' if matched and not missing and not conflicts else 'needs_clarification' if matched else 'no_reported_support'
            signature=SIGNATURES.get(disease)
            if signature and status=='supported' and pos&signature[0] and signature[1]<=neg:
                item['signature']=True
            item.update(matched_symptoms=matched,explicit_conflicts=sorted(conflicts),
                        denied_symptoms=sorted(neg&supported),
                        missing_discriminators=sorted(missing-neg),denied_discriminators=sorted(missing&neg),
                        uncertain_discriminators=sorted(missing&unk),sources=[reference(rule)],
                        compatibility=status,compatibility_note=rule.get('note',''))
            if item.get('signature'):item['sources'].append(signature[2])
        records.append(item)
    # Coverage is a count of source-supported reported facts, not clinical weight.
    tier={'supported':0,'needs_clarification':1,'no_reported_support':2,'not_covered':3}
    records.sort(key=lambda r:(tier[r['compatibility']],-len(r['matched_symptoms']),r['model_rank']))
    return records


def questions(records,positive,negative=(),uncertain=()):
    """Contrast documented question coverage in the displayed candidates only.

    Missing documentation in another condition is never a negative medical fact.
    With no supported candidates, clarify the first three matched candidates.
    """
    known=broaden(canonical(positive,True))|canonical(negative)|canonical(uncertain)
    rules={r['disease']:r for r in knowledge()['rules']}
    pool=[r for r in records if r['compatibility']=='supported'][:3]
    if not pool:
        pool=[r for r in records if r['matched_symptoms'] and r['compatibility']=='needs_clarification'][:3]
    tokens=[]
    for item in pool:
        for token in rules[item['disease']].get('questions',[]):
            token=next(iter(canonical([token])))
            if token not in known and token not in tokens:tokens.append(token)
    result=[]
    for index,token in enumerate(tokens):
        owners=[item for item in pool if token in canonical(
            rules[item['disease']].get('questions',[])+rules[item['disease']].get('support',[])+
            rules[item['disease']].get('anchor_any',[])+rules[item['disease']].get('anchor_all',[]))]
        names=[item['display_name'] for item in owners]
        refs=[]
        for item in owners:
            ref=reference(rules[item['disease']])
            if ref not in refs:refs.append(ref)
        missing=any(token in item['missing_discriminators'] for item in owners)
        # A useful coverage split is a selection heuristic, not sensitivity/specificity.
        contrast=len(owners)<len(pool)
        result.append(dict(symptom=token,related_conditions=names,sources=refs,
            reason='Bu soru '+', '.join(names)+' için kaynakta belirtilen bir bilgiyi netleştirir; tek başına tanı koydurmaz.',
            _priority=(not missing,not contrast,index)))
    result.sort(key=lambda q:q['_priority'])
    for question in result:question.pop('_priority')
    return result


