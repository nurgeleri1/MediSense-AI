"""End-of-assessment presentation; does not modify or force diagnostic ranking."""
try:
    from . import assessment_context
    from . import dizziness_safety
    from .glucose_context import protect
    from .response_presentation import supported_leader, advice_sections
    from .source_links import unique_sources
    from .labels import LABELS
    from .department_guidance import guidance as department_guidance
except ImportError:
    import assessment_context
    import dizziness_safety
    from glucose_context import protect
    from response_presentation import supported_leader, advice_sections
    from source_links import unique_sources
    from labels import LABELS
    from department_guidance import guidance as department_guidance


# Folded duration words back to Turkish spelling for display only.
_DISPLAY_WORDS={'uc':'üç','dort':'dört','bes':'beş','alti':'altı','gundur':'gündür','haftadir':'haftadır',
                'aydir':'aydır','dun':'dün','dunden':'dünden','bugun':'bugün','bugunden':'bugünden',
                'aksam':'akşam','aksamdan':'akşamdan','gecen':'geçen','basladi':'başladı'}


def context_summary(chat):
    """Reported trigger, onset and duration of the complaints; context only, never a diagnosis input."""
    context=chat.get('context',{})
    items=[]
    if context.get('positional_trigger')=='standing_up':items.append('ayağa kalkınca ortaya çıkıyor')
    if context.get('sudden_start')=='var':items.append('aniden başlıyor')
    if context.get('worse_at_night')=='var':items.append('geceleri artıyor')
    if context.get('worse_after_meals')=='var':items.append('yemekten sonra artıyor')
    if context.get('exertional')=='var':items.append('eforla ortaya çıkıyor')
    for duration in chat.get('durations',[]):
        items.append('süre: '+' '.join(_DISPLAY_WORDS.get(w,w) for w in duration.split()))
    return ('Belirttiğiniz ek bilgiler: '+', '.join(items)+'.') if items else None


def finish(chat,raw,recommendations,base=None,reason='question_limit'):
    raw=assessment_context.apply(raw,chat.get('context',{}),chat.get('triage',{}))
    insufficient=reason=='insufficient_information'
    candidates=[] if insufficient else raw.get('candidates',[])[:3]
    leader=None if (insufficient or raw.get('assessment_incomplete')) else supported_leader(raw.get('candidate_audit',[]))
    observations=[]
    for value,title in [('var','Bildirdiğiniz belirtiler'),('yok','Olmadığını belirttikleriniz'),('bilmiyorum','Emin olmadığınız belirtiler')]:
        tokens=[k for k,v in chat['facts'].items() if v==value]
        if tokens:observations.append(title+': '+', '.join(LABELS.get(k,k) for k in tokens)+'.')
    extra=context_summary(chat)
    if extra:observations.append(extra)
    if dizziness_safety.unresolved(chat.get('triage',{})):observations.append(dizziness_safety.UNRESOLVED_NOTE)
    parts=['Değerlendirme tamamlandı.']
    if insufficient:
        # One (or only nonspecific) reported symptom with denied follow-ups is not
        # enough to tell conditions apart: say so instead of naming a candidate.
        parts=['Değerlendirme tamamlandı, ancak yeterli bilgi bulunamadı.',
               'Bildirdiğiniz belirtiler, olası durumları birbirinden ayırt etmek için yeterli değil. '
               'Bu nedenle hastalık adı önermiyorum. Bu, yakınmalarınızın önemsiz olduğu anlamına gelmez; '
               'bu değerlendirme kesin tanı değildir.']
    elif leader:
        parts.append('Şu ana kadar verdiğiniz bilgilere göre belirtileriniz en çok '+leader.get('display_name',leader['disease'])+' ile örtüşüyor. Ancak bu kesin tanı değildir.')
    elif candidates:
        parts.append('Belirtiler birkaç farklı durumla uyumlu; tek bir durumu güvenle öne çıkaramıyorum.')
        # Name the already selected source-supported candidates (max 3, existing
        # order). No scores, no new candidates, no forced single leader.
        named=[]
        for candidate in candidates:
            if candidate.get('compatibility')!='supported':continue
            matched=[LABELS.get(s,s).replace('I','ı').replace('İ','i').lower()
                     for s in candidate.get('matched_symptoms',[])]
            name=candidate.get('display_name',candidate['disease'])
            named.append(name+(' ('+', '.join(matched)+')' if matched else ''))
        if named:
            parts[-1]+=(' Bildirdiğiniz belirtilerle kaynaklı ilişkisi bulunan durumlar: '+', '.join(named)+'. '
                        'Bu liste ve sıralama klinik hastalık olasılığı göstermez.')
    else:
        parts.append('Anlattıklarınızla tek bir durumu güvenle öne çıkaramıyorum. Bu, yakınmalarınızın önemsiz olduğu anlamına gelmez.')
    # Assessment first, then a compact record of relevant observations.
    if not leader and not insufficient:parts[-1]+=' Bu değerlendirme kesin tanı değildir.'
    parts.extend(observations)
    if any(r['negative_answers_are_not_all_clear'] for r in raw.get('candidate_context_audit',[])):
        parts.append('Olumsuz yanıtlar yalnız sorulan uyarı belirtileri içindir; tüm nedenleri veya tehlikeleri dışlamaz.')
    sections=advice_sections(recommendations)
    parts.extend(section['block'] for section in sections)
    if not recommendations.get('doctor'):
        parts.append('Kişisel değerlendirme için sağlık uzmanına danışabilirsiniz; bu görüşme muayenenin yerine geçmez.')
    department_raw=dict(raw,candidates=[]) if (raw.get('context_leader_blocked') or insufficient) else raw
    departments,department_sources=department_guidance(chat['facts'],department_raw,leader)
    if departments:
        title='Hangi Bölüme Başvurmalısınız?'
        text='\n'.join('• '+item['department']+': '+item['reason'] for item in departments)
        text+='\nBu öneriler kesin tanı veya zorunlu sevk anlamına gelmez.'
        block=title+'\n'+text
        sections.append(dict(title=title,text=text,block=block))
        parts.append(block)
    parts.append('Yeni bir belirti ekleyebilir veya önceki yanıtınızı düzeltebilirsiniz.' if reason!='early_stop'
                 else 'Yeni belirti eklemek veya yanıtınızı düzeltmek için “devam” yazabilirsiniz.')
    refs=list((base or {}).get('sources',[]))+raw.get('sources',[])
    refs=[s for s in refs if isinstance(s,dict) and 'id' in s]
    refs += [s for c in candidates for s in c.get('sources',[])]+recommendations.get('sources',[])
    if leader:refs+=leader.get('sources',[])
    refs+=department_sources
    refs += [s for r in raw.get('candidate_context_audit',[]) for s in r['sources']]
    message=dict(base or {})
    if insufficient:message['candidates']=[]
    message.update(role='assistant',text='\n\n'.join(parts),questions=[],sections=sections,
        recommendations=recommendations,departments=departments,sources=unique_sources(refs),assessment_complete=True,
        completion_reason=reason,presentation=dict(mode='final',lead_condition=leader['disease'] if leader else None),
        is_diagnosis=False,clinical_probability=False,narrative_candidates=True,safety_pending=False)
    if not base:
        message.update(status='assessment_finished',candidates=chat.get('last_public_candidates',[]),result_updated=False)
    chat['finalized']=True
    return assessment_context.attach(protect(message,chat),raw)
