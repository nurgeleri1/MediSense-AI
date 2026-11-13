"""Source-backed department information; never diagnosis or emergency triage."""
from functools import lru_cache
import json
from pathlib import Path

try:
    from .labels import LABELS
    from .symptom_compatibility import canonical
    from .source_links import unique_sources
except ImportError:
    from labels import LABELS
    from symptom_compatibility import canonical
    from source_links import unique_sources


@lru_cache(maxsize=1)
def knowledge():
    return json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))


def guidance(facts,raw,leader=None):
    if raw.get('status') in ('emergency','safety_clarification'):
        return [],[]
    data=knowledge()
    positive=canonical([k for k,v in facts.items() if v=='var'],True)
    positive-=canonical([k for k,v in facts.items() if v!='var'])
    if not positive:return [],[]
    default=data['default']
    suggestions=[dict(department=default['department'],
        reason='Şikâyetlerinizi birlikte değerlendirmek ve gerekirse uygun uzmana yönlendirmek için ilk başvuru olabilir.',
        sources=[data['sources'][default['source']]],matched_symptoms=[])]
    selected=None
    if leader:
        selected=next((r for r in data['conditions']
                       if r['disease']==leader['disease'] and r['verification_status']=='verified'),None)
        matched=set(leader.get('matched_symptoms',[]))&positive
        if selected and not matched:selected=None
    if not selected:
        # Count explicit complaint matches only, never model scores or denials.
        # Equal support for different departments leaves the primary care default.
        matches=[(r,set(r['any'])&positive) for r in data['complaint_rules']
                 if r['verification_status']=='verified']
        matches=[(r,tokens) for r,tokens in matches if tokens]
        matches.sort(key=lambda item:len(item[1]),reverse=True)
        if matches and (len(matches)==1 or len(matches[0][1])>len(matches[1][1])):
            selected,matched=matches[0]
    if selected:
        labels=', '.join(LABELS.get(k,k) for k in sorted(matched)[:3])
        suggestions.append(dict(department=selected['department'],
            reason='Bildirdiğiniz '+labels+' için bu bölümde değerlendirme de düşünülebilir.',
            matched_symptoms=sorted(matched),sources=[data['sources'][selected['source']]]))
    return suggestions,unique_sources([s for item in suggestions for s in item['sources']])
