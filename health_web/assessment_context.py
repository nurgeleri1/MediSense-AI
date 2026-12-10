"""Presentation eligibility from reported context; no ranking or probability.

Profiles describe documented typical relationships, not diagnostic exclusions.
An incompatible or unreviewed location withholds a sole leader, never selects
another condition. Medical triage retains priority in the conversation engine.
One exception: low blood sugar with no reported basis (diabetes, glucose-lowering
medication or a low measurement) is never the leader and is shown after the other
candidates; the audit order used for follow-up questions is unchanged.
"""
from copy import deepcopy

try:
    from .glucose_context import READING_KEYS, reading
except ImportError:
    from glucose_context import READING_KEYS, reading

PROFILES={
    'gastritis':{
        'location':{'abdominal_pain_location':{'ust','sag ust','sol ust'}},
        'sources':[dict(id='context_gastritis',title='NIDDK · Gastrit belirtileri',
            url='https://www.niddk.nih.gov/health-information/digestive-diseases/gastritis-gastropathy/symptoms-causes',checked_on='2026-11-01')]},
    # Round 5: abdominal locations, pages opened and compared on 2026-12-08.
    'diverticulitis':{
        'location':{'abdominal_pain_location':{'sol alt','alt'}},
        'sources':[dict(id='context_diverticulitis',title='NHS · Divertikül hastalığı ve divertikülit (karnın sol alt tarafında ağrı)',
            url='https://www.nhs.uk/conditions/diverticular-disease-and-diverticulitis/',checked_on='2026-12-08'),
            dict(id='context_diverticulitis_niddk',title='NIDDK · Divertikülit belirtileri (çoğunlukla sol alt karın)',
            url='https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis/symptoms-causes',checked_on='2026-12-08')]},
    # NHS: pain "in the middle of your tummy, or just under your ribs on the right side".
    'gallstone':{
        'location':{'abdominal_pain_location':{'sag ust','ust'}},
        'sources':[dict(id='context_gallstone',title='NHS · Safra taşı (karın ortası veya sağda kaburgaların hemen altı)',
            url='https://www.nhs.uk/conditions/gallstones/',checked_on='2026-12-08')]},
    'cholecystitis':{
        'location':{'abdominal_pain_location':{'sag ust','ust'}},
        'sources':[dict(id='context_cholecystitis',title='NHS · Akut kolesistit (karnın sağ üst tarafında ağrı)',
            url='https://www.nhs.uk/conditions/acute-cholecystitis/',checked_on='2026-12-08')]},
    'flu':{'onset':{'sudden','rapid'},'sources':[dict(id='context_flu',title='NHS · Grip',
        url='https://www.nhs.uk/conditions/flu/',checked_on='2026-11-01')]},
    'common cold':{'onset':{'gradual','progressive'},'sources':[dict(id='context_cold',title='NHS · Soğuk algınlığı',
        url='https://www.nhs.uk/conditions/common-cold/',checked_on='2026-11-01')]},
}
UNKNOWN={None,'unknown','bilmiyorum'}

# Low blood sugar needs a reported basis before it can be singled out: NHS states it
# mainly affects people with diabetes (especially with insulin or some tablets), and
# only a measurement confirms it. Sweating, shaking, dizziness or palpitations alone
# are shared with many other conditions (anxiety, panic, anaemia, ...).
GLUCOSE_BASIS_SOURCE=dict(id='context_hypoglycemia_basis',title='NHS · Low blood sugar (hypoglycaemia)',
    url='https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/',checked_on='2026-12-08')


def glucose_basis(context,facts=None):
    """Diabetes, glucose-lowering medication or a low measured value was reported."""
    if context.get('hypo_diabetes')=='var' or context.get('hypo_medication')=='var':return True
    if (facts or {}).get('diabetes_medication_context')=='var':return True
    return any((reading(context,key) or {}).get('low') for key in READING_KEYS)


def evaluate(candidate,context,triage,profiles=None,facts=None):
    profile=(PROFILES if profiles is None else profiles).get(candidate['disease'],{})
    checks=[];reasons=[]
    if candidate['disease']=='hypoglycemia' and not glucose_basis(context,facts):
        # Informational: the leader is withheld by apply(); questions are not affected.
        checks.append(dict(field='glucose_basis',value=None,outcome='no_glucose_basis'))
        profile=dict(profile,sources=[GLUCOSE_BASIS_SOURCE])
    for key,value in context.items():
        if key.endswith('_location') and value not in UNKNOWN:
            allowed=profile.get('location',{}).get(key)
            outcome='unreviewed' if allowed is None else 'compatible' if value in allowed else 'unexplained_location'
            checks.append(dict(field=key,value=value,outcome=outcome))
            if outcome!='compatible':reasons.append(outcome)
        elif (key.endswith('_onset') or key.endswith('_onset_mode')) and value not in UNKNOWN:
            allowed=profile.get('onset')
            outcome='unreviewed' if allowed is None else 'compatible' if value in allowed else 'unexplained_onset'
            checks.append(dict(field=key,value=value,outcome=outcome))
            if outcome=='unexplained_onset':reasons.append(outcome)
        elif key.endswith('_severity'):
            # Severity is triage information, not proof of a particular cause.
            checks.append(dict(field=key,value=value,outcome='triage_context_only'))
    negative_scope=any(k.endswith('_red_flags') and v=='yok' for k,v in {**context,**triage}.items())
    return dict(disease=candidate['disease'],eligible=not reasons,reasons=reasons,checks=checks,
                negative_answers_are_not_all_clear=negative_scope,
                sources=deepcopy(profile.get('sources',[])))


def _demote_unbased_glucose(items,context,facts):
    """Low blood sugar without a reported basis goes after the other candidates (stable order)."""
    if glucose_basis(context,facts):return items
    return ([c for c in items if c.get('disease')!='hypoglycemia']+
            [c for c in items if c.get('disease')=='hypoglycemia'])


def apply(raw,context,triage,facts=None):
    if raw.get('status') in ('emergency','safety_clarification','urgent_assessment'):return raw
    raw=dict(raw)
    audit=raw.get('candidate_audit',[]) or raw.get('candidates',[])
    # Only the shown list is reordered; the audit keeps the model order because the
    # follow-up questions (e.g. the glucose questions that can supply the basis) use it.
    withheld=(not glucose_basis(context,facts) and any(
        (items or [{}])[0].get('disease')=='hypoglycemia' for items in (audit,raw.get('candidates'))))
    if raw.get('candidates'):raw['candidates']=_demote_unbased_glucose(raw['candidates'],context,facts)
    records=[evaluate(c,context,triage,facts=facts) for c in audit[:3]]
    blocked=bool(records and not records[0]['eligible'])
    result=dict(raw,candidate_context_audit=records,context_leader_blocked=blocked,glucose_leader_withheld=withheld)
    if blocked:result['assessment_incomplete']=True
    return result


def attach(message,raw):
    records=raw.get('candidate_context_audit',[])
    message['candidate_context_audit']=deepcopy(records)
    if raw.get('context_leader_blocked'):
        message['candidates']=[]
        message['presentation']=dict(message.get('presentation',{}),lead_condition=None)
    return message
