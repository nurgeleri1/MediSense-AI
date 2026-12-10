"""Stateful Turkish dialogue around the unchanged symptom ranking function."""
import re
try:
    from . import assessment_context
    from . import dizziness_safety
    from . import red_flags
    from . import unrecognized
    from . import followup_answers
    from . import glucose_context
    from .abdominal_safety import assessment as abdominal_assessment, SOURCES as ABDOMINAL_SOURCES, LOCATION_REPLIES, unresolved_report as unresolved_abdominal_report, clarify_report as clarify_abdominal_report
    from .health_scope import route, educational, record, REFUSAL, OFF_TOPIC, CLOSING_REPLY, UNRECOGNIZED_COMPLAINT
    from .medicines import answer as drug_answer, emergency_reason as drug_emergency_reason, personal_context_information
    from .assessment_policy import cautious_result, insufficient_evidence
    from .mapping_102 import NHS_KEYS, knowledge_candidates, CLARIFICATIONS
    from .turkish_nlp import extract, fold, polarity, duration_answers, duration_question
    from .labels import LABELS, AMBIGUOUS
    from .web_safety import emergency as expanded_emergency
    from .exposure_safety import clarify as exposure_clarification
    from .condition_catalog import description as catalog_description
    from .health_recommendations import recommend
    from .medical_information import description, guidance, intent, source
    from .source_links import unique_sources
    from .response_presentation import present, supported_leader, useful_questions, advice_sections, advice_policy
    from .final_assessment import finish
    from . import trauma_safety
    from . import general_questions
except ImportError:
    import assessment_context
    import dizziness_safety
    import red_flags
    import unrecognized
    import followup_answers
    import glucose_context
    from abdominal_safety import assessment as abdominal_assessment, SOURCES as ABDOMINAL_SOURCES, LOCATION_REPLIES, unresolved_report as unresolved_abdominal_report, clarify_report as clarify_abdominal_report
    from health_scope import route, educational, record, REFUSAL, OFF_TOPIC, CLOSING_REPLY, UNRECOGNIZED_COMPLAINT
    from medicines import answer as drug_answer, emergency_reason as drug_emergency_reason, personal_context_information
    from assessment_policy import cautious_result, insufficient_evidence
    from mapping_102 import NHS_KEYS, knowledge_candidates, CLARIFICATIONS
    from turkish_nlp import extract, fold, polarity, duration_answers, duration_question
    from labels import LABELS, AMBIGUOUS
    from web_safety import emergency as expanded_emergency
    from exposure_safety import clarify as exposure_clarification
    from condition_catalog import description as catalog_description
    from health_recommendations import recommend
    from medical_information import description, guidance, intent, source
    from source_links import unique_sources
    from response_presentation import present, supported_leader, useful_questions, advice_sections, advice_policy
    from final_assessment import finish
    import trauma_safety
    import general_questions

GENERIC_CARE = 'Bu yakınmalar için önerebileceğim doğrulanmış bir evde bakım bilgisi bulunmuyor.'

# abdominal_safety.parse() reads a bare "çok şiddetli", "hafif" or "orta şiddette" as abdominal
# severity, so that a short reply to the abdominal severity question works. That reading is kept
# only when the abdomen is part of this conversation; a reply about another complaint (e.g. a
# headache) must not become severe abdominal pain. Abdominal rules and thresholds are unchanged.
ABDOMINAL_WORDS = re.compile(r'\b(?:karnim\w*|karin|midem\w*|mide)\b')
ABDOMINAL_FACTS = ('abdominal_pain','abdominal_cramps','stomach_pain','sharp_abdominal_pain',
                   'lower_abdominal_pain','upper_abdominal_pain')  # as in abdominal_safety.assessment()
ABDOMINAL_TRIAGE = ('right_lower_abdominal_pain','abdominal_pain_reported')
SEVERITY_CLARIFICATION = ('Hangi yakınmanızın şiddetini belirtiyorsunuz? Yakınmanızı ve şiddetini birlikte '
                          'yazabilirsiniz; örneğin “başım çok ağrıyor”. Ağrınız aniden başladıysa, çok şiddetliyse '
                          "veya bayılma, nefes darlığı gibi ciddi belirtiler eşlik ediyorsa 112'yi arayın.")


def _abdomen_in_conversation(chat,text,parsed,active_answer):
    facts=dict(chat['facts'],**parsed['facts'])
    triage=dict(chat['triage'],**parsed['triage'])
    return bool(ABDOMINAL_WORDS.search(fold(text))
                or any(facts.get(t)=='var' for t in ABDOMINAL_FACTS)
                or any(triage.get(t)=='var' for t in ABDOMINAL_TRIAGE)
                or (active_answer and (active_answer['key'] or '').startswith('abdominal_')))


def _without_generic_care(message):
    """Remove only the 'no verified home care' section (it stands alone when care is empty)."""
    line = '• '+GENERIC_CARE
    block = 'Size Önerilerim\n'+line
    message['sections'] = [s for s in message.get('sections',[]) if s.get('text') != line]
    message['text'] = '\n\n'.join(p for p in message.get('text','').split('\n\n') if p != block)
    return message


WELCOME = ('Merhaba, ben MediSense. Nasıl hissettiğinizi kendi cümlelerinizle anlatabilirsiniz. '
           'Belirtilerinizi birlikte netleştirip olası durumları değerlendirebiliriz. '
           'Bu görüşme kesin tanı koymaz. Bugün sizi ne rahatsız ediyor?')


def new_conversation():
    return {'messages':[{'role':'assistant','text':WELCOME,'status':'welcome','candidates':[],'questions':[]}],
            'facts':{},'evidence':{},'asked':[], 'pending':None, 'pending_safety':False,
            'last_result':None,'open_prompt_sent':False,'clarified_inputs':[],'durations':[],
            'last_signature':None,'last_candidates':[],'definition_prompt_for':None,'triage':{},'context':{},
            'drug_context':{},'drug_emergency':False,'safety_questions':[],
            'followup_count':0,'assessment_finished':False,'mapping_questions_asked':[]}


def snapshot(chat):
    active=followup_answers.active(chat)
    return {'messages':chat['messages'],
            'observations':[{'id':k,'label':LABELS.get(k,k),'value':v} for k,v in sorted(chat['facts'].items())],
            'active_question':chat['pending'], 'status':chat['messages'][-1].get('status','welcome'),
            'followup_count':chat.get('followup_count',0),'max_followup_questions':5,
            'assessment_finished':chat.get('assessment_finished',False),
            'assessment_complete':bool(chat.get('finalized',False) and not active),
            'active_question_type':active['type'] if active else None,
            'active_question_details':active}


def respond(chat,text,engine,safety_tokens=()):
    return followup_answers.remember(chat,_respond(chat,text,engine,safety_tokens))


def _respond(chat,text,engine,safety_tokens=()):
    symptom_drug_answer=None
    safety_tokens=set(safety_tokens)|{'acute_airway_swelling','retention_of_urine'}
    active_answer=followup_answers.active(chat)
    parsed=extract(text,chat['pending'] if not active_answer or active_answer['type']=='binary' else None)
    # 2026-12-09: the reply to "anlayamadım, biraz açar mısınız" keeps the body area of the unclear
    # message ("dizimde garip bir his var" -> "ağrıyor ve şişti" = knee pain and swelling).
    scan_text=text
    carried_text=chat.pop('clarify_context',None)
    if carried_text and not parsed['facts'] and not parsed['triage']:
        scan_text=carried_text+' '+text  # red flags read the area and the reply as one sentence
        for joined in (carried_text+', '+text,scan_text):
            combined=extract(joined)
            if combined['facts'] or combined['triage']:
                parsed=combined
                break
    bare_severity=False  # a severity word only, with no abdomen in this conversation
    if not _abdomen_in_conversation(chat,text,parsed,active_answer):
        bare_severity=('severe_abdominal_pain' in parsed['triage'] or 'abdominal_severity' in parsed['context'])
        parsed['triage'].pop('severe_abdominal_pain',None)
        parsed['context'].pop('abdominal_severity',None)
    # Independent red-flag layer on the raw text: it does not depend on extract() finding a token.
    flags=red_flags.scan(scan_text,dict(chat['facts'],**parsed['facts']),chat['triage'])

    def crisis_reply(new_report):
        # Suicidal thoughts: a warm crisis reply with 112; no disease questions or candidates afterwards.
        first=not chat.get('crisis_mode')
        chat['crisis_mode']=True
        chat['pending']=None;chat['pending_safety']=False
        chat.pop('active_followup',None)
        message=record(chat,text,'emergency',red_flags.CRISIS_TEXT if first or new_report else red_flags.CRISIS_FOLLOWUP,
                       [red_flags.SUICIDE_SOURCE])
        message.update(crisis=True,assessment_complete=False,clinical_probability=False)
        return message

    if flags['crisis'] or (chat.get('crisis_mode') and not flags['emergency']):
        return crisis_reply(flags['crisis'])
    if flags['stiff_neck_alone']:
        parsed['triage']['stiff_neck_reported']='var'  # asks the grouped fever question
    # Grouped safety questions from the raw text (2026-12-08): unsided numbness, saddle numbness, DVT.
    for reported in flags['questions']:
        parsed['triage'][reported]='var'
    # At most one clarification per question: a second unclear reply is recorded as unknown.
    was_unclear=followup_answers.unclear(parsed)
    give_up=was_unclear and followup_answers.retry_exhausted(chat,active_answer)
    answer=(followup_answers.process(text,parsed,active_answer,give_up=give_up) if not OFF_TOPIC.search(fold(text)) else
            dict(handled=False,needs_clarification=False,clarification=None))
    followup_answers.track(chat,active_answer,answer,was_unclear)
    # Injury pain severity also accepts natural replies ("çok şiddetli ağrıyor").
    if active_answer and active_answer['key']=='trauma_pain_severity' and not answer['handled']:
        level=trauma_safety.severity_reply(fold(text))
        if level:
            parsed['context']['trauma_pain_severity']=level
            answer=dict(handled=True,needs_clarification=False,clarification=None)
    # A correction ("düşmedim") closes the injury flow: its open question is obsolete.
    if active_answer and (active_answer['key'] or '').startswith('trauma_'):
        merged_facts=dict(chat['facts'],**parsed['facts'])
        merged_context=dict(chat['context'],**parsed['context'])
        if (not trauma_safety.active(merged_facts,merged_context)
                and not trauma_safety.site_unclear(merged_facts,merged_context)):
            chat.pop('active_followup',None)
            if active_answer['question'].get('safety'):chat['pending_safety']=False
            active_answer=None
            answer=dict(handled=False,needs_clarification=False,clarification=None)
    pending_text=next((q.get('text','') for q in chat['messages'][-1].get('questions',[])
                       if q.get('id')==chat['pending']),'')
    glucose_context.capture(fold(text),parsed,chat['pending'],polarity,pending_text)
    if dizziness_safety.capture(parsed,chat['pending'],fold(text)):  # grouped answer -> triage, never a model fact
        answer=dict(handled=True,needs_clarification=False,clarification=None)  # a sign named instead of "evet"
        chat.pop('clarification_retry',None)
    if dizziness_safety.crisis(parsed['triage']):
        # "Evet" to the gentle self-harm question after low mood: the same crisis flow.
        chat['triage'][dizziness_safety.MOOD_KEY]='var'
        return crisis_reply(True)
    location_prompts={CLARIFICATIONS[key] for key in ('abdominal_pain','stomach_pain','belly_pain')}
    previous_questions=chat['messages'][-1].get('questions',[]) if chat['messages'] else []
    location_reply=fold(text).strip(' .!?')
    location_names={'altta':'alt bölgesinde','ustte':'üst bölgesinde',
                    'sagda':'sağ tarafında','solda':'sol tarafında',
                    'sag altta':'sağ alt tarafında','sol altta':'sol alt tarafında',
                    'sag ustte':'sağ üst tarafında','sol ustte':'sol üst tarafında',
                    'gobek cevresinde':'göbek çevresinde'}
    location_descriptions={'alt':'alt bölgesinde','ust':'üst bölgesinde','sag':'sağ tarafında',
                          'sol':'sol tarafında','sag alt':'sağ alt tarafında','sol alt':'sol alt tarafında',
                          'sag ust':'sağ üst tarafında','sol ust':'sol üst tarafında','gobek cevresi':'göbek çevresinde'}
    location_names.update({reply:location_descriptions[site] for reply,site in LOCATION_REPLIES.items()})
    awaiting_location=(not chat['pending_safety'] and any(
        q.get('context_key')=='abdominal_pain_location' or q.get('text') in location_prompts
        for q in previous_questions))
    location_answer=(location_reply in location_names and not parsed['facts']
                     and awaiting_location)
    previous_context_question=next((q for q in previous_questions if q.get('context_key') in
        ('abdominal_severity','abdominal_onset','abdominal_red_flags')),None)
    # Existing red flags retain priority even when the next message changes topic.
    active = {k for k,v in chat['facts'].items() if v=='var'}
    active.difference_update(k for k,v in parsed['facts'].items() if v!='var')
    active.update(k for k,v in parsed['facts'].items() if v=='var')
    # New model feature names must retain red-flag priority, including after stop.
    if active & {'sharp_chest_pain','burning_chest_pain','chest_tightness'}:
        active.add('chest_pain')
    # 2026-12-09: chest burning read as heartburn (reflux context) still counts as chest pain for the
    # red-flag combinations (sweating, breathlessness, ...) reported later in the chat.
    if dict(chat['context'],**parsed['context']).get('chest_burning')=='var':
        active.add('chest_pain')
    if 'difficulty_breathing' in active:
        active.add('breathlessness')
    # Triage-only stroke reports must bypass scope rejection and model ranking.
    active_triage=dict(chat['triage'],**parsed['triage'])
    abdomen=abdominal_assessment(dict(chat['facts'],**parsed['facts']),active_triage,
                                dict(chat['context'],**parsed['context']))
    abdominal_uncertain=unresolved_abdominal_report(dict(chat['context'],**parsed['context']))
    extra_emergency=expanded_emergency(active|{k for k,v in active_triage.items() if v=='var'})
    if glucose_context.urgent(dict(chat['facts'],**parsed['facts']),active_triage):
        extra_emergency=dict(status='emergency',candidates=[],questions=[],sources=[glucose_context.SOURCE],
            message='Bilinç değişikliği, bayılma ya da ciddi kötüleşme acil değerlendirme gerektirir. '
                    '112’yi arayın; sohbetin sonucunu beklemeyin. Bu bir tanı değildir. '
                    'Bilinci bozuk veya güvenle yutamayan kişiye ağızdan yiyecek, içecek ya da ilaç vermeyin.')
    # A positive answer to the dizziness red-flag question joins the same emergency
    # mechanism; existing emergencies keep their own wording and priority.
    if dizziness_safety.urgent(active_triage) and not extra_emergency:
        extra_emergency=dizziness_safety.emergency_result(active_triage)
    if abdomen and abdomen[0]=='emergency':
        extra_emergency=dict(status='emergency',message=abdomen[1],sources=ABDOMINAL_SOURCES,
                             candidates=[],questions=[])
    # Ankle/foot injury red flags join the same emergency mechanism; existing
    # emergencies (stroke, chest, airway, abdomen, glucose) keep priority.
    trauma_safety.merge(chat['context'],parsed['context'])
    trauma=trauma_safety.assessment(dict(chat['facts'],**parsed['facts']),dict(chat['context'],**parsed['context']))
    if trauma and trauma[0]=='emergency' and not extra_emergency:
        extra_emergency=dict(status='emergency',message=trauma[1],sources=trauma[2],candidates=[],questions=[])
    # Raw-text red flags (also when extraction found no token) join the same mechanism.
    if flags['emergency'] and not extra_emergency:
        extra_emergency=red_flags.emergency_result(flags['emergency'])
    # Same-day findings (grouped diarrhoea/vomiting answer, blood in stool): shown once per finding.
    today=(['gi_red_flags'] if dizziness_safety.urgent_today(active_triage) else [])+flags['urgent_today']
    today_urgent=bool(today) and not all(f in chat.get('urgent_today_shown',[]) for f in today)
    # Urgent advice is shown once per new set of findings; later messages are
    # evaluated normally (emergency checks above still run every turn).
    trauma_urgent=bool(trauma and trauma[0]=='urgent_assessment'
                       and chat.get('trauma_urgent_shown')!=list(trauma[3]))
    emergency = bool(extra_emergency) or bool(active & set(safety_tokens)) or (
        'chest_pain' in active and bool(active & {'sweating','nausea','dizziness','breathlessness','shortness_of_breath'}))
    emergency = emergency or parsed['triage'].get('unable_to_swallow',chat['triage'].get('unable_to_swallow'))=='var'
    emergency = emergency or ('palpitations' in active and bool(active & {
        'palpitation_red_flags','chest_pain','shortness_of_breath','breathlessness'}))
    drug_emergency=drug_emergency_reason(text,chat)
    if drug_emergency:
        chat['finalized']=False
        chat['drug_emergency']=True
        chat['pending']=None
        chat['pending_safety']=False
        return record(chat,text,'emergency',drug_emergency+
            ' acil değerlendirme gerektirebilir. 112’yi arayın; belirti gelişmesini veya sohbetin sonucunu beklemeyin. '
            'İlaç kutusunu ve ne zaman, ne kadar alındığı bilgisini sağlık ekibine iletin.')
    exposure=exposure_clarification(chat,text,parsed)
    if exposure and not emergency:
        # Keep new explicit symptoms while safety prevents routine completion.
        chat['facts'].update(parsed['facts'])
        chat['triage'].update(parsed['triage'])
        chat['context'].update(parsed['context'])
        chat['pending']='chemical_exposure' if exposure['question'] else None
        chat['pending_safety']=bool(exposure['question'])
        chat['finalized']=False
        message=record(chat,text,exposure['status'],exposure['text'],exposure['sources'])
        message['safety_pending']=bool(exposure['question'])
        if exposure['question']:
            message['questions']=[{'id':'chemical_exposure','text':exposure['question']}]
        return message
    if not emergency and not abdominal_uncertain and not (abdomen and abdomen[0]=='urgent_assessment') and not trauma_urgent and not today_urgent:
        if not OFF_TOPIC.search(fold(text)):
            glucose_updates={k:v for k,v in parsed['context'].items()
                             if k in glucose_context.QUESTIONS or k=='hypo_diabetes_question_version'}
            if glucose_updates:
                chat['context'].update(glucose_updates)
                chat['finalized']=False
            drug=drug_answer(text,chat)
            drug_question=bool(re.search(r'\?|\bm[iu](?:dir|yim|sin|yiz)?\b|\b(?:kac|ne|nasil|hangi|neden)\b',fold(text)))
            if drug and (parsed['facts'] or parsed['triage']) and (
                    drug['status']=='drug_personal_advice' or
                    (drug['status'] in ('drug_unknown','drug_information') and not drug_question)):
                # Evaluate explicitly reported symptoms through the normal safety
                # and recommendation flow instead of discarding them on return: personal advice,
                # and a symptom report (not a question) about an unknown or known product ("yeni başladığım ilaçtan sonra
                # karnım kramp yapıyor"). Drug questions ("Majezik bulantı yapar mı?") keep the
                # drug path. The drug text is kept in front of the assessment.
                symptom_drug_answer=dict(drug)
                if drug['status']=='drug_personal_advice':
                    purpose,purpose_sources=personal_context_information(chat)
                    if purpose:symptom_drug_answer['text']=purpose+'\n\n'+drug['text']
                    symptom_drug_answer['sources']=unique_sources(drug['sources']+purpose_sources)
            elif drug:
                unresolved_safety=(chat['pending_safety'] or
                    (chat['last_result'] or {}).get('status')=='safety_clarification')
                safety_question=None 
                if unresolved_safety:
                    drug['text']+='\n\nÖnceki güvenlik sorusu henüz netleşmedi. Ciddi veya ani bulgular varsa 112’yi arayın.'
                    available=chat.get('safety_questions',[])
                    token=chat['pending']
                    q=next((q for q in available if q.get('symptom')==token),None)
                    if not token:
                        q=next((q for q in available if chat['facts'].get(q.get('symptom')) in (None,'bilmiyorum')
                                and chat['triage'].get(q.get('symptom')) in (None,'bilmiyorum')),None)
                        token=q.get('symptom') if q else None
                    if token:
                        safety_question={'id':token,'text':q['text'] if q else LABELS.get(token,'Bu acil bulgu')+' var mı?'}
                        chat['pending']=token
                        chat['pending_safety']=True
                        drug['text']+='\n\n'+safety_question['text']
                message=record(chat,text,drug['status'],drug['text'],drug['sources'])
                message['medicines']=drug['medicines']
                message['csv_records']=drug.get('csv_records',[])
                message['safety_pending']=unresolved_safety
                if safety_question:message['questions']=[safety_question]
                return glucose_context.protect(message,chat)
        command=fold(text).strip(' .!?')
        if command in {'bitir','bitirelim','degerlendirmeyi bitir','dur','yeter','devam etmek istemiyorum'}:
            chat['assessment_finished']=True
            if chat['pending_safety'] and chat['pending'] in dizziness_safety.KEYS:
                # "bitir" never blocks a grouped red-flag question: it counts as "bilmiyorum", so
                # the result follows with urgency at least "today" and the 112 note repeated.
                key=chat['pending']
                chat['triage'][key]='bilmiyorum'
                if key==dizziness_safety.KEY:chat['triage'].setdefault('hypo_red_flags','bilmiyorum')
                chat['pending_safety']=False
                chat.pop('active_followup',None)
            if not chat['pending_safety']:
                chat['pending']=None
            message=record(chat,text,'assessment_finished',
                'Değerlendirmeyi burada bitirdim. Bu görüşme kesin tanı koymaz; yakınmalarınız sürüyor veya kötüleşiyorsa sağlık uzmanına başvurun. Devam etmek isterseniz “devam” yazabilirsiniz.')
            if chat['pending_safety']:
                message['safety_pending']=True
                message['text']+=' Güvenlik sorusu henüz yanıtlanmadı; ciddi veya ani bulgularda 112’yi arayın.'
            else:
                message=finish(chat,chat.get('last_assessment',{}),chat.get('last_recommendations',{}),reason='early_stop')
                chat['messages'][-1]=message
            return message
        if command in {'devam','devam edelim','degerlendirmeye devam'}:
            chat['assessment_finished']=False
            chat['finalized']=False
            return record(chat,text,'assessment_resumed','Değerlendirmeye devam edebiliriz. Yeni yakınmanızı veya önceki belirti yanıtınızın düzeltmesini yazın.')
        if chat.get('assessment_finished') and not chat['pending_safety'] and parsed['facts']:
            return record(chat,text,'assessment_finished','Değerlendirme bitirilmiş durumda. Yeniden değerlendirmek için “devam” yazabilirsiniz.')
        destination, diseases = (None,[]) if (answer['handled'] or location_answer or
            any(k in parsed['context'] for k in glucose_context.QUESTIONS) or
            (previous_context_question and parsed['context']) or
            (any(chat['facts'].get(t)=='var' for t in ('abdominal_pain','abdominal_cramps'))
             and parsed['context'].get('abdominal_pain_location')) or
            parsed['context'].get('chemical_exposure_denied')) else route(text,parsed,chat)
        if destination=='out_of_scope' and bare_severity and not OFF_TOPIC.search(fold(text)):
            # A bare severity word in an empty chat is a health reply, not an off-topic one.
            return record(chat,text,'clarification',SEVERITY_CLARIFICATION)
        if (active_answer and answer['needs_clarification'] and not parsed['facts']
                and not parsed['triage'] and not parsed['context'] and not OFF_TOPIC.search(fold(text))):
            message=record(chat,text,'clarification',answer['clarification'])
            message['questions']=[dict(active_answer['question'])]
            message['assessment_complete']=False
            chat['finalized']=False
            return message
        if destination=='out_of_scope':
            return record(chat,text,destination,REFUSAL)
        if destination=='information':
            answer, refs = educational(diseases)
            return record(chat,text,destination,answer,refs)
        if destination in ('clarification','unrecognized_complaint'):
            # 2026-12-09: a symptom-like message that no pattern recognised: "anlayamadım, biraz açar
            # mısınız" with questions about the body area it names (general_questions.clarify_text).
            clarify,question=general_questions.clarify_text(fold(text))
            message=record(chat,text,'clarification',clarify)
            message['questions']=[{'id':None,'text':question,'answer_type':'text'}]
            chat['clarify_context']=text
            return message
        if destination=='followup_clarification':
            return record(chat,text,'clarification',
                'Yanıtınızdaki açıklamayı son sorumla güvenle eşleştiremedim. '+
                'Son soruya “evet”, “hayır” veya “emin değilim” diyebilir; yeni belirtinizi ayrıca anlatabilirsiniz. '+
                'Önceki belirtilerinizi koruyorum.')
        if destination=='context_clarification':
            return record(chat,text,'clarification',
                'Bu bilgiyi hangi yakınmanızla ilişkilendireceğimi anlayamadım. '
                'Örneğin “boğaz ağrım orta şiddette” veya “öksürüğüm dün başladı” şeklinde yazabilirsiniz. '
                'Önceki belirtilerinizi koruyorum.')
        if destination=='trauma_guidance':
            # An injury report that could not be parsed: safe routing, never the generic fallback.
            return record(chat,text,'clarification',trauma_safety.fallback(),trauma_safety.SOURCES)
        if destination=='health_information':
            return record(chat,text,destination,
                'Bu bir sağlık konusu. Bu soru için doğrulanmış bir açıklama veya önerim bulunmuyor. '
                'İlgili hastalığın adını veya şu anda yaşadığınız belirtileri yazabilirsiniz. Kişisel değerlendirme için sağlık uzmanına danışın.')
        if destination=='greeting':
            return record(chat,text,destination,'Merhaba. Sağlıkla ilgili sorunuzu veya yaşadığınız belirtileri anlatabilirsiniz.')
        if destination=='closing':
            # "Başka bir şey yok": the completed result stands; nothing is re-evaluated or repeated.
            status=(chat.get('last_result') or {}).get('status') or 'possible_conditions'
            # Not a new assessment: no assessment_complete/completion_reason here, so the UI keeps
            # reading the previous final message (e.g. "bilgi yetersiz"); chat['finalized'] stays True.
            message=record(chat,text,status,CLOSING_REPLY)
            message.update(followup_count=chat.get('followup_count',0),max_followup_questions=5)
            return message
    changes=[]
    for token,value in parsed['facts'].items():
        previous=chat['facts'].get(token)
        chat['facts'][token]=value
        chat['evidence'][token]={'text':text,'turn':len(chat['messages'])}
        if token==chat['pending']:
            chat['evidence'][token]['answer']=True  # confirmed in reply to a question, not self-reported
        if previous!=value:
            changes.append((token,value,previous))
    chat['durations']=list(dict.fromkeys(chat['durations']+parsed['durations']))
    # A stated duration answers the catalog's duration anchors (2026-12-09, general rule in
    # turkish_nlp.duration_answers): "3 aydır burnum tıkalı" -> sinus complaints longer than three
    # months; "1 haftadır öksürüyorum" -> not long-standing, so it is never asked. Only for a reported
    # complaint of that group, never over an explicit answer, and never as a new symptom.
    derived=set()
    for anchor,value in duration_answers(chat['facts'],chat['durations'],reported={
            t for t,e in chat['evidence'].items() if not e.get('answer') and not e.get('derived_from')}).items():
        chat['facts'][anchor]=value
        chat['evidence'][anchor]={'text':text,'turn':len(chat['messages']),'derived_from':'duration'}
        changes.append((anchor,value,None))
        derived.add(anchor)
    chat['triage'].update(parsed.get('triage',{}))
    if 'followup_explanations' in parsed['context']:
        parsed['context']['followup_explanations']=chat['context'].get('followup_explanations',[])+parsed['context']['followup_explanations']
    chat['context'].update(parsed.get('context',{}))
    # Round 5b: a stated "erkeğim" answers the catalog's prostate-anatomy anchor; never asked again.
    if chat['context'].get('sex')=='male' and 'prostate_context' not in chat['facts']:
        chat['facts']['prostate_context']='var'
        chat['evidence']['prostate_context']={'text':text,'turn':len(chat['messages']),'derived_from':'sex'}
    if active_answer and active_answer['question'].get('safety') and answer['handled']:
        chat['pending_safety']=False
    # Close only the answered open "other complaints" prompt; other prompts unchanged.
    if active_answer and active_answer['question'].get('open_prompt') and answer['handled']:
        chat.pop('active_followup',None)
    if (chat['pending'] in parsed['facts'] or chat['pending'] in parsed.get('triage',{})
            or chat['pending'] in parsed.get('context',{})):
        chat['pending']=None
        chat['pending_safety']=False
    positive=sorted(k for k,v in chat['facts'].items() if v=='var')
    negative=sorted(k for k,v in chat['facts'].items() if v=='yok')
    uncertain=sorted(k for k,v in chat['facts'].items() if v=='bilmiyorum')
    if changes or parsed['context'] or parsed['triage']:
        chat['finalized']=False
    if today_urgent and not emergency:
        chat['pending']=None;chat['pending_safety']=False;chat['finalized']=False
        chat.pop('active_followup',None)
        chat['urgent_today_shown']=sorted(set(chat.get('urgent_today_shown',[]))|set(today))
        if 'gi_red_flags' in today:
            text_out,refs_out=dizziness_safety.urgent_today_message()
        else:
            finding='dışkıda kan' if 'blood_in_stool' in today else 'siyah veya koyu renkli dışkı'
            text_out,refs_out=red_flags.urgent_today_text(finding),[red_flags.BOTTOM_BLEEDING_SOURCE]
        message=record(chat,text,'urgent_assessment',text_out,refs_out)
        message.update(assessment_complete=False,clinical_probability=False,urgency='today',
                       followup_count=chat.get('followup_count',0),max_followup_questions=5)
        return message
    if abdomen and abdomen[0]=='urgent_assessment' and not emergency:
        chat['pending']=None;chat['pending_safety']=False;chat['finalized']=False
        message=record(chat,text,'urgent_assessment',abdomen[1],ABDOMINAL_SOURCES)
        message.update(assessment_complete=False,clinical_probability=False,
                       followup_count=chat.get('followup_count',0),max_followup_questions=5)
        return message
    if trauma_urgent and not emergency and not (abdomen and abdomen[0]=='urgent_assessment'):
        chat['pending']=None;chat['pending_safety']=False;chat['finalized']=False
        chat['trauma_urgent_shown']=list(trauma[3])
        message=record(chat,text,'urgent_assessment',trauma[1],trauma[2])
        # Not yet asked: keep the grouped safety question after the advice.
        safety=trauma_safety.next_question(chat['facts'],chat['context'],urgent_shown=True)
        if safety and safety.get('safety'):
            message['questions']=[safety]
            message['text']+='\n\n'+safety['text']
            message['safety_pending']=True
            chat['pending_safety']=True
        message.update(assessment_complete=False,clinical_probability=False,
                       followup_count=chat.get('followup_count',0),max_followup_questions=5)
        return message
    if abdominal_uncertain and not emergency:
        status,safety_text,question=clarify_abdominal_report(chat)
        chat['pending']=None
        chat['pending_safety']=bool(question)
        chat['finalized']=False
        message=record(chat,text,status,safety_text,ABDOMINAL_SOURCES)
        message.update(assessment_complete=False,is_diagnosis=False,clinical_probability=False,
                       safety_pending=bool(question),followup_count=chat.get('followup_count',0),max_followup_questions=5)
        if question:
            message['questions']=[question]
            message['text']+='\n\n'+question['text']
        return message
    # Never pass the transcript, duration text or guessed symptoms into the model.
    if emergency:
        raw={'status':'emergency','candidates':[],'questions':[],
             'message':'Acil değerlendirme gerektirebilecek bulgular var; 112’yi arayın ve sohbetin sonucunu beklemeyin. Bu bir hastalık tanısı değildir.'}
        if extra_emergency:raw=extra_emergency
    else:
        raw=engine(positive,negative=negative,uncertain=uncertain,model_name='logistic_regression')
    glucose_question=glucose_context.next_question(chat['facts'],chat['context'],chat['triage'])
    glucose_risk=glucose_context.unresolved_risk(chat['facts'],chat['context'])
    if not glucose_question and chat['pending'] in glucose_context.QUESTIONS:
        chat['pending']=None
        chat['pending_safety']=False
    if glucose_question=='hypo_red_flags' and raw['status'] not in ('emergency','safety_clarification'):
        raw=dict(raw,status='safety_clarification',candidates=[],questions=[dict(
            symptom=glucose_question,text=glucose_context.QUESTIONS[glucose_question],sources=[glucose_context.SOURCE])])
    elif (glucose_question or glucose_risk) and raw['status'] not in ('emergency','safety_clarification'):
        raw=dict(raw,assessment_incomplete=True)
    breathing_tokens={'breathlessness','shortness_of_breath','difficulty_breathing','severe_difficulty_breathing'}
    uncertain_safety=set(uncertain)&(set(safety_tokens)|breathing_tokens)
    if uncertain_safety and raw['status']!='emergency':
        safety_questions=raw.get('questions',[]) if raw['status']=='safety_clarification' else []
        by_token={q['symptom']:q for q in safety_questions if q.get('symptom')}
        for token in sorted(uncertain_safety):
            by_token.setdefault(token,{'symptom':token,'text':LABELS[token]+' var mı?'})
        raw=dict(raw,status='safety_clarification',candidates=[],questions=list(by_token.values()))
    swallow_unclear=(chat['facts'].get('difficulty_swallowing') in ('var','bilmiyorum')
                     and chat['triage'].get('unable_to_swallow')!='yok') or chat['triage'].get('unable_to_swallow')=='bilmiyorum'
    if swallow_unclear and raw['status']!='emergency':
        previous=raw.get('questions',[]) if raw['status']=='safety_clarification' else []
        raw=dict(raw,status='safety_clarification',candidates=[],questions=[{
            'symptom':'unable_to_swallow','text':'Sıvıları veya tükürüğünüzü yutamayacak durumda mısınız?'}]+previous)
    raw=cautious_result(raw,positive)
    raw=assessment_context.apply(raw,chat['context'],chat['triage'],chat['facts'])
    if chat.get('assessment_finished') and raw['status'] not in ('emergency','safety_clarification'):
        raw=dict(raw,status='assessment_finished',candidates=[],questions=[])
    if raw.get('assessment_deferred'):
        chat['last_candidates']=[]
        chat['pending']=None
    status=raw['status']
    abdominal_question=None
    chat['safety_questions']=raw.get('questions',[]) if status=='safety_clarification' else []
    current=raw.get('candidates',[])[:3] if status=='possible_conditions' else []
    info_intent,named=intent(text,current or chat['last_candidates'])
    # Abdominal cramps get the same location/severity/onset/red-flag safety questions as
    # abdominal pain. Safety questions only: the cramp is never sent to the model as pain.
    if (any(chat['facts'].get(t)=='var' for t in ('abdominal_pain','abdominal_cramps')) and not info_intent
            and status not in ('emergency','safety_clarification','assessment_finished')):
        specific=any(chat['facts'].get(t)=='var' for t in ('lower_abdominal_pain','upper_abdominal_pain',
                     'left_lower_abdominal_pain','right_upper_abdominal_pain'))
        if not specific and not chat['context'].get('abdominal_pain_location'):
            abdominal_question=dict(id=None,text=CLARIFICATIONS['abdominal_pain'],
                                   context_key='abdominal_pain_location')
        elif not chat['context'].get('abdominal_severity') and 'severe_abdominal_pain' not in chat['triage']:
            abdominal_question=dict(id=None,text='Karın ağrınız hafif mi, orta şiddette mi, yoksa çok şiddetli mi?',
                                   context_key='abdominal_severity')
        elif (not chat['context'].get('abdominal_onset') and not chat['context'].get('abdominal_onset_time')
              and not chat['durations']):
            abdominal_question=dict(id=None,text='Karın ağrısı ne zaman ve nasıl başladı: aniden mi, yavaş yavaş mı?',
                                   context_key='abdominal_onset')
        elif not chat['context'].get('abdominal_red_flags'):
            abdominal_question=dict(id=None,text='Karın ağrısına bayılma, kanlı kusma veya nefes alma güçlüğü eşlik ediyor mu?',
                                   context_key='abdominal_red_flags',safety=True)
            if chat['context'].get('abdominal_onset')=='sudden':
                abdominal_question['text']='Ani başlangıcı da dikkate alarak netleştirelim: '+abdominal_question['text']
        if abdominal_question:
            if abdominal_question['context_key']=='abdominal_severity':
                abdominal_question['answer_type']='text'
            raw=dict(raw,assessment_incomplete=True)
    # Ankle/foot injury questions, safety first; context kept in chat['context'].
    trauma_active=trauma_safety.active(chat['facts'],chat['context'])
    trauma_question=None
    trauma_texts=[]  # kept if the final assessment rebuilds the message text
    if (not abdominal_question and not info_intent
            and status not in ('emergency','safety_clarification','assessment_finished')):
        trauma_question=trauma_safety.next_question(chat['facts'],chat['context'],
                                                    urgent_shown=bool(chat.get('trauma_urgent_shown')))
        if trauma_question:
            raw=dict(raw,assessment_incomplete=True)
    signature=(status,tuple((c['disease'],tuple(c.get('matched_symptoms',[])),tuple(c.get('explicit_conflicts',[]))) for c in current))
    result_changed=signature!=chat.get('last_signature')
    refs=[]
    refs.extend(s for s in raw.get('sources',[]) if isinstance(s,dict) and 'id' in s)
    parts=[]
    candidate_paragraphs=[]
    if 'fluid_restriction' in parsed.get('context',{}):
        parts.append('Önerilerde sıvı kısıtlamanızı da dikkate aldım.')
    if location_answer:
        parts.append('Anladım, ağrı karnınızın '+location_names[location_reply]+'.')
    if parsed['context'].get('abdominal_onset')=='sudden':
        parts.append('Ağrının aniden başladığını not ettim; şiddeti ve eşlik eden belirtileri de dikkate alıyorum.')
    if parsed['context'].get('abdominal_onset_time'):
        parts.append('Başlangıç zamanı olarak “'+parsed['context']['abdominal_onset_time']+'” bilgisini not ettim.')
    if parsed.get('context',{}).get('headache_quality')=='throbbing':
        parts.append('Baş ağrınızın zonklayıcı olduğunu da not ettim.')
    if changes:
        if any(old is not None for _,_,old in changes): parts.append('Düzeltmenizi dikkate aldım.')
        for value,ending in [('var',' bildirdiniz.'),('yok',' olmadığını belirttiniz.'),
                ('bilmiyorum',' konusunda emin değilsiniz; bunları yok saymıyorum.')]:
            labels=[LABELS[k] for k,v,_ in changes if v==value and k not in ('prostate_context','food_exposure')
                    and not (k in derived and v=='yok')]
            if labels: parts.append(', '.join(labels)+ending)
    elif parsed['facts']:
        parts.append('Bu belirtiler zaten kayıtlı; önceki yanıtlarınızı koruyorum.')
    if parsed['durations']:
        parts.append('Yakınmalarınızın ne kadar sürdüğünü de not ettim.')
    recommendations={key:[] for key in ('care','avoid','doctor','warnings','sources')}
    recommendations['missing_care']=False
    sections=[]
    candidates=[]
    questions=[]
    repeated_question=False
    if status=='emergency':
        parts=[raw.get('message','Acil değerlendirme gerektirebilecek bulgular var. 112’yi arayın.')]
        if '112' not in parts[0]: parts.append('Türkiye’de 112’yi arayın; bu sohbetin sonucunu beklemeyin.')
        chat['pending']=None
        chat['pending_safety']=False
    else:
        if status=='safety_clarification':
            parts.append('Önce acil bir belirti olup olmadığını netleştirelim. Ciddi veya ani bulgular varsa 112’yi arayın.')
            if not chat['pending_safety']:
                chat['pending']=None
        elif raw.get('assessment_deferred'):
            parts.append('Bildirilen belirtiler birçok farklı nedenle görülebilir. '
                         'Bu bilgilerle hastalık adı ya da psikiyatrik tanı önermek için yeterli dayanak yok; daha fazla bilgi gerekiyor.')
        elif status=='assessment_finished':
            parts.append('Güvenlik yanıtınızı kaydettim. Değerlendirme bitirilmiş durumda; yeni bir hastalık listesi sunmuyorum.')
        elif raw.get('insufficient_evidence'):
            # Nonspecific observations only: no candidate names, also in this reply.
            if result_changed:
                parts.append('Bildirdiğiniz belirtiler tek başına birçok farklı nedenle görülebilir. '
                             'Bu bilgilerle hastalık adı önermeyeceğim; birkaç soruyla netleştirmeye çalışalım.')
        elif status=='possible_conditions' and (result_changed or (raw.get('ranking_policy') and not info_intent)):
            parts.append('Olası Hastalıklar\nAnlattığınız belirtiler şu durumlarla ilişkili olabilir. Bunlar kesin tanı değildir; sıralama tıbbi olasılık göstermez:')
            for item in current:
                matched=[LABELS.get(s,'Kaynakta tanımlı belirti') for s in item.get('matched_symptoms',[])]
                summary,sources=description(NHS_KEYS.get(item['disease'],item['disease']))
                if not summary:summary,sources=catalog_description(item['disease'])
                refs.extend(sources)
                refs.extend(item.get('sources',[]))
                name=item.get('display_name',item['disease'])
                detail=summary or 'Bu durum için doğrulanmış kısa açıklama henüz kayıtlı değil.'
                relation=' Bildirdiğiniz ilişkili belirtiler: '
                parts.append(name+': '+detail+
                    (relation+', '.join(matched)+'.' if matched else ' Bu değerlendirme kesin tanı değildir.'))
                candidate_paragraphs.append(parts[-1])
                candidates.append({'disease':item['disease'],'display_name':item.get('display_name',item['disease']),
                    'matched_symptoms':matched,
                    'compatibility_status':item.get('compatibility') if isinstance(item.get('compatibility'),str) else None,
                    'sources':item.get('sources',[]),
                    'explanation':summary or 'Bu değerlendirme tanı koymaz; doğrulanmış açıklama kayıtlı değil.'})
        elif status=='possible_conditions':
            if parsed['recall']:
                parts.append('Şu anki bilgilerle değerlendirme değişmedi. Önceki değerlendirme kesin tanı değildir.')
            elif not info_intent:
                parts.append('Şu anki bilgilerle değerlendirme değişmedi.')
        elif status=='low_compatibility':
            parts.append('Şu an anlattıklarınız bilinen profillerden biriyle yeterince örtüşmüyor. Bu, yakınmalarınızın önemsiz olduğu veya bir hastalığınız olmadığı anlamına gelmez.')
            if negative:
                parts.append('Yok dediğiniz bazı bulgular eşleşmeyi azaltmış olabilir; önceki olumlu ve belirsiz yanıtlarınız da korunuyor.')
            parts.append('Hastalık adı tahmin etmeyeceğim. Yakınmalar sürüyor ya da kötüleşiyorsa sağlık uzmanına başvurun.')
        elif status=='ambiguous':
            parts.append('Birden fazla profil birbirine benziyor; şu anda bunları güvenilir biçimde ayıramıyorum. Ek bir yakınma yardımcı olabilir.')
        elif raw.get('ranking_policy') and not current:
            parts.append('Anlattıklarınızla tek bir durumu güvenle öne çıkaramıyorum. Bu, bir hastalığı dışladığım anlamına gelmez.')
        elif not positive:
            parts.append('Henüz kendinizde olduğunu açıkça belirttiğiniz bir yakınma çıkaramadım. Bilmediğiniz bir belirtiyi yok saymıyorum.')
        else:
            parts.append('Elimizdeki bilgiyle olası durumları sıralamak için henüz yeterli dayanak yok. Tek bir belirtiden hastalık sonucu çıkarmayacağım.')

        definition_question=None
        if status!='safety_clarification' and info_intent=='definition':
            pool=current or chat['last_candidates']
            target=named or (pool[0]['disease'] if len(pool)==1 else None)
            if target:
                summary,sources=description(NHS_KEYS.get(target,target))
                if not summary:summary,sources=catalog_description(target)
                display=next(c.get('display_name',c['disease']) for c in pool if c['disease']==target)
                if summary:
                    parts.append(display+': '+summary+' Bu genel bilgi, sizde bu hastalık olduğunu göstermez.')
                    refs.extend(sources)
                else:
                    parts.append('Bu durum için doğrulanmış açıklama henüz kayıtlı değil.')
            else:
                context=tuple(c['disease'] for c in pool)
                if chat.get('definition_prompt_for')!=context:
                    definition_question='Az önce konuştuğumuz durumlardan hangisini açıklamamı istersiniz?' if pool else 'Hangi durum hakkında bilgi almak istediğinizi yazar mısınız?'
                    chat['definition_prompt_for']=context
                else:
                    parts.append('Açıklamamı istediğiniz durumun adını yazabilirsiniz; hangisini kastettiğinizi varsaymayacağım.')
        recommendations=recommend(chat['facts'],[] if raw.get('context_leader_blocked') else current,chat['context'],chat['triage'],status,
                                  focus=[k for k,v in parsed['facts'].items() if v=='var'],
                                  leader=None if raw.get('context_leader_blocked') else supported_leader(raw.get('candidate_audit',[])))
        if (status=='possible_conditions' and chat['facts'].get('headache')=='var'
                and chat['facts'].get('sensitivity_to_light')=='var'
                and chat['context'].get('headache_quality')=='throbbing'
                and ('sensitivity_to_light' in parsed['facts'] or 'headache_quality' in parsed.get('context',{}))
                and any(c['disease'].lower()=='migraine' for c in current)):
            parts.append('Zonklayıcı baş ağrısı ve ışığa hassasiyet migrenle uyumlu olabilir. Bu, kesin tanı değildir.')
            refs.append(source('migraine'))
        if (status=='possible_conditions' and trauma_active
                and any(c['disease']=='sprain or strain' for c in current)):
            parts.append(trauma_safety.candidate_note())
            trauma_texts.append(parts[-1])
        refs.extend(recommendations['sources'])
        if status!='safety_clarification':
            sections=advice_sections(recommendations)
            parts.extend(section['block'] for section in sections)
        known_answers=set(chat['facts'])|set(chat['triage'])
        # Previously asked questions are excluded from new question selection.
        question_pool=(raw.get('questions',[]) if status=='safety_clarification' else
                       useful_questions(raw,positive,negative,uncertain))
        # With the hypoglycaemia cluster and a source-supported hypoglycaemia
        # candidate, do not steer towards panic or vertigo. Glucose and safety
        # questions are added after this point and are not filtered.
        # A measured value that is not low lifts this filter: other causes are explored.
        if (status!='safety_clarification' and glucose_context.clustered(chat['facts'])
                and not glucose_context.not_low(chat['context'])
                and any(r.get('disease')=='hypoglycemia' and r.get('compatibility')=='supported'
                        for r in raw.get('candidate_audit',[]))):
            question_pool=[q for q in question_pool
                           if q.get('symptom') not in ('recurrent_panic_concern','vertigo',
                                                        'hearing_difficulty','ringing_in_ear')]
        if glucose_risk and not glucose_question and status!='safety_clarification':
            question_pool=[]
            chat['pending']=None
        if glucose_question and glucose_question!='hypo_red_flags' and status!='safety_clarification':
            question_pool=[dict(symptom=glucose_question,text=glucose_context.QUESTIONS[glucose_question],
                                sources=[glucose_context.SOURCE])]+question_pool
            if chat['pending'] not in glucose_context.QUESTIONS:
                chat['pending']=None
        # Round 5: no source-supported candidate and no catalog question left -> a few general
        # questions about the reported body area instead of finishing without asking anything.
        if (not question_pool and status not in ('safety_clarification','emergency') and not info_intent
                and not glucose_risk and not glucose_question
                and not any(r.get('compatibility')=='supported' for r in raw.get('candidate_audit',[]))):
            question_pool=general_questions.pick(chat['facts'],chat['triage'],chat['asked'])
        # Key questions (fever/breathlessness with a cough, ...) come first and are asked once.
        if status not in ('safety_clarification','emergency') and not info_intent and not glucose_risk and not glucose_question:
            question_pool=general_questions.key_questions(chat['facts'],chat['triage'],chat['asked'])+question_pool
            # Sex-specific candidate (prostate anatomy anchor) only, and only if not stated already.
            anatomy=general_questions.anatomy_question(raw.get('candidate_audit',[]),chat['facts'],chat['context'],chat['asked'])
            if anatomy:question_pool=[anatomy]+question_pool
        available=[q for q in question_pool if (q.get('symptom') in LABELS or q.get('symptom')=='unable_to_swallow'
                   or q.get('symptom') in glucose_context.QUESTIONS)
                   and q['symptom'] not in AMBIGUOUS
                   and (q['symptom'] not in known_answers or (
                       status=='safety_clarification' and q['symptom']=='hypo_red_flags'
                       and chat['triage'].get('hypo_red_flags')!='yok') or (
                       status=='safety_clarification' and q['symptom'] in breathing_tokens
                       and chat['facts'].get(q['symptom'])=='bilmiyorum'))
                   and (q['symptom'] not in chat['asked'] or q['symptom']=='hypo_red_flags')]
        pending_useful=any(q.get('symptom')==chat['pending'] for q in question_pool)
        # Completion needs an actual model assessment. Unmapped symptoms alone
        # (e.g. runny_nose) produce no audit/candidates and must not "complete".
        model_assessed=bool(raw.get('candidate_audit') or raw.get('candidates')
                            or raw.get('status')=='possible_conditions')
        # Reported dizziness: one grouped red-flag question, asked once, never counted in
        # the five follow-ups. The assessment cannot complete before it is answered.
        dizzy_question=(dizziness_safety.next_question(chat['facts'],chat['triage'])
                        if status not in ('emergency','safety_clarification','assessment_finished')
                        and not info_intent else None)
        enough_information=(status not in ('emergency','safety_clarification','assessment_finished')
            and not answer['needs_clarification'] and not abdominal_question and not trauma_question and not glucose_question and not chat['pending_safety'] and not dizzy_question and bool(positive) and model_assessed and (
                (supported_leader(raw.get('candidate_audit',[])) is not None
                 and not any(q.get('key') for q in available)) or
                (not available and not pending_useful)))
        # A low-reading episode ends with the re-check answer: the result screen follows at once.
        if ('hypo_glucose_recheck' in parsed['context'] and glucose_context.clustered(chat['facts'])
                and status not in ('emergency','safety_clarification','assessment_finished') and not info_intent):
            dizzy_question=None
            enough_information=True
        needs_clarification=not parsed['facts'] and not parsed.get('triage') and not parsed.get('context') and not parsed['recall'] and not parsed['greeting'] and not info_intent
        clarify_key=text.strip().casefold()
        # A yes/no mapping question must retain the one symptom it asks about.
        # Free-text location/quality clarifications still have no symptom target.
        mapping_targets={CLARIFICATIONS['runny_nose']:'blocked_nose'}
        mapping_question=next((q for q in raw.get('mapping_clarifications',[])
                               if q!=CLARIFICATIONS['trembling']
                               and q not in chat.get('mapping_questions_asked',[])
                               and (q not in location_prompts or (
                                   not chat['context'].get('abdominal_pain_location') and any(
                                       item.get('symptom') in {'upper_abdominal_pain','lower_abdominal_pain',
                                                              'left_lower_abdominal_pain','right_upper_abdominal_pain'}
                                       for item in available)))
                               and (q not in mapping_targets or
                                    (mapping_targets[q] not in known_answers
                                     and mapping_targets[q] not in chat['asked']))),None)
        if definition_question and status!='safety_clarification':
            questions=[{'id':None,'text':definition_question}]
            chat['pending']=None
        elif answer['needs_clarification'] and active_answer and not info_intent and status!='safety_clarification':
            questions=[dict(active_answer['question'])]
            repeated_question=True
            parts.append(answer['clarification'])
        elif dizzy_question and not chat['pending'] and not info_intent:
            # Grouped red-flag question on the first turn its group appears (dizziness, fever,
            # diarrhoea/vomiting), before any discriminating question; never counted in the five,
            # and the assessment cannot complete before it is answered.
            key=dizzy_question['id']
            questions=[{'id':key,'text':dizzy_question['text'],'safety':True}]
            refs.extend(dizzy_question['sources'])
            chat['pending']=key
            chat['pending_safety']=True
            if key not in chat['asked']:chat['asked'].append(key)
        elif abdominal_question and status!='safety_clarification' and (
                abdominal_question.get('safety') or chat.get('followup_count',0)<5 or any(q.get('context_key')==abdominal_question['context_key'] for q in previous_questions)):
            questions=[abdominal_question]
            repeated_question=any(q.get('context_key')==abdominal_question['context_key'] for q in previous_questions)
            chat['pending']=None
            chat['pending_safety']=bool(abdominal_question.get('safety'))
            if not repeated_question and not chat.get('abdominal_advice_presented'):
                parts.append('Karın ağrısının nedenini bu bilgilerle netleştiremiyorum. '
                         'Ağrı giderek artıyorsa gecikmeden tıbbi değerlendirme alın; '
                         'çok şiddetli ağrı, bayılma veya kanlı kusma varsa 112’yi arayın.')
                chat['abdominal_advice_presented']=True
            refs.extend(ABDOMINAL_SOURCES)
        elif trauma_question and status!='safety_clarification' and (
                trauma_question.get('safety') or chat.get('followup_count',0)<5 or any(
                    (q.get('context_key'),q.get('id'))==(trauma_question.get('context_key'),trauma_question.get('id'))
                    for q in previous_questions)):
            questions=[trauma_question]
            repeated_question=any((q.get('context_key'),q.get('id'))==(trauma_question.get('context_key'),trauma_question.get('id'))
                                  for q in previous_questions)
            token=trauma_question.get('id')
            chat['pending']=token
            chat['pending_safety']=bool(trauma_question.get('safety'))
            if token and token not in chat['asked']:chat['asked'].append(token)
            if trauma_active and not chat.get('trauma_intro_presented'):
                parts.append(trauma_safety.intro(chat['context']))
                chat['trauma_intro_presented']=True
            refs.extend(trauma_safety.SOURCES)
        elif enough_information and not info_intent:
            chat['pending']=None
            parts.append('Şimdilik başka sorum yok. Yeni bir belirti olursa veya bir yanıtınızı düzeltmek isterseniz yazabilirsiniz.')
        elif (awaiting_location and not location_answer and not info_intent
              and status!='safety_clarification' and not parsed['context'].get('abdominal_pain_location')):
            questions=[dict(q) for q in previous_questions
                       if q.get('context_key')=='abdominal_pain_location' or q.get('text') in location_prompts][:1]
            repeated_question=True
        elif mapping_question and not glucose_question and not chat['pending'] and status!='safety_clarification' and chat.get('followup_count',0)<5:
            token=mapping_targets.get(mapping_question)
            questions=[{'id':token,'text':mapping_question}]
            if mapping_question in location_prompts:
                questions[0]['context_key']='abdominal_pain_location'
            chat.setdefault('mapping_questions_asked',[]).append(mapping_question)
            chat['pending']=token
            if token:chat['asked'].append(token)
        elif needs_clarification and status!='safety_clarification' and clarify_key not in chat['clarified_inputs']:
            questions=[{'id':None,'text':parsed['clarifications'][0] if parsed['clarifications'] else
                       'Tam olarak nasıl bir yakınmayı kastediyorsunuz? Örneğin nerede ve nasıl hissettiğinizi anlatabilirsiniz.'}]
            chat['clarified_inputs'].append(clarify_key)
            chat['pending']=None
            chat['open_prompt_sent']=True
        elif not chat['pending'] and available and not info_intent and (status=='safety_clarification' or chat.get('followup_count',0)<5):
            q=available[0]
            token=q['symptom']
            question=duration_question(token,chat['durations']) or q.get('text') or LABELS[token]+' var mı?'
            questions=[{'id':token,'text':question}]
            if q.get('reason'):
                questions[0].update(reason='Yanıtınız, anlattığınız yakınmaların hangi durumla daha uyumlu olduğunu netleştirmeye yardımcı olabilir.',
                                    related_conditions=q.get('related_conditions',[]))
            refs.extend(q.get('sources',[]))
            if token not in chat['asked']:chat['asked'].append(token)
            chat['pending']=token
            chat['pending_safety']=status=='safety_clarification'
        elif chat['pending'] and not info_intent:
            token=chat['pending']
            # Keep the unanswered target and its original wording, even when
            # intervening messages contain corrections or repeat known facts.
            previous_question=next((q for message in reversed(chat['messages'])
                                    if message.get('role')=='assistant'
                                    for q in message.get('questions',[])
                                    if q.get('id')==token),None)
            questions=[dict(previous_question) if previous_question else
                       {'id':token,'text':LABELS.get(token,token)+' var mı?'}]
            repeated_question=True

        # All injury questions answered without red flags: NHS self-care once.
        if (trauma_active and not trauma_question and not chat.get('trauma_selfcare_presented')
                and not chat.get('trauma_urgent_shown')
                and status not in ('safety_clarification','assessment_finished')):
            if not chat.get('trauma_intro_presented'):
                parts.append(trauma_safety.intro(chat['context']))
                chat['trauma_intro_presented']=True
            parts.append(trauma_safety.self_care())
            trauma_texts.append(parts[-1])
            chat['trauma_selfcare_presented']=True
            refs.extend(trauma_safety.SOURCES)
        unresolved=[q['symptom'] for q in raw.get('questions',[]) if q.get('symptom') in uncertain or chat['triage'].get(q.get('symptom'))=='bilmiyorum']
        if status=='safety_clarification' and unresolved:
            parts.append('Emin olmadığınız acil belirtiler henüz netleşmedi. Belirtinin adını yazarak yanıtınızı açıklayabilirsiniz; sağlık uzmanına başvurmanız uygun olur.')
        # "Bilmiyorum" to a grouped question: the 112 advice once now, not re-asked; repeated in the result.
        parts.extend(dizziness_safety.unresolved_notes(parsed.get('triage',{})))
        if parsed['clarifications'] and not questions and not info_intent and not enough_information:
            if not chat['pending'] and not chat['open_prompt_sent']:
                questions=[{'id':None,'text':parsed['clarifications'][0]}]
                chat['open_prompt_sent']=True
        elif not parsed['facts'] and not parsed.get('triage') and not parsed.get('context') and not parsed['recall'] and not parsed['greeting'] and not info_intent:
            parts.append('Bu ifadeyle hangi belirtiyi kastettiğinizi anlayamadım.')
        if not questions and not chat['pending'] and status!='safety_clarification' and not info_intent and not enough_information:
            if not chat['open_prompt_sent']:
                questions=[{'id':None,'text':'Şu anda yaşadığınız başka bir yakınmayı kendi sözlerinizle anlatır mısınız?','open_prompt':True}]
                chat['open_prompt_sent']=True
            else:
                parts.append('Başka bir yakınmanız varsa veya yanıtınızı düzeltmek isterseniz yazabilirsiniz.')
        if parsed['greeting'] and not chat['facts']:
            parts=['Merhaba. Nasıl hissettiğinizi kendi cümlelerinizle anlatabilirsiniz.']
        if questions and not questions[0].get('safety') and not repeated_question and not info_intent and status!='safety_clarification':
            if chat.get('followup_count',0)>=5 or chat.get('assessment_finished'):
                questions=[]
                chat['pending']=None
            else:
                chat['followup_count']=chat.get('followup_count',0)+1
        if chat.get('followup_count',0)>=5 and not questions and status!='safety_clarification' and not info_intent:
            parts.append('Beş takip sorusunu tamamladık. İsterseniz başka bir belirtinizi ekleyebilir veya “bitir” yazabilirsiniz.')
        if questions:
            if questions[0]['text'] not in parts:parts.append(questions[0]['text'])
    compact=bool(chat.get('assessment_presented')) and bool(raw.get('ranking_policy')) and status=='possible_conditions' and not info_intent
    parts,sections,presentation=present(parts,sections,raw,current,recommendations,
        chat.get('previous_recommendations'),compact,LABELS,information=bool(info_intent),
        candidate_paragraphs=candidate_paragraphs)
    if status=='possible_conditions' and not info_intent:
        chat['assessment_presented']=True
        chat['previous_recommendations']=recommendations
    if insufficient_evidence(raw):candidates=[]  # names withheld until evidence suffices
    message={'role':'assistant','text':'\n\n'.join(parts),'status':status,
             'candidates':candidates,'questions':questions,
             'safety_pending':status=='safety_clarification' or bool(questions and questions[0].get('safety')),'is_diagnosis':False,
             'narrative_candidates':True,'sources':unique_sources(refs), 'result_updated':result_changed}
    message.update(recommendations=recommendations,sections=sections,presentation=presentation)
    message.update(model_backend=raw.get('backend'),clinical_probability=False,
                   followup_count=chat.get('followup_count',0),max_followup_questions=5)
    message['assessment_complete']=False
    if status not in ('emergency','safety_clarification','assessment_finished'):
        chat['last_assessment']=raw
        chat['last_recommendations']=recommendations
        chat['last_public_candidates']=candidates
    if (status not in ('emergency','safety_clarification','assessment_finished') and not info_intent
            and (chat.get('followup_count',0)>=5 or enough_information)
            and not chat['pending'] and not questions):
        # Too little discriminating evidence (one or only nonspecific symptoms): the
        # assessment ends without naming a condition; not a forced prediction.
        reason=('insufficient_information' if insufficient_evidence(raw)
                else 'question_limit' if chat.get('followup_count',0)>=5 else 'sufficient_information')
        # Ö2 (2026-12): finished because no question could tell the candidates apart, not
        # because one condition was singled out: say so instead of "sufficient information".
        if reason=='sufficient_information' and (raw.get('assessment_incomplete') or raw.get('glucose_leader_withheld')
                                                 or supported_leader(raw.get('candidate_audit',[])) is None):
            reason='no_discriminating_question'
        message=finish(chat,raw,recommendations,base=message,reason=reason)
        # Injury self-care and the sprain caution must survive the rebuilt final text.
        missing=[t for t in trauma_texts if t not in message['text']]
        if missing:
            message['text']+='\n\n'+'\n\n'.join(missing)
            message['sources']=unique_sources(message.get('sources',[])+trauma_safety.SOURCES)
    elif status in ('emergency','safety_clarification'):
        chat['finalized']=False
    if status in ('emergency','safety_clarification') and (chat['triage'] or 'difficulty_swallowing' in chat['facts']):
        message['sources']=unique_sources(message['sources']+[source('throat'),source('swallow')])
    if symptom_drug_answer and status not in ('emergency','safety_clarification'):
        message['text']=symptom_drug_answer['text']+'\n\n'+message['text']
        message['sources']=unique_sources(symptom_drug_answer['sources']+message['sources'])
        message['medicines']=symptom_drug_answer['medicines']
        message['csv_records']=symptom_drug_answer.get('csv_records',[])
    # The part of a new complaint that no rule understood is quoted back, never dropped silently.
    # Round 5: not after the result was given (a closing "Biraz açar mısınız?" under a finished
    # assessment or an urgent referral asks for something the chat no longer uses).
    unclear_part=None if (active_answer or status in ('emergency','urgent_assessment') or info_intent
                          or message.get('assessment_complete')) else unrecognized.note(text,parsed)
    if unclear_part:
        question_text=message['questions'][0]['text'] if message.get('questions') else None
        body=message['text']
        if question_text and body.endswith(question_text):
            message['text']=body[:-len(question_text)].rstrip()+'\n\n'+unclear_part+'\n\n'+question_text
        else:
            message['text']=body+'\n\n'+unclear_part
    message=glucose_context.protect(message,chat)
    message=assessment_context.attach(message,raw)
    message=advice_policy(message,chat.get('displayed_recommendations'),requested=bool(info_intent))
    # The ankle/foot injury flow gives its own NHS self-care text (now or after its
    # questions), so the generic "no verified home care" line would contradict it.
    # Other conditions, the drug module and urgent-only injury flows are unchanged.
    if (trauma_safety.active(chat['facts'],chat['context'])
            and (chat.get('trauma_selfcare_presented') or not chat.get('trauma_urgent_shown'))):
        message=_without_generic_care(message)
    chat['displayed_recommendations']=recommendations
    chat['last_result']={'status':status,'candidates':current}
    chat['last_signature']=signature
    if status=='possible_conditions': chat['last_candidates']=current
    chat['messages'].extend([{'role':'user','text':text},message])
    return message
