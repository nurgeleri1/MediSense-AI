"""Compact followup wording only; never change model evaluation or API candidates."""
import re


def advice_policy(message,previous=None,requested=False):
    """UI visibility only; retain every recommendation and source in the API."""
    recommendations=message.get('recommendations',{})
    full=bool(message.get('assessment_complete') or requested)
    updated=set()
    if previous is not None:
        for category in ('doctor','avoid','warnings'):
            before={(r.get('id'),r.get('text')) for r in previous.get(category,[])}
            if any((r.get('id'),r.get('text')) not in before for r in recommendations.get(category,[])):
                updated.add(category)
    visible=[]
    for section in message.get('sections',[]):
        title=section['title']
        critical=(message.get('status') in ('emergency','urgent_assessment','safety_clarification')
                  or title=='Acil Durum Belirtileri'
                  or bool(re.search(r'112|acil|gecikme|hemen|araç kullanmayın',section.get('text',''),re.I)))
        update=(title=='Ne Zaman Doktora Başvurmalısınız?' and 'doctor' in updated) or (
                title=='Size Önerilerim' and 'avoid' in updated)
        if full or critical or update:visible.append(title)
    message.setdefault('presentation',{})['visible_advice_sections']=visible
    return message


def blocking_rivals(audit):
    """Reported evidence that prevents strict inclusion; no model reordering."""
    if not audit:return []
    evidence=set(audit[0].get('matched_symptoms',[]))
    return [r for r in audit[1:] if r.get('matched_symptoms') and
            r.get('compatibility') in ('supported','needs_clarification') and
            not set(r['matched_symptoms'])<evidence]


URGENT_WORDS=re.compile(r'112|acil|gecikme|hemen',re.I)
_STOP={'ve','veya','ya','da','de','ile','ise','bir','bu','su','o','gibi','daha','cok','varsa','ederse','eslik',
       'olursa','sizde','size','alin','doktora','basvurun','saglik','degerlendirmesi','degerlendirme'}


def _stems(text):
    try:
        from .turkish_nlp import fold
    except ImportError:
        from turkish_nlp import fold
    return {w[:5] for w in re.findall(r'[a-z0-9]+',fold(text)) if w not in _STOP and len(w)>1}


def _near_duplicate(a,b):
    """Two recommendations say the same thing: most content words (5-letter stems) of the shorter one
    occur in the other (at least five), and every number word of the shorter one too (time thresholds never merge)."""
    sa,sb=_stems(a),_stems(b)
    if not sa or not sb:return False
    small,large=(sa,sb) if len(sa)<=len(sb) else (sb,sa)
    numbers={'bir','iki','uc','dort','bes','alti','yedi','sekiz','dokuz','on','yirmi','otuz'}
    if {w for w in small if w.isdigit() or w in numbers}-large:return False
    shared=small&large
    return len(shared)>=5 and len(shared)/len(small)>=0.6


ACTION=re.compile(r'\s*(?:(?:gecikmeden|hemen|mutlaka|vakit kaybetmeden) )?(?:bir )?(?:doktora başvurun|sağlık '
                  r'değerlendirmesi alın|değerlendirme alın|tıbbi değerlendirme alın)\.?\s*$')


def conditions(text):
    """The warning conditions of a recommendation: its sentences split at commas and "veya/ya da", with
    the closing action ("... doktora başvurun") removed."""
    parts=[]
    for sentence in re.split(r'(?<=[.!?])\s+',text.strip()):
        sentence=ACTION.sub('',sentence).strip(' .;')
        parts.extend(p.strip(' .;') for p in re.split(r',\s*|;\s*|\s+(?:veya|ya da)\s+',sentence))
    return [p for p in parts if _stems(p)]


def covered(condition,text):
    """At least half of the condition's content words occur in the text."""
    words=_stems(condition)
    return len(words&_stems(text))*2>=len(words)


def _merge_conditions(kept,dropped):
    """The kept text plus every condition of the dropped repeat that it does not already state."""
    missing=[c for c in conditions(dropped) if not covered(c,kept)]
    if not missing:return kept
    return kept.rstrip()+' Aynı öneri şu durumlarda da geçerlidir: '+', '.join(missing)+'.'


def advice_sections(recommendations):
    """Compact display only; preserve original records and all warning content."""
    seen=set()
    def unique_text(text):
        sentences=re.split(r'(?<=[.!?])\s+',text.strip())
        kept=[]
        for sentence in sentences:
            key=' '.join(sentence.split()).casefold()
            if key and key not in seen:
                seen.add(key)
                kept.append(sentence)
        return ' '.join(kept)
    # Give safety messages priority over repeated text in routine sections.
    warnings=[text for r in recommendations.get('warnings',[]) if (text:=unique_text(r['text']))]
    doctors=[text for r in recommendations.get('doctor',[]) if (text:=unique_text(r['text']))]
    # 2026-12-09: every doctor recommendation is its own bullet (never joined with ";"), and a
    # recommendation that repeats an earlier one in other words is dropped (_near_duplicate); when the
    # repeat carries urgent wording ("gecikmeden", "hemen", "112") that the kept one lacks, the repeat
    # is kept instead, so no urgent action is lost.
    # 2026-12-09 (user decision): a dropped repeat never loses a condition of its own: its conditions
    # that the kept item does not already state are appended to the kept item (_merge_conditions).
    kept=[]
    for text in doctors:
        same=next((i for i,other in enumerate(kept) if _near_duplicate(text,other)),None)
        if same is None:
            kept.append(text)
        elif URGENT_WORDS.search(text) and not URGENT_WORDS.search(kept[same]):
            kept[same]=_merge_conditions(text,kept[same])
        else:
            kept[same]=_merge_conditions(kept[same],text)
    doctors=kept
    care=[]
    for key in ('care','avoid'):
        for r in recommendations.get(key,[]):
            text=unique_text(r['text'])
            if text:care.append(('Kaçının: ' if key=='avoid' else '')+text)
    # Do not drop a critical instruction even if it appears in a care record.
    critical=[text for text in care if text.startswith('Kaçının: ') or
              re.search(r'112|acil|gecikme|hemen',text,re.I)]
    regular=[text for text in care if text not in critical]
    care=critical+regular
    if len(care)>4:
        care=care[:3]+[' '.join(care[3:])]
    if not care:
        care=['Bu yakınmalar için önerebileceğim doğrulanmış bir evde bakım bilgisi bulunmuyor.']
    sections=[]
    for title,items in [('Size Önerilerim',care),
                        ('Ne Zaman Doktora Başvurmalısınız?',doctors),
                        ('Acil Durum Belirtileri',warnings)]:
        if not items:continue
        text='\n'.join('• '+item for item in items)
        sections.append(dict(title=title,text=text,block=title+'\n'+text))
    return sections

def useful_questions(raw,positive,negative,uncertain,_fallback=False):
    """Keep documented discriminators whose answer changes the existing assessment."""
    try:
        from .symptom_compatibility import assess, canonical, knowledge, questions as recorded_questions
        from .followup_prompts import question_text
        from .labels import LABELS
        from .assessment_policy import insufficient_evidence
    except ImportError:
        from symptom_compatibility import assess, canonical, knowledge, questions as recorded_questions
        from followup_prompts import question_text
        from labels import LABELS
        from assessment_policy import insufficient_evidence
    audit=raw.get('candidate_audit',[])
    if not audit:return []
    # Question-pool filter only; the audit, candidates and leader are unchanged.
    # Same nonspecific set as assessment_policy.cautious_result().
    nonspecific={'nausea','dizziness','fatigue'}
    eligible=[set(r['matched_symptoms']) for r in audit if r.get('matched_symptoms')
              and r.get('compatibility') in ('supported','needs_clarification')]
    supported_sets=[set(r['matched_symptoms']) for r in audit if r.get('matched_symptoms')
                    and r.get('compatibility')=='supported']
    has_specific=any(matched-nonspecific for matched in eligible)
    def weak(record):
        matched=set(record.get('matched_symptoms',[]))
        # (a) Only nonspecific matches while another candidate has specific evidence.
        if has_specific and matched<=nonspecific:return True
        # (b) A single match already contained in a larger supported candidate.
        return len(matched)==1 and any(matched<other for other in supported_sets)
    pool=[r for r in audit if r.get('matched_symptoms') and
          r.get('compatibility') in ('supported','needs_clarification') and not weak(r)][:3]
    if not pool:return []
    # Recover relevant blockers beyond the three displayed candidates. One
    # nonspecific match remains uncertainty, not a reason to tour the catalog.
    covered={s for r in pool if r.get('compatibility')=='supported'
             for s in r['matched_symptoms']}
    # A remote rival that only reuses evidence already explained by the
    # supported shortlist adds no unresolved reported complaint. Do not ask
    # its catalog questions merely to change an internal missing-field list.
    blockers=[r for r in blocking_rivals(audit) if len(set(r['matched_symptoms']))>=2
              and set(r['matched_symptoms'])-covered
              and not r.get('explicit_conflicts') and not weak(r)]
    for item in blockers:
        if item not in pool:pool.append(item)
    rules={r['disease']:r for r in knowledge()['rules']}
    top=pool[0]
    rule=rules.get(top['disease'],{})
    targets=set(top.get('missing_discriminators',[]))|set(rule.get('distinctive_symptoms',[]))
    # Contrast with the nearest alternatives, not unrelated catalog conditions.
    for item in pool[1:]:
        other=rules.get(item['disease'],{})
        targets.update(item.get('missing_discriminators',[]))
        targets.update(other.get('distinctive_symptoms',[]))
    # Ö1 (2026-12): the shortlisted candidates' own documented questions are also targets
    # (e.g. blood in urine for a urinary infection vs cystitis, eyelid pain for a stye vs a
    # chalazion). Only questions whose yes/no answer changes the assessment survive the
    # signature test below, so this adds discriminating questions, never a catalog tour.
    for item in pool:
        if item.get('compatibility')=='supported':
            targets.update(rules.get(item['disease'],{}).get('questions',[]))
    # A candidate supported only by nonspecific observations (e.g. hypoglycaemia via
    # dizziness alone) has no missing discriminator, so its own documented catalog
    # questions were never asked. Add them; the yes/no signature test below still
    # drops any question whose answer would not change the assessment.
    # Only when every supported candidate rests on nonspecific observations, so flows
    # with specific evidence keep their existing question choice and order.
    weak_only=bool(supported_sets) and all(matched<=nonspecific for matched in supported_sets)
    # Fallback pass only (see the end): no supported candidate rests on >=2 reported
    # symptoms with one specific, e.g. a single specific symptom such as frequent urination.
    if _fallback:
        weak_only=bool(supported_sets) and not any(len(matched)>=2 and matched-nonspecific
                                                   for matched in supported_sets)
    if weak_only:
        for item in pool:
            if item.get('compatibility')=='supported':
                targets.update(rules.get(item['disease'],{}).get('questions',[]))
    targets=canonical(targets)
    known=canonical(positive,True)|canonical(negative)|canonical(uncertain)
    order=[r['disease'] for r in sorted(audit,key=lambda r:r['model_rank'])]
    blocker_names={b['disease'] for b in blockers}
    def signature(records):
        lead=supported_leader(records)
        # Nonspecific-only evidence: whether any supported candidate would rest on >=2
        # reported symptoms, one specific (assessment_policy.insufficient_evidence). Such an
        # answer decides whether a condition may be named at all. Other flows: unchanged.
        sufficient=weak_only and any(r.get('compatibility')=='supported' and len(set(r['matched_symptoms']))>=2
                                     and set(r['matched_symptoms'])-nonspecific for r in records)
        return (sufficient,lead['disease'] if lead else None,
                tuple(r['disease'] for r in records if r.get('compatibility')=='supported')[:3],
                tuple((r['disease'],r.get('compatibility'),tuple(r.get('missing_discriminators',[])),
                       tuple(r.get('denied_discriminators',[])),tuple(r.get('uncertain_discriminators',[])))
                      for r in records if r['disease'] in blocker_names))
    result=[]
    questions=list(raw.get('questions',[]))
    seen={q.get('symptom') for q in questions}
    # The adapter prioritizes supported conditions. Recover existing mandatory
    # questions for nearby alternatives before deciding that no useful question remains.
    for item in pool:
        missing=canonical(item.get('missing_discriminators',[]))
        for question in recorded_questions([item],positive,negative,uncertain):
            token=question['symptom']
            if token not in seen and token in LABELS and next(iter(canonical([token]))) in missing:
                questions.append(dict(question,text=question_text(token,LABELS)))
                seen.add(token)
    for question in questions:
        token=question.get('symptom')
        # The combined exposure token cannot distinguish medicine use from
        # chemical poisoning. It is not a routine disease discriminator.
        if token=='noninfectious_exposure':continue
        # Anatomy is never collected in this chat; do not assume it or ask it
        # just to separate model candidates.
        if token=='prostate_context':continue
        key=next(iter(canonical([token])))
        if key not in targets or key in known:continue
        yes=assess(order,list(positive)+[token],negative,uncertain)
        no=assess(order,positive,list(negative)+[token],uncertain)
        if signature(yes)!=signature(no):result.append(question)
    # Among useful questions prefer those directly related to the leading
    # current condition, rather than extending a more remote alternative.
    top_name=top.get('display_name',top['disease'])
    result.sort(key=lambda q:top_name not in q.get('related_conditions',[]))
    # Narrow fallback: only when this filter leaves no question and the evidence is
    # insufficient, also weigh the candidates' own documented questions. The yes/no
    # signature test above still keeps only answers that can change the result.
    if not result and not _fallback and insufficient_evidence(raw):
        return useful_questions(raw,positive,negative,uncertain,_fallback=True)
    return result

def supported_leader(audit):
    if not audit:return None
    top=audit[0]
    # Missing catalog coverage is not contrary evidence. Only an uncovered
    # candidate ranked ahead of the proposed leader prevents that conclusion.
    if any(r.get('compatibility')=='not_covered' and
           r.get('model_rank',0)<=top.get('model_rank',0) for r in audit):return None
    evidence=set(top.get('matched_symptoms',[]))
    if top.get('compatibility')!='supported' or len(evidence)<2:return None
    if any(top.get(k) for k in ('explicit_conflicts','missing_discriminators','denied_discriminators','uncertain_discriminators')):return None
    # Strict set inclusion of documented reported facts, across the complete
    # audit. No LR score gap, medical weighting or inference from missing facts.
    if blocking_rivals(audit):return None
    return top


def present(parts,sections,raw,current,recommendations,previous,compact,labels,information=False,
            candidate_paragraphs=()):
    if raw.get('status')!='possible_conditions':
        return parts,sections,dict(mode='initial',lead_condition=None)
    leader=None if (raw.get('assessment_incomplete') or raw.get('glucose_leader_withheld')) else supported_leader(raw.get('candidate_audit',[]))
    if information:
        return parts,sections,dict(mode='followup' if compact else 'initial',
                                   lead_condition=leader['disease'] if leader else None)
    # Candidate-list prose is marked by its producer, never by a disease-name
    # prefix that could also introduce a requested medical explanation.
    parts=[p for p in parts if not p.startswith('Olası Hastalıklar\n') and p not in candidate_paragraphs]
    if leader:
        name=leader.get('display_name',leader['disease'])
        summary='Şu ana kadar verdiğiniz bilgilere göre belirtileriniz en çok '+name+' ile örtüşüyor. Ancak bu kesin tanı değildir.'
    else:
        supported=[r for r in raw.get('candidate_audit',[]) if r.get('compatibility')=='supported']
        if len(supported)==1:
            # A single candidate is not "one of several": neutral wording instead.
            summary='Durumu netleştirmek için birkaç bilgiye daha ihtiyacım var.'
        else:
            summary='Anlattıklarınız birkaç farklı durumla ilişkili olabilir; şu anda tek bir durumu güvenle öne çıkaramıyorum.'
    # Keep the current assessment visible on every turn; omit repeated generic
    # acknowledgements without touching corrections or informational answers.
    parts=[p for p in parts if not p.startswith(('Şu anki bilgilerle değerlendirme değişmedi.',
           'Bu belirtiler zaten kayıtlı;', 'Şimdilik başka sorum yok.',
           'Beş takip sorusunu tamamladık.'))]
    parts.insert(0,summary)
    if not compact:return parts,sections,dict(mode='initial',lead_condition=leader['disease'] if leader else None)
    kept=[];unchanged=False
    def signature(value):
        if not isinstance(value,list):return value
        return sorted((r['id'],r['text'],tuple(s['url'] for s in r['sources'])) for r in value)
    categories={'Size Önerilerim':('care','avoid','missing_care'),
                'Ne Zaman Doktora Başvurmalısınız?':('doctor',)}
    for section in sections:
        keys=categories.get(section['title'])
        if keys and previous is not None and all(signature(recommendations.get(k))==signature(previous.get(k)) for k in keys):
            parts=[p for p in parts if p!=section['block']];unchanged=True
        else:kept.append(section)
    return parts,kept,dict(mode='followup',lead_condition=leader['disease'] if leader else None,
                          basis='strict_source_evidence_inclusion',clinical_probability=False)
