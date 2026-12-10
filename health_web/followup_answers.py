"""Typed followup answers; explicit observations stay separate from context.

This layer interprets an active question, not a disease or a model prediction.
Domain triage adapters retain responsibility for medical decisions.
"""
import re
try:
    from .turkish_nlp import fold, spelling
    from .labels import LABELS
    from .abdominal_safety import LOCATION_REPLIES, onset_reply
    from .glucose_context import parse_reading, UNIT_CLARIFICATION
except ImportError:
    from turkish_nlp import fold, spelling
    from labels import LABELS
    from abdominal_safety import LOCATION_REPLIES, onset_reply
    from glucose_context import parse_reading, UNIT_CLARIFICATION

TYPES={'binary','location','severity','onset_time','onset_mode','onset','explanation'}


def describe(question):
    key=question.get('context_key') or question.get('id')
    kind=question.get('question_type')
    if kind not in TYPES:
        kind=next((name for suffix,name in [('_location','location'),('_severity','severity'),
                    ('_onset_time','onset_time'),('_onset_mode','onset_mode'),('_onset','onset')]
                   if key and key.endswith(suffix)),None)
        if not kind:
            kind='explanation' if question.get('answer_type')=='text' or key in ('hypo_glucose','hypo_glucose_recheck') or not key else 'binary'
    return dict(type=kind,key=key,question=dict(question))


def active(chat):
    if chat.get('assessment_finished') and not chat.get('pending_safety'):return None
    pending=chat.get('pending')
    saved=chat.get('active_followup')
    if saved and (not pending or saved.get('id')==pending):return describe(saved)
    for message in reversed(chat.get('messages',[])):
        if message.get('role')!='assistant':continue
        questions=message.get('questions',[])
        if pending:
            question=next((q for q in questions if q.get('id')==pending),None)
            if question:return describe(question)
        else:
            return describe(questions[0]) if questions else None
    return None


def clarification(spec):
    if (spec['type']=='binary' and not spec['question'].get('id')
            and (spec['key'] or '').endswith('_red_flags')):
        return 'Hangi uyarı belirtisinin bulunduğunu adını yazarak açıklar mısınız? Yoksa “yok”, emin değilseniz “bilmiyorum” diyebilirsiniz.'
    prompts={
        'binary':'Son soruya evet, hayır veya bilmiyorum diyebilir; yeni belirtilerinizi ayrıca yazabilirsiniz.',
        'location':'Hangi bölgede olduğunu tarif eder misiniz? Sağ veya sol tarafı bilmiyorsanız belirtmeniz gerekmez.',
        'severity':'Şiddetini hafif, orta şiddetli veya çok şiddetli olarak tarif eder misiniz?',
        'onset':'Ne zaman ve nasıl başladığını yazabilir misiniz? Örneğin “bu sabah aniden” veya “yavaş yavaş”.',
        'onset_time':'Ne zaman başladığını yazabilir misiniz? Örneğin “dünden beri” veya “iki saat önce”.',
        'onset_mode':'Nasıl başladığını yazabilir misiniz? Örneğin “aniden” veya “yavaş yavaş”.',
        'explanation':'Son soruda istediğim bilgiyi kendi cümlelerinizle biraz daha açıklar mısınız?',
    }
    return prompts[spec['type']]


def _identity(spec):
    return spec['key'] or spec['question'].get('text','')


def unclear(parsed):
    """The reply carries no other information (no fact, triage or context)."""
    return not parsed['facts'] and not parsed['triage'] and not parsed['context']


def retry_exhausted(chat,spec):
    """This question already asked for clarification once."""
    return bool(spec) and chat.get('clarification_retry')==_identity(spec)


def track(chat,spec,result,was_unclear):
    """Remember one clarification request per question; any other reply resets it."""
    if spec and result['needs_clarification'] and was_unclear:
        chat['clarification_retry']=_identity(spec)
    else:
        chat.pop('clarification_retry',None)


def process(text,parsed,spec,give_up=False):
    """give_up: second unclear reply to the same question, recorded as unknown."""
    result=dict(handled=False,needs_clarification=False,clarification=None)
    if not spec:return result
    kind,key=spec['type'],spec['key']
    normalized=spelling(fold(text)).strip(' .!?')  # everyday forms: "bilmiyom", "ağrıyo"
    # Legacy abdominal extraction accepts bare qualifiers. A typed question for
    # another site must not turn "çok şiddetli" into abdominal danger evidence.
    # An explicit new abdominal complaint still reaches independent triage.
    if (key and not key.startswith('abdominal_') and kind in ('severity','onset','onset_time','onset_mode')
            and not re.search(r'\b(?:karnim\w*|karin|midem\w*|mide)\b',normalized)):
        for field in ('abdominal_severity','abdominal_onset','abdominal_onset_time'):
            parsed['context'].pop(field,None)
        parsed['triage'].pop('severe_abdominal_pain',None)
    segment=re.split(r'[,;.!]|\b(?:ayrica|ek olarak|bir de)\b',normalized,maxsplit=1)[0].strip()
    if key and (key in parsed['facts'] or key in parsed['context'] or key in parsed['triage']):
        result['handled']=True
        return result
    # Do not consume explicit information requests as answers.
    if re.search(r'\b(?:nedir|ne demek|hakkinda bilgi)\b',normalized):return result
    # A named answer to the grouped safety question is clinical context, not
    # a new model feature. Bare nouns are not all covered by general extraction.
    if key in ('abdominal_red_flags','abdominal_red_flags_detail'):
        danger_names={
            'vomiting_blood':r'(?:kanli kusma|kan kusuyorum|kan kustum)',
            'loss_of_consciousness':r'(?:bayilma|bayildim|bilinc kaybi)',
            'severe_difficulty_breathing':r'(?:nefes alamiyorum|nefes alma guclugu)',
        }
        confirmed=[token for token,pattern in danger_names.items()
                   if re.fullmatch(pattern+r'(?: var| yasiyorum)?',normalized)]
        if confirmed:
            parsed['context']['abdominal_red_flags_confirmed']=confirmed
            parsed['context'][key]=text.strip()
            parsed['triage'].update({token:'var' for token in confirmed})
            result['handled']=True
            return result
    if kind=='explanation' and not key and (parsed['facts'] or parsed['triage']):
        result['handled']=True
        return result
    uncertain=give_up or bool(re.fullmatch(r'(?:pek |tam )?(?:bilmiyorum|emin degilim|emin olamiyorum|hatirlamiyorum)',segment))
    value=None
    if kind=='binary':
        if uncertain:value='bilmiyorum'
        elif re.fullmatch(r'(?:evet(?: var| oluyor)?|var|mevcut|oluyor|(?:bazen|ara sira|zaman zaman) oluyor)',segment):value='var'
        elif re.fullmatch(r'(?:hayir(?: yok| olmuyor)?|yok|olmuyor)',segment):value='yok'
        # "Evet, gözlerim sulanıyor" must not confirm an unrelated target.
        if parsed['facts'] and key not in parsed['facts'] and not uncertain and not re.search(
                r'\b(?:ayrica|ek olarak|bir de)\b',normalized):value=None
        if value and key:
            if not spec['question'].get('id') and key.endswith('_red_flags') and value=='var':
                parsed['context'][key]='var'
                parsed['context'][key+'_possible_positive']=True
            else:
                target='facts' if key in LABELS and spec['question'].get('id') else 'context'
                parsed[target][key]=value
    elif uncertain and key:
        value='bilmiyorum' if kind=='explanation' else 'unknown'
        parsed['context'][key]=value
    elif kind=='location' and key:
        location=LOCATION_REPLIES.get(segment)
        if not location:
            # "sağ alt bölgesi" names the same site as "sağ alt": drop only these closed
            # region words and look the rest up in the same table. No guessing beyond it.
            head=re.fullmatch(r'(.+?) (?:bolge(?:si|sinde|m|mde)?|taraf(?:i|inda|im|imda)?|kism(?:i|inda|im|imda))',segment)
            location=head and LOCATION_REPLIES.get(head[1])
        if location:
            parsed['context'][key]=location;value=location
            if key=='abdominal_pain_location' and location=='sag alt':
                parsed['triage']['right_lower_abdominal_pain']='var'
    elif kind=='severity' and key:
        match=re.fullmatch(r'(?:agri(?:m)? )?(hafif|orta|orta siddette|orta siddetli|siddetli|cok siddetli|dayanilmaz)(?: agri(?:m)?(?: var)?)?',segment)
        if match:
            value='mild' if match[1]=='hafif' else 'moderate' if match[1].startswith('orta') else 'severe'
            parsed['context'][key]=value
            if key=='abdominal_severity' and value=='severe':parsed['triage']['severe_abdominal_pain']='var'
    elif kind in ('onset','onset_time','onset_mode') and key:
        values=onset_reply(segment)
        mode=values.get('abdominal_onset');time=values.get('abdominal_onset_time')
        if mode and kind!='onset_time':parsed['context'][key]=mode;value=mode
        if time and kind!='onset_mode':
            time_key=key+'_time' if kind=='onset' else key
            parsed['context'][time_key]=time;value=time
        if not value and parsed.get('durations') and kind!='onset_mode':
            value=', '.join(parsed['durations'])
            parsed['context'][key+'_time' if kind=='onset' else key]=value
    elif kind=='explanation' and spec['question'].get('open_prompt') and (uncertain or re.fullmatch(
            r'(?:hayir|yok|hayir yok|(?:hayir )?baska (?:bir )?(?:yakinmam|sikayetim) yok)',segment)):
        # Only the flagged "other complaints" prompt: "no" is a real answer here,
        # uncertainty stays uncertain (never negative). Not a symptom fact.
        value='bilmiyorum' if uncertain else 'yok'
        parsed['context']['other_complaints']=value
    elif kind=='explanation' and key in ('hypo_glucose','hypo_glucose_recheck') and parse_reading(normalized):
        # A value with mg/dl or mmol/L is stored with its unit; a bare number is
        # never given a guessed unit and is clarified once (then recorded unknown).
        measured=parse_reading(normalized)
        if isinstance(measured,dict):
            value=measured['text'];parsed['context'][key]=value
        else:
            result['needs_clarification']=True
            result['clarification']=UNIT_CLARIFICATION
            return result
    elif kind=='explanation' and key in ('hypo_glucose','hypo_glucose_recheck') and re.fullmatch(
            r'(?:hayir |yok )?(?:hayir|yok|olcmedim|olcemedim|olcmedik|olcemiyorum|bilgim yok|olcum yok|olcum yapmadim)',segment):
        # "No measured value": the reading stays unknown; never a low or normal result.
        value='yok'
        parsed['context'][key]=value
    elif kind=='explanation' and key and not re.fullmatch(r'evet(?: var)?|hayir(?: yok)?|var|yok',segment):
        parsed['context'][key]=text.strip()[:1000];value=text
    elif kind=='explanation' and not key and not re.fullmatch(r'evet(?: var)?|hayir(?: yok)?|var|yok',segment):
        parsed['context'].setdefault('followup_explanations',[]).append(
            dict(question=spec['question'].get('text',''),answer=text.strip()[:1000]))
        value=text
    result['handled']=value is not None or give_up
    result['needs_clarification']=not result['handled']
    result['clarification']=clarification(spec) if result['needs_clarification'] else None
    return result


def remember(chat,message):
    """One lifecycle for all response paths, without counting re-displays."""
    questions=message.get('questions',[])
    if questions:
        chat['active_followup']=dict(questions[0])
        chat['finalized']=False
        message['assessment_complete']=False
    elif (message.get('assessment_complete') or message.get('status') in ('emergency','urgent_assessment')
          or (message.get('status')=='assessment_finished' and not chat.get('pending_safety'))):
        chat.pop('active_followup',None)
    elif chat.get('active_followup'):
        message['assessment_complete']=False
        chat['finalized']=False
    return message
