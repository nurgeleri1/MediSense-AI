"""Source-backed educational text, isolated from all training/model files."""
from functools import lru_cache
from pathlib import Path
import json
import re
try:
    from .turkish_nlp import fold
except ImportError:
    from turkish_nlp import fold


@lru_cache(maxsize=1)
def knowledge():
    return json.loads(Path(__file__).with_name('medical_information.json').read_text(encoding='utf-8'))


def source(key):
    entry=knowledge()['sources'][key]
    return dict(entry,id=key,checked_on=entry.get('checked_on',knowledge()['checked_on']))


def description(disease):
    entry=knowledge()['conditions'].get(disease)
    if not entry:
        return None,[]
    return entry['description'],[source(entry['source'])]


def intent(text,candidates):
    normalized=fold(text)
    if re.search(r'\b(?:ne yapmaliyim|ne yapabilirim|neler yapabilirim|neler yapmaliyim|neler yap|ne iyi gelir|bakim oner|nasil iyilesirim)\b',normalized):
        return 'care',None
    named=[]
    for c in candidates:
        names=[c['disease'],c.get('display_name',c['disease'])]
        names += {'Influenza':['grip'],'COVID-19':['covid'],'Tension-type headache':['gerilim tipi bas agrisi']}.get(c['disease'],[])
        if any(re.search(r'(?<!\w)'+re.escape(fold(n))+r'(?!\w)',normalized) for n in names):
            named.append(c['disease'])
    if re.search(r'\b(?:nedir|ne demek|acikla|anlat|bu hastalik|bu durum)\b',normalized) or named:
        return 'definition',named[0] if len(named)==1 else None
    return None,None


def guidance(positive,candidates,oral_allowed=True):
    data=knowledge()
    positives=set(positive)
    diseases={c['disease'] for c in candidates}
    care,doctors,refs=[],[],[]
    for rule in data['care_rules']:
        if not positives.intersection(rule.get('any_symptoms',[])):
            continue
        if rule.get('any_conditions') and not diseases.intersection(rule['any_conditions']):
            continue
        if rule.get('oral') and not oral_allowed:
            continue
        care.append(rule['text'])
        refs.append(source(rule['source']))
        if len(care)>=4:
            break
    # Condition-specific need for professional care must never be hidden by generic care.
    for c in candidates:
        entry=data['conditions'].get(c['disease'],{})
        if entry.get('doctor') and entry['doctor'] not in doctors:
            doctors.append(entry['doctor']); refs.append(source(entry['source']))
    for rule in data['doctor_rules']:
        if positives.intersection(rule['any_symptoms']) and rule['text'] not in doctors:
            doctors.append(rule['text']); refs.append(source(rule['source']))
    return care,doctors,refs


def unique_sources(refs):
    return list({s['id']:s for s in refs}.values())
