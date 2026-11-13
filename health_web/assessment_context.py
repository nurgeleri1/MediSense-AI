"""Presentation eligibility from reported context; no ranking or probability.

Profiles describe documented typical relationships, not diagnostic exclusions.
An incompatible or unreviewed location withholds a sole leader, never selects
another condition. Medical triage retains priority in the conversation engine.
"""
from copy import deepcopy

PROFILES={
    'gastritis':{
        'location':{'abdominal_pain_location':{'ust','sag ust','sol ust'}},
        'sources':[dict(id='context_gastritis',title='NIDDK · Gastrit belirtileri',
            url='https://www.niddk.nih.gov/health-information/digestive-diseases/gastritis-gastropathy/symptoms-causes',checked_on='2026-11-01')]},
    'flu':{'onset':{'sudden','rapid'},'sources':[dict(id='context_flu',title='NHS · Grip',
        url='https://www.nhs.uk/conditions/flu/',checked_on='2026-11-01')]},
    'common cold':{'onset':{'gradual','progressive'},'sources':[dict(id='context_cold',title='NHS · Soğuk algınlığı',
        url='https://www.nhs.uk/conditions/common-cold/',checked_on='2026-11-01')]},
}
UNKNOWN={None,'unknown','bilmiyorum'}


def evaluate(candidate,context,triage,profiles=None):
    profile=(PROFILES if profiles is None else profiles).get(candidate['disease'],{})
    checks=[];reasons=[]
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


def apply(raw,context,triage):
    if raw.get('status') in ('emergency','safety_clarification','urgent_assessment'):return raw
    audit=raw.get('candidate_audit',[]) or raw.get('candidates',[])
    records=[evaluate(c,context,triage) for c in audit[:3]]
    blocked=bool(records and not records[0]['eligible'])
    result=dict(raw,candidate_context_audit=records,context_leader_blocked=blocked)
    if blocked:result['assessment_incomplete']=True
    return result


def attach(message,raw):
    records=raw.get('candidate_context_audit',[])
    message['candidate_context_audit']=deepcopy(records)
    if raw.get('context_leader_blocked'):
        message['candidates']=[]
        message['presentation']=dict(message.get('presentation',{}),lead_condition=None)
    return message
