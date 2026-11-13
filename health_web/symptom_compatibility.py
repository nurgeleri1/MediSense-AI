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


def assess(order,positive,negative=(),uncertain=()):
    """Return every model candidate with auditable, non-probabilistic evidence."""
    pos=canonical(positive,True);neg=canonical(negative);unk=canonical(uncertain)
    rules={r['disease']:r for r in knowledge()['rules']}
    records=[]
    for rank,disease in enumerate(order,1):
        rule=rules.get(disease)
        item=dict(disease=disease,display_name=DISEASE_LABELS[disease],model_rank=rank,
                  matched_symptoms=[],explicit_conflicts=[],missing_discriminators=[],
                  denied_discriminators=[],sources=[],compatibility='not_covered')
        if rule:
            supported=canonical(rule['support'],True)
            matched=sorted(pos&supported)
            anchors_any=canonical(rule.get('anchor_any',[]))
            anchors_all=canonical(rule.get('anchor_all',[]))
            missing=(anchors_all-pos)| (anchors_any-pos if anchors_any and not pos&anchors_any else set())
            conflicts=(pos&canonical(rule.get('less_support_if_present',[])))
            status='supported' if matched and not missing and not conflicts else 'needs_clarification' if matched else 'no_reported_support'
            item.update(matched_symptoms=matched,explicit_conflicts=sorted(conflicts),
                        denied_symptoms=sorted(neg&supported),
                        missing_discriminators=sorted(missing-neg),denied_discriminators=sorted(missing&neg),
                        uncertain_discriminators=sorted(missing&unk),sources=[reference(rule)],
                        compatibility=status,compatibility_note=rule.get('note',''))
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
    known=canonical(positive,True)|canonical(negative)|canonical(uncertain)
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


