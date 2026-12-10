"""End-of-assessment presentation; does not modify or force diagnostic ranking."""
import re
try:
    from . import assessment_context
    from . import dizziness_safety
    from .glucose_context import protect
    from .response_presentation import supported_leader, advice_sections
    from .source_links import unique_sources
    from .labels import LABELS
    from .department_guidance import guidance as department_guidance
    from .turkish_nlp import duration_class
    from . import doctor_assessment
except ImportError:
    import assessment_context
    import dizziness_safety
    from glucose_context import protect
    from response_presentation import supported_leader, advice_sections
    from source_links import unique_sources
    from labels import LABELS
    from department_guidance import guidance as department_guidance
    from turkish_nlp import duration_class
    import doctor_assessment


# Folded duration words back to Turkish spelling for display only.
_DISPLAY_WORDS={'uc':'üç','dort':'dört','bes':'beş','alti':'altı','gundur':'gündür','haftadir':'haftadır',
                'aydir':'aydır','dun':'dün','dunden':'dünden','bugun':'bugün','bugunden':'bugünden',
                'aksam':'akşam','aksamdan':'akşamdan','gecen':'geçen','basladi':'başladı'}


def _with_symptoms(context,key,text):
    """'nefes darlığı eforla ortaya çıkıyor': the complaint the situation was reported with."""
    tokens=[t for t in context.get(key+'_symptoms','').split(',') if t]
    if not tokens:return text
    names=[LABELS.get(t,t) for t in tokens]
    names=[n[:1].lower()+n[1:] if not n[:2].isupper() else n for n in names]
    return ', '.join(names)+': '+text


def context_summary(chat):
    """Reported trigger, onset and duration of the complaints; context only, never a diagnosis input."""
    context=chat.get('context',{})
    items=[]
    if context.get('positional_trigger')=='standing_up':items.append('ayağa kalkınca ortaya çıkıyor')
    if context.get('sudden_start')=='var':items.append('aniden başlıyor')
    if context.get('worse_at_night')=='var':items.append('geceleri artıyor')
    if context.get('worse_after_meals')=='var':items.append('yemekten sonra artıyor')
    if context.get('exertional')=='var':items.append(_with_symptoms(context,'exertional','eforla ortaya çıkıyor'))
    if context.get('lying_trigger')=='var':items.append(_with_symptoms(context,'lying_trigger','yatınca ortaya çıkıyor'))
    if context.get('morning_pattern')=='var':items.append(_with_symptoms(context,'morning_pattern','sabahları oluyor'))
    if context.get('night_pattern')=='var' and context.get('worse_at_night')!='var':
        items.append(_with_symptoms(context,'night_pattern','geceleri oluyor'))
    if context.get('age'):items.append('yaş: '+str(context['age']))
    if chat.get('facts',{}).get('food_exposure')=='var':items.append('bir yiyecekten sonra başladı')
    for duration in chat.get('durations',[]):
        items.append('süre: '+' '.join(_DISPLAY_WORDS.get(w,w) for w in duration.split()))
    return ('Belirttiğiniz ek bilgiler: '+', '.join(items)+'.') if items else None


# Anatomy context is an answer about the person, not a reported symptom: not listed as one.
HIDDEN_FACTS={'prostate_context','food_exposure'}
# Round 5b (user decision 2026-12-08): every result with a reported lump or swelling carries this note.
MASS_NOTE='Yeni çıkan veya büyüyen şişlikleri doktorunuza gösterin.'
MASS_FACT=re.compile(r'(?:_mass|_lump|lump|_swelling|^swollen_\w+|^swelling_joints|^skin_growth)$')


URGENCY={
    'today':'Aciliyet: Bugün doktora başvurun.',
    'soon':'Aciliyet: Bugün veya yarın doktora başvurun.',
    'home':'Aciliyet: Evde izlem; belirtiler kötüleşir veya birkaç gün içinde geçmezse doktora başvurun.',
}


# Long-standing complaint (weeks or more, from the user's own duration words): the "a few days"
# wording of the home line does not fit, so the same level gets a planned-visit wording.
URGENCY_LONG=('Aciliyet: Acil bir durum görünmüyor; yakınmanız uzun süredir devam ettiği için doktor '
              'randevusu alın. Belirtiler kötüleşirse daha erken başvurun.')
# Fever together with a shown, source-supported candidate whose NHS page asks for an urgent
# appointment (pages opened 2026-12-08): Dental abscess ("urgent dentist appointment or NHS 111"),
# Kidney infection and Acute cholecystitis ("urgent GP appointment or NHS 111"), Diverticular disease
# and diverticulitis (urgent GP/111 with "a high temperature, or you feel hot, cold or shivery").
FEVER_TODAY={'tooth abscess','pyelonephritis','cholecystitis','diverticulitis'}
FEVER_TOKENS=('fever','high_fever','mild_fever')


def urgency(chat,insufficient,candidates=(),lead=None):
    """Lowest allowed urgency for the result line; emergencies never reach the result screen.

    - an uncertain red flag ("bilmiyorum" to a grouped safety question) -> at least today;
    - fever with a shown candidate from FEVER_TODAY -> today;
    - high fever with too little information to tell conditions apart -> today or tomorrow;
    - the singled-out condition (lead) needs a doctor's examination by its source page
      (doctor_assessment, 2026-12-09) -> at least an appointment, never home care;
    - otherwise home care with the usual "when to see a doctor" advice below.
    """
    triage=chat.get('triage',{})
    if dizziness_safety.unresolved(triage) or triage.get('hypo_red_flags')=='bilmiyorum':return 'today'
    if (any(chat['facts'].get(t)=='var' for t in FEVER_TOKENS) and
            any(c.get('disease') in FEVER_TODAY and c.get('compatibility')=='supported' for c in candidates)):
        return 'today'
    if chat['facts'].get('high_fever')=='var' and insufficient:return 'soon'
    if lead and doctor_assessment.needs_visit(lead):return 'appointment'
    return 'home'


def urgency_text(chat,level,lead=None):
    if level=='appointment':return doctor_assessment.text(lead)
    if level=='home' and duration_class(chat.get('durations',[])):return URGENCY_LONG
    return URGENCY[level]


def finish(chat,raw,recommendations,base=None,reason='question_limit'):
    raw=assessment_context.apply(raw,chat.get('context',{}),chat.get('triage',{}),chat.get('facts',{}))
    insufficient=reason=='insufficient_information'
    candidates=[] if insufficient else raw.get('candidates',[])[:3]
    leader=None if (insufficient or raw.get('assessment_incomplete') or raw.get('glucose_leader_withheld')) else supported_leader(raw.get('candidate_audit',[]))
    signature=None if insufficient else next((r for r in raw.get('candidate_audit',[])
                                              if r.get('signature') and r.get('compatibility')=='supported'),None)
    if signature and leader and leader['disease']!=signature['disease']:signature=None
    observations=[]
    for value,title in [('var','Bildirdiğiniz belirtiler'),('yok','Olmadığını belirttikleriniz'),('bilmiyorum','Emin olmadığınız belirtiler')]:
        tokens=[k for k,v in chat['facts'].items() if v==value and k not in HIDDEN_FACTS]
        if tokens:observations.append(title+': '+', '.join(LABELS.get(k,k) for k in tokens)+'.')
    extra=context_summary(chat)
    if extra:observations.append(extra)
    # Uncertain red flags: the 112 advice is repeated on the result screen.
    observations.extend(dizziness_safety.unresolved_notes(chat.get('triage',{})))
    parts=['Değerlendirme tamamlandı.']
    if insufficient:
        # One (or only nonspecific) reported symptom with denied follow-ups is not
        # enough to tell conditions apart: say so instead of naming a candidate.
        parts=['Değerlendirme tamamlandı, ancak yeterli bilgi bulunamadı.',
               'Bildirdiğiniz belirtiler, olası durumları birbirinden ayırt etmek için yeterli değil. '
               'Bu nedenle hastalık adı önermiyorum. Bu, yakınmalarınızın önemsiz olduğu anlamına gelmez; '
               'bu değerlendirme kesin tanı değildir.']
    elif signature:
        # User-approved single specific sign (symptom_compatibility.SIGNATURES), 2026-12-08.
        parts.append('Bildirdiğiniz bulgu en çok '+signature.get('display_name',signature['disease'])+
                     ' ile uyumlu. Bu kesin tanı değildir; bir doktor muayenesiyle doğrulanmalıdır.')
    elif leader:
        parts.append('Şu ana kadar verdiğiniz bilgilere göre belirtileriniz en çok '+leader.get('display_name',leader['disease'])+' ile örtüşüyor. Ancak bu kesin tanı değildir.')
    elif candidates:
        # Name the already selected source-supported candidates (max 3, existing
        # order). No scores, no new candidates, no forced single leader.
        named=[]
        for candidate in candidates:
            if candidate.get('compatibility')!='supported':continue
            matched=[LABELS.get(s,s).replace('I','ı').replace('İ','i').lower()
                     for s in candidate.get('matched_symptoms',[])]
            name=candidate.get('display_name',candidate['disease'])
            named.append(name+(' ('+', '.join(matched)+')' if matched else ''))
        if len(named)==1 and not raw.get('context_leader_blocked') and not raw.get('glucose_leader_withheld'):
            # One source-supported candidate: name it plainly instead of "cannot single one out".
            # Not when the reported context (site/onset) withholds it: then it is not singled out.
            parts.append('Bildirdiğiniz belirtiler en çok '+named[0]+' ile ilişkili görünüyor.')
        else:
            parts.append('Belirtiler birkaç farklı durumla uyumlu; tek bir durumu güvenle öne çıkaramıyorum.')
            if named:
                parts[-1]+=(' Bildirdiğiniz belirtilerle kaynaklı ilişkisi bulunan durumlar: '+', '.join(named)+'. '
                            'Bu adlar belirtilerinizle ilişkili olabilecek durumlardır; hangisinin daha olası '
                            'olduğunu göstermez.')
    else:
        parts.append('Anlattıklarınızla tek bir durumu güvenle öne çıkaramıyorum. Bu, yakınmalarınızın önemsiz olduğu anlamına gelmez.')
        # Round 5: no catalog condition fits the reported complaints at all.
        if not any(r.get('compatibility')=='supported' for r in raw.get('candidate_audit',[])):
            parts.append('Bildirdiğiniz yakınmalar bu sohbetin kapsadığı durumlardan biriyle belirgin biçimde örtüşmüyor. '
                         'Aile hekiminize başvurmanız uygun olur; hekiminiz gerekli görürse kan testleri isteyebilir.')
    if reason=='no_discriminating_question' and not leader and not signature and not insufficient and candidates:
        # Ö2: the chat ran out of questions that separate the named conditions.
        parts.append('Bildirdiğiniz belirtiler bu durumların birden fazlasında görülebiliyor ve aralarındaki '
                     'ayrımı yapacak, burada sorabileceğim başka bir soru kalmadı. Ayrımı bir hekim muayene ve '
                     'gerekirse testlerle yapabilir.')
    # Assessment first, then a compact record of relevant observations.
    if not leader and not insufficient and not signature:parts[-1]+=' Bu değerlendirme kesin tanı değildir.'
    lead=(signature or leader or {}).get('disease')
    level=urgency(chat,insufficient,candidates,lead)
    parts.insert(1,urgency_text(chat,level,lead))  # every result carries an urgency line right under the heading
    parts.extend(observations)
    if any(v=='var' and MASS_FACT.search(k) for k,v in chat['facts'].items()):parts.append(MASS_NOTE)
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
    if signature:refs+=signature.get('sources',[])
    refs+=department_sources
    refs += [s for r in raw.get('candidate_context_audit',[]) for s in r['sources']]
    message=dict(base or {})
    if insufficient:message['candidates']=[]
    message.update(role='assistant',text='\n\n'.join(parts),questions=[],sections=sections,
        recommendations=recommendations,departments=departments,sources=unique_sources(refs),assessment_complete=True,
        completion_reason=reason,presentation=dict(mode='final',lead_condition=leader['disease'] if leader else None),
        is_diagnosis=False,clinical_probability=False,narrative_candidates=True,safety_pending=False,urgency=level)
    if not base:
        message.update(status='assessment_finished',candidates=chat.get('last_public_candidates',[]),result_updated=False)
    chat['finalized']=True
    return assessment_context.attach(protect(message,chat),raw)
