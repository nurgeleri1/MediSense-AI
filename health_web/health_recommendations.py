"""Source-backed self-care selection; no diagnosis, prescribing or model changes."""
from functools import lru_cache
import json
from pathlib import Path
try:
    from .medical_information import knowledge as existing, source
    from .source_links import unique_sources
    from .symptom_compatibility import canonical
    from .mapping_102 import knowledge_candidates
except ImportError:
    from medical_information import knowledge as existing, source
    from source_links import unique_sources
    from symptom_compatibility import canonical
    from mapping_102 import knowledge_candidates

@lru_cache(maxsize=1)
def knowledge():return json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))

# Frozen NHS care rules whose wording names specific symptoms. Show them only
# when one of those symptoms was reported; medical_information.json stays
# unchanged (SHA-pinned). Runny nose alone uses the neutral 'nose_rest' rule.
NARROWED_CARE={'resp_rest':{'cough','sore_throat'}}


def recommend(facts,candidates=(),context=None,triage=None,status='possible_conditions',focus=(),leader=None):
    """leader: the disease the assessment singles out (response_presentation.supported_leader), or None.

    2026-12-09 (user decision): with a leader, the 'when to see a doctor' items of the OTHER candidates
    are not shown (anaemia leading must not bring pneumonia/asthma warnings); the leader's own items come
    first, then symptom-based items (they match a reported symptom, so they stay relevant). Safety
    warnings ('warnings') are never filtered.
    """
    result={key:[] for key in ('care','avoid','doctor','warnings')}
    result.update(sources=[],missing_care=False)
    if status in ('emergency','safety_clarification','assessment_finished'):
        return result
    positive=canonical([k for k,v in facts.items() if v=='var'],True)
    negative=canonical([k for k,v in facts.items() if v=='yok'])
    uncertain=canonical([k for k,v in facts.items() if v=='bilmiyorum'])
    # Contradictory equivalent mentions are unresolved, never evidence for care.
    positive-=negative|uncertain
    focus=canonical(focus,True)&positive
    blocked={k for k,v in facts.items() if v in ('var','bilmiyorum')}
    oral=not (blocked&{'difficulty_swallowing'} or (triage or {}).get('unable_to_swallow') in ('var','bilmiyorum') or (context or {}).get('fluid_restriction'))
    old=existing();diseases={c['disease'] for c in knowledge_candidates(candidates)}
    lead=leader if isinstance(leader,str) else (leader or {}).get('disease')
    doctor_pool=[c for c in candidates if c['disease']==lead] if lead else list(candidates)
    leader_ids=set()

    def add(category,ident,text,refs,matched):
        if text in {r['text'] for r in result[category]}:return
        result[category].append(dict(id=ident,text=text,sources=refs,matched_symptoms=sorted(matched),
                                     checked_on=refs[0]['checked_on'],is_treatment=False))

    # Reuse original text and provenance; do not copy or rewrite the NHS rules.
    for rule in old['care_rules']:
        matched=positive&canonical(rule.get('any_symptoms',[]),True)
        if not matched or rule.get('oral') and not oral:continue
        if rule['id'] in NARROWED_CARE and not matched&canonical(NARROWED_CARE[rule['id']],True):continue
        if rule.get('any_conditions') and not diseases.intersection(rule['any_conditions']):continue
        refs=[source(rule['source'])]+[source(k) for k in rule.get('also_sources',[])]
        add('care','nhs_'+rule['id'],rule['text'],refs,matched)
    for index,rule in enumerate(old['doctor_rules']):
        matched=positive&canonical(rule['any_symptoms'],True)
        if matched:
            text=rule['text']
            # Preserve the original rule and split its existing emergency sentence
            # for presentation, rather than duplicating its medical content.
            if '112' in text and '. ' in text:
                routine,alarm=text.rsplit('. ',1)
                add('warnings','nhs_alarm_'+str(index),alarm,[source(rule['source'])],matched)
                text=routine+'.'
            add('doctor','nhs_doctor_'+str(index),text,[source(rule['source'])],matched)
    if positive:
        for c in knowledge_candidates(doctor_pool or ([{'disease':lead}] if lead else [])):
            entry=old['conditions'].get(c['disease'],{})
            if entry.get('doctor'):
                add('doctor','nhs_condition_'+c['disease'],entry['doctor'],[source(entry['source'])],positive)
                leader_ids.add('nhs_condition_'+c['disease'])
    for rule in knowledge()['rules']:
        if rule.get('verification_status')!='verified':continue
        ref=knowledge()['sources'].get(rule['source'])
        if not ref or not ref.get('url') or not ref.get('checked_on'):continue
        matched=positive&canonical(rule.get('any',[]),True)
        if not matched or rule.get('oral') and not oral:continue
        if not canonical(rule.get('all',[]),True)<=positive:continue
        if canonical(rule.get('block_if',[]))&(positive|uncertain):continue
        if rule.get('require_candidates') and not set(rule['conditions'])&{c['disease'] for c in candidates}:continue
        if lead and rule['category']=='doctor' and rule.get('conditions'):
            # A disease-specific doctor item is shown for the leader only.
            if lead not in rule['conditions']:continue
            leader_ids.add(rule['id'])
        add(rule['category'],rule['id'],rule['text'],[ref],matched)
    # Each newly reported symptom can contribute; do not let a fixed first-four
    # respiratory list hide a later safety instruction about dizziness.
    if lead:
        result['doctor'].sort(key=lambda item:item['id'] not in leader_ids)
    for category,limit in [('care',5),('avoid',3),('doctor',5),('warnings',3)]:
        if category in ('care','avoid') and focus:
            result[category].sort(key=lambda item:not bool(set(item['matched_symptoms'])&focus))
        result[category]=result[category][:limit]
    result['sources']=unique_sources([s for key in ('care','avoid','doctor','warnings') for r in result[key] for s in r['sources']])
    result['missing_care']=bool(positive) and not result['care'] and not result['avoid']
    return result
