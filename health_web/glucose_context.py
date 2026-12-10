"""Reported glucose-risk context and triage, independent of model features."""
import re
import unicodedata

SOURCE=dict(id='glucose_context',title='NHS · Kan şekeri düşüklüğü',
            url='https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/')
QUESTIONS={
    'hypo_red_flags':'Bilinç bulanıklığı, bayılma veya hızla belirgin kötüleşme var mı? Varsa hangisi?',
    'hypo_diabetes':'Diyabetiniz var mı?',
    'hypo_medication':'Kan şekerini düşüren bir ilaç veya insülin kullanıyor musunuz?',
    'hypo_meal':'Uzun süre aç kaldınız mı veya öğün atladınız mı?',
    'hypo_glucose':'Şu an şekerinizi ölçebilir misiniz? Ölçebiliyorsanız değeri ve birimiyle yazın (örneğin “70 mg/dl”); ölçemiyorsanız “hayır” yazabilirsiniz.',
    # Asked only after a low reading (NHS: re-check 10-15 minutes after treating a low).
    'hypo_glucose_recheck':'10–15 dakika sonra kan şekerinizi yeniden ölçüp değeri birimiyle buraya yazın '
                           '(örneğin “85 mg/dl”); ölçemiyorsanız “hayır” yazabilirsiniz. Bu sırada kendinizi '
                           'daha kötü hissederseniz bunu yazın; bilinç bulanıklığı veya bayılmada 112’yi arayın.',
}
READING_KEYS=('hypo_glucose','hypo_glucose_recheck')
# Low-reading threshold: ADA Standards of Care, level 1 hypoglycaemia is a glucose
# below 70 mg/dl (3.9 mmol/L); the NHS uses "below 4 mmol/L". The stricter ADA
# figures are used for both units so neither unit flags earlier than the other.
LOW_MG_DL=70
LOW_MMOL_L=3.9
THRESHOLD_SOURCE=dict(id='ada_hypoglycemia',
                      title='ADA · Kan şekeri düşüklüğü eşiği (70 mg/dl = 3,9 mmol/L altı)',
                      url='https://diabetes.org/living-with-diabetes/hypoglycemia-low-blood-glucose')
UNIT_CLARIFICATION=('Bu değerin birimini de yazar mısınız: mg/dl mi, mmol/L mi? '
                    'Örneğin “65 mg/dl” veya “3,6 mmol/L”. Birimi bilmiyorsanız “bilmiyorum” yazabilirsiniz.')
_READING=re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(mg\s*/?\s*dl|mmol\s*/?\s*l|mmol)\b')
_UNITLESS=re.compile(r'(?:(?:olctum|olcum|degeri?m?|sekerim|kan sekerim) )?(\d+(?:[.,]\d+)?)'
                     r'(?: (?:cikti|geldi|gosteriyor|oldu))?')


def parse_reading(text):
    """A glucose value with its unit, e.g. "3,5 mmol/L"; the unit is never guessed.

    Returns dict(text, value, unit, low), 'unitless' for a bare number, or None.
    """
    folded=''.join(c for c in unicodedata.normalize('NFD',(text or '').lower().replace('ı','i'))
                   if unicodedata.category(c)!='Mn').strip(' .!?')
    match=_READING.search(folded)
    if match:
        number=match[1].replace(',','.')
        value=float(number)
        unit='mg/dl' if match[2].startswith('mg') else 'mmol/L'
        low=value<(LOW_MG_DL if unit=='mg/dl' else LOW_MMOL_L)
        shown=(number.replace('.',',') if unit=='mmol/L' else number.rstrip('0').rstrip('.') if '.' in number else number)
        return dict(text=shown+' '+unit,value=value,unit=unit,low=low)
    if _UNITLESS.fullmatch(folded):return 'unitless'
    return None


def reading(context,key='hypo_glucose'):
    """The recorded reading with a unit, or None (not measured, unknown or free text)."""
    parsed=parse_reading(context.get(key)) if isinstance(context.get(key),str) else None
    return parsed if isinstance(parsed,dict) else None


def capture(text,parsed,pending,polarity,pending_text=''):
    # Short answers to these questions are context only, never model features.
    for key in QUESTIONS:
        if key in parsed['facts']:
            parsed['context'][key]=parsed['facts'].pop(key)
            if key=='hypo_diabetes':
                parsed['context']['hypo_diabetes_question_version']=1 if 'veya' in pending_text else 2
    if re.search(r'\b(?:annem\w*|babam\w*|cocugum\w*|olursa|olsaydi|nedir|ornek)\b',text):return
    for clause in re.split(r'[.!?;,]|\b(?:ve|ama|fakat)\b',text):
        if re.search(r'\b(?:bilincim bulanik|bilincim karisiyor|bilincim kapaniyor|bilinc bulanikligi|bilinc degisikligi|kafam karisiyor|bayildim|bayilma|hizla kotulesiyorum|belirgin sekilde kotulesiyorum|ciddi kotulesme)\b',clause):
            parsed['triage']['hypo_red_flags']=polarity(clause)
        if re.search(r'\b(?:diyabetim|seker hastasiyim)\b',clause):
            parsed['context']['hypo_diabetes']=polarity(clause)
            parsed['context']['hypo_diabetes_question_version']=2
        if re.search(r'\b(?:insulin kullaniyorum|insulin kullanmiyorum|kan sekerini dusuren ilac)\b',clause):
            parsed['context']['hypo_medication']='yok' if 'kullanmiyorum' in clause else polarity(clause)
        if re.search(r'\b(?:ogun atladim|uzun suredir acim|uzun sure ac kaldim|yemek yemedim)\b',clause):
            parsed['context']['hypo_meal']=polarity(clause)
    if pending=='hypo_red_flags' and parsed['context'].get(pending):
        parsed['triage'][pending]=parsed['context'].pop(pending)
    if pending in READING_KEYS:
        measurement=parse_reading(text)
        if isinstance(measurement,dict):parsed['context'][pending]=measurement['text']
    if pending=='hypo_glucose_recheck':
        # While waiting for the re-check, "I am getting worse" is an emergency (112).
        for clause in re.split(r'[.!?;,]|\b(?:ve|ama|fakat)\b',text):
            if re.search(r'\b(?:kotules(?:iyor|ti|tim|iyorum)\w*|daha kotu\w*|kotuyum|bayilacak gibi\w*|bayiliyor\w*)\b',clause):
                parsed['triage']['hypo_red_flags']=polarity(clause)


def clustered(facts):
    return (facts.get('dizziness')=='var' and any(facts.get(t)=='var' for t in ('trembling','sweating')))


def urgent(facts,triage):
    return triage.get('hypo_red_flags')=='var'


def next_question(facts,context,triage):
    if not clustered(facts):return None
    # The red flags are asked in the merged first-turn dizziness question; its answer is copied
    # to hypo_red_flags. Until then the glucose questions wait. "Bilmiyorum" is not re-asked.
    if 'hypo_red_flags' not in triage:return None
    # A measured value decides the glucose branch: low -> warn now without the
    # medicine/meal questions; not low -> move on to other causes of dizziness.
    measured=reading(context)
    if measured:
        # A low value is re-checked once after treatment; the result follows that answer.
        return 'hypo_glucose_recheck' if measured['low'] and 'hypo_glucose_recheck' not in context else None
    # With diabetes, the reading comes straight after the diabetes question.
    order=(('hypo_diabetes','hypo_glucose','hypo_medication','hypo_meal') if context.get('hypo_diabetes')=='var'
           else ('hypo_diabetes','hypo_medication','hypo_meal','hypo_glucose'))
    for key in order:
        # Clarify medicine exposure separately when diabetes/history is positive.
        # A denied diabetes history does not assert a denied medication history.
        if key=='hypo_medication' and context.get('hypo_diabetes')!='var':continue
        if key not in context and not (key=='hypo_diabetes' and 'diabetes_medication_context' in facts):return key
    return None


def unresolved_risk(facts,context):
    both_denied=(context.get('hypo_diabetes_question_version')==2 and
                 context.get('hypo_diabetes')=='yok' and context.get('hypo_medication')=='yok')
    history=(context.get('hypo_diabetes')=='var' or context.get('hypo_medication')=='var'
             or (facts.get('diabetes_medication_context')=='var' and not both_denied))
    measured=reading(context)
    if measured:return clustered(facts) and measured['low']
    return clustered(facts) and history


def low_alert_text(facts,context):
    measured=reading(context)
    return ('Kan şekeri düşüklüğü uyarısı\n'
            +reported_symptoms(facts)+' bildirdiniz ve ölçtüğünüz kan şekeri '+measured['text']+'. '
            'Bu değer, kan şekeri düşüklüğü için kullanılan 70 mg/dl (3,9 mmol/L) eşiğinin altındadır '
            '(eşik: Amerikan Diyabet Derneği, ADA; NHS 4 mmol/L altını düşük kabul eder). '
            'Bilinciniz açıksa ve güvenle yutabiliyorsanız sağlık ekibinizle kararlaştırılmış planı hemen uygulayın; '
            'planınız yoksa şekerli bir içecek veya hızlı etkili bir şeker alın (NHS). '
            'Bilinç bozukluğu, bayılma veya ciddi kötüleşmede 112’yi arayın. '
            'Bilinci bozuk veya güvenle yutamayan kişiye ağızdan yiyecek, içecek veya ilaç vermeyin. '
            'Bu bir hipoglisemi tanısı değildir.\n\n'+'\n'.join(_records(context)))


def low_reminder_text(context):
    """Short reminder on later turns of a low-reading episode; the long alert is shown once."""
    return ('Kan şekeri düşüklüğü uyarısı sürüyor\n'
            'Ölçümünüz '+reading(context)['text']+' (70 mg/dl / 3,9 mmol/L altı). Planınızı uygulayın ve '
            '10–15 dakika sonra yeniden ölçüp değeri yazın. Bilinç bozukluğu, bayılma veya ciddi '
            'kötüleşmede 112’yi arayın.')


def _recheck_line(context):
    value=context.get('hypo_glucose_recheck')
    again=reading(context,'hypo_glucose_recheck')
    if again:
        return '• Yeniden ölçüm: '+again['text']+(' (hâlâ düşük).' if again['low'] else ' (değer yükseldi, düşük değil).')
    shown={None:'henüz bildirilmedi','yok':'ölçülmedi','bilmiyorum':'bilinmiyor','unknown':'bilinmiyor'}
    return '• Yeniden ölçüm: '+shown.get(value,'değer bildirilmedi')+'.'


def low_result_text(facts,context):
    """Result screen of a low-reading episode: urgency, short summary, then a to-do list.

    Steps follow the NHS low blood sugar advice (sugary drink or fast-acting sugar, re-check
    after 10-15 minutes, repeat if still low, then a snack, emergency help if not improving);
    the low threshold is the ADA level 1 value.
    """
    again=reading(context,'hypo_glucose_recheck')
    raised=bool(again) and not again['low']
    history=[line for line in _records(context) if not line.startswith('Kan şekeri ölçümü')]
    summary=(['• Bildirdiğiniz belirtiler: '+reported_symptoms(facts).lower()+'.',
              '• İlk ölçüm: '+reading(context)['text']+' (düşük; eşik 70 mg/dl = 3,9 mmol/L).',
              _recheck_line(context)]+['• '+line for line in history])
    if raised:
        urgency='Bugün sağlık ekibinize bildirin'
        todo=['Değeriniz yükseldi. Bir sonraki öğününüz yakın değilse ekmek veya bisküvi gibi bir şeyler yiyin.',
              'Bu kan şekeri düşüklüğünü bugün sağlık ekibinize bildirin; planınızın veya ilacınızın gözden geçirilmesi gerekebilir.',
              'Yakınmalar yeniden başlarsa tekrar ölçün; değer yine 70 mg/dl (3,9 mmol/L) altındaysa aynı adımları uygulayın.',
              'Bilinç bulanıklığı, bayılma veya ciddi kötüleşmede 112’yi arayın.']
    else:
        urgency='Şimdi müdahale gerekli'
        first=(['Değeriniz hâlâ düşük. Bilinciniz açıksa ve güvenle yutabiliyorsanız şekerli içeceği veya '
                'hızlı etkili şekeri yeniden alın (planınızı tekrar uygulayın).'] if again else
               ['Bilinciniz açıksa ve güvenle yutabiliyorsanız planınızı uygulayın; planınız yoksa şekerli '
                'bir içecek veya hızlı etkili bir şeker alın.'])
        todo=first+['10–15 dakika sonra yeniden ölçün. Değer yükselmiyor veya yakınmalarınız düzelmiyorsa '
                    '112’yi arayın ya da en yakın acil servise başvurun.',
                    'Bilinç bulanıklığı, bayılma veya ciddi kötüleşmede beklemeden 112’yi arayın.',
                    'Bilinci bozuk veya güvenle yutamayan kişiye ağızdan yiyecek, içecek veya ilaç vermeyin.',
                    'Durum düzeldiğinde bu düşüklüğü bugün sağlık ekibinize bildirin.']
    return '\n'.join(['Sonuç','Aciliyet: '+urgency+'.','','Özet']+summary+['','Yapılacaklar']
                     +['• '+line for line in todo]
                     +['','Bu bir hipoglisemi tanısı değildir. Kaynaklar: düşüklük eşiği ADA '
                       '(70 mg/dl = 3,9 mmol/L altı); yapılacaklar NHS kan şekeri düşüklüğü önerileri.'])


def reading_note(context):
    measured=reading(context)
    return ('Kan şekeri ölçümü\n'
            'Bildirdiğiniz kan şekeri ölçümü ('+measured['text']+') düşük değil: kan şekeri düşüklüğü için '
            'kullanılan 70 mg/dl (3,9 mmol/L) eşiğinin üzerinde. Bu ölçüme göre baş dönmenizin kan şekeri '
            'düşüklüğüyle açıklanması beklenmez; diğer olası nedenleri değerlendirmeye devam ediyorum. '
            'Yakınmalarınız artarsa yeniden ölçün.')


def not_low(context):
    measured=reading(context)
    return bool(measured) and not measured['low']


def reported_symptoms(facts):
    """Only the cluster symptoms the user actually reported, e.g. "Baş dönmesi ve titreme"."""
    names=['baş dönmesi']+[name for token,name in (('trembling','titreme'),('sweating','terleme'))
                           if facts.get(token)=='var']
    phrase=names[0] if len(names)==1 else ', '.join(names[:-1])+' ve '+names[-1]
    return phrase[0].upper()+phrase[1:]


def risk_sentences(facts,context):
    """Risk wording from the recorded answers only; never a diagnosis.

    Insulin and sulfonylureas carry the main hypoglycaemia risk (NHS); the chat asks one
    combined medicine question, so the answer is reported as given, not as a drug class.
    """
    sentences=[]
    legacy=(('hypo_diabetes' in context and context.get('hypo_diabetes_question_version')!=2)
            or (facts.get('diabetes_medication_context')=='var' and 'hypo_medication' not in context))
    diabetes,medicine=context.get('hypo_diabetes'),context.get('hypo_medication')
    if medicine=='var':
        sentences.append('İnsülin veya kan şekerini düşüren bir ilaç kullandığınızı belirttiniz. '
                         'Özellikle insülin ve sülfonilüre grubu ilaçlar kan şekeri düşüklüğü riskini artırır; '
                         'bu nedenle kan şekeri düşüklüğü riski daha yüksektir.')
    elif legacy:
        sentences.append('Bildirilen diyabet veya ilaç öyküsü nedeniyle kan şekeri düşüklüğü olasılığı '
                         'ayrıca değerlendirilmelidir.')
    elif diabetes=='var' and medicine=='yok':
        sentences.append('Diyabetiniz olduğunu, ancak kan şekerini düşüren ilaç veya insülin kullanmadığınızı '
                         'belirttiniz. Bu durumda kan şekeri düşüklüğü riski daha düşüktür, ancak dışlanmış değildir.')
    elif diabetes=='var':
        sentences.append('Diyabetiniz olduğunu belirttiniz; ilaç kullanımı netleşmediği için kan şekeri '
                         'düşüklüğü olasılığı ayrıca değerlendirilmelidir.')
    if context.get('hypo_meal')=='var':
        sentences.append('Uzun süre aç kalmak veya öğün atlamak kan şekeri düşüklüğü riskini artırır.')
    return sentences


def _records(context):
    labels={'hypo_diabetes':'Diyabet öyküsü','hypo_medication':'Kan şekerini düşüren ilaç/insülin kullanımı',
            'hypo_meal':'Öğün atlama veya uzun açlık','hypo_glucose':'Kan şekeri ölçümü'}
    values={'var':'Var','yok':'Yok','bilmiyorum':'Bilmiyorum'}
    # A "no" to the reading question means no measured value, not "no blood sugar".
    readings={'yok':'Ölçülmedi','bilmiyorum':'Bilinmiyor','unknown':'Bilinmiyor','var':'Değer bildirilmedi'}
    measured=reading(context)
    if measured:readings[context['hypo_glucose']]=measured['text']+(' (düşük)' if measured['low'] else ' (düşük değil)')
    records=[]
    for key,label in labels.items():
        if key in context:
            if key=='hypo_diabetes' and context.get('hypo_diabetes_question_version')!=2:
                label='Önceki ortak diyabet/ilaç sorusu (hangisi olduğu net değil)'
            shown=(readings.get(context[key],context[key]) if key=='hypo_glucose'
                   else values.get(context[key],str(context[key])))
            records.append(label+': '+str(shown)+'.')
    return records


def _measurement(context):
    reading=context.get('hypo_glucose')
    return ('Kan şekeri ölçümü bilinmiyor; kan şekeri düşüklüğü doğrulanmış veya dışlanmış değil.'
            if reading in (None,'bilmiyorum','yok','var','unknown') else
            'Bildirdiğiniz ölçüm '+reading+'; bu bilgi tek başına belirtilerin nedenini kesinleştirmez.')


def shown_state(facts,context):
    """What the user has already been told: each risk sentence and the measurement line."""
    return risk_sentences(facts,context)+[_measurement(context)]


def safety_text(facts,context,compact=False,previous=None):
    """Full warning once; compact=True gives the short per-turn update (still with 112).

    The compact update repeats a risk or measurement sentence only when it changed
    since `previous` (the shown_state() of the last reply).
    """
    risk=' '.join(risk_sentences(facts,context))
    records='\n'.join(_records(context))
    if compact:
        before=set(previous or [])
        changed=[line for line in shown_state(facts,context) if line not in before]
        return ('Kan şekeri değerlendirmesi'+(' güncellendi\n'+' '.join(changed) if changed else '\n'
                'Değerlendirme değişmedi.')+' '
                'Bilinç bozukluğu, bayılma veya ciddi kötüleşmede 112’yi arayın.\n\n'+records)
    return ('Kan şekeri açısından güvenlik değerlendirmesi\n'
            +reported_symptoms(facts)+' bildirdiniz. '+(risk+' ' if risk else '')
            +'Bu bir hipoglisemi tanısı değildir. '+_measurement(context)+' '
            'Mümkünse kan şekerinizi ölçün ve kendi sağlık ekibinizle kararlaştırılmış planı izleyin; '
            'ölçemiyorsanız veya yakınmalar sürüyorsa gecikmeden sağlık desteği alın. '
            'Bilinç bozukluğu, bayılma veya ciddi kötüleşmede 112’yi arayın. '
            'Bilinci bozuk veya güvenle yutamayan kişiye ağızdan yiyecek, içecek veya ilaç vermeyin.\n\n'
            +records)


def protect(message,chat):
    """Keep unresolved physical risk visible, including after final/early stop."""
    if message.get('status')=='emergency':return message
    final=bool(message.get('assessment_complete'))
    if not unresolved_risk(chat['facts'],chat['context']):
        # A reading above the low threshold: say so on the turn it arrives and on the result.
        context=chat['context']
        if (clustered(chat['facts']) and not_low(context)
                and not message.get('text','').startswith(reading_note(context))  # final protects twice
                and (final or chat.get('glucose_reading_noted')!=context['hypo_glucose'])):
            chat['glucose_reading_noted']=context['hypo_glucose']
            message['text']=reading_note(context)+'\n\n'+message.get('text','')
            message['sources']=list(message.get('sources',[]))+[s for s in (SOURCE,THRESHOLD_SOURCE)
                                                                 if s not in message.get('sources',[])]
        return message
    if reading(chat['context']):
        # Low measured value: full warning on the turn it arrives, a short reminder on later
        # turns, and a separate result screen (summary + to-do list) at the end.
        context=chat['context']
        if final:
            return _replace(message,chat,low_result_text(chat['facts'],context),[SOURCE,THRESHOLD_SOURCE],
                            observations=False)
        shown=chat.get('low_alert_shown')==context['hypo_glucose']
        chat['low_alert_shown']=context['hypo_glucose']
        text=low_reminder_text(context) if shown else low_alert_text(chat['facts'],context)
        return _replace(message,chat,text,[SOURCE,THRESHOLD_SOURCE])
    # The long warning is shown once; later replies get a short update; the result shows it in full.
    compact=bool(chat.get('glucose_text_presented')) and not final
    text=safety_text(chat['facts'],chat['context'],compact=compact,previous=chat.get('glucose_shown'))
    if final:
        # The result keeps an urgency line: an unmeasured or unresolved blood-sugar risk is not home care.
        text='Aciliyet: Bugün doktora veya sağlık ekibinize başvurun.\n\n'+text
    chat['glucose_text_presented']=True
    chat['glucose_shown']=shown_state(chat['facts'],chat['context'])
    return _replace(message,chat,text,[SOURCE])


def _replace(message,chat,text,sources,observations=True):
    show_observations=observations
    observations=[]
    try:
        from .labels import LABELS
        from .source_links import unique_sources
    except ImportError:
        from labels import LABELS
        from source_links import unique_sources
    for value,title in [('var','Bildirdiğiniz belirtiler'),('yok','Olmadığını belirttikleriniz'),
                        ('bilmiyorum','Emin olmadığınız belirtiler')]:
        tokens=[LABELS.get(k,k) for k,v in chat['facts'].items() if v==value]
        if tokens and show_observations:observations.append(title+': '+', '.join(tokens)+'.')
    message.update(text='\n\n'.join([text]+observations+[q['text'] for q in message.get('questions',[])]),
                   candidates=[],departments=[],sections=[],glucose_risk_unresolved=True,
                   sources=unique_sources(message.get('sources',[])+sources))
    message['presentation']=dict(message.get('presentation',{}),lead_condition=None)
    message.setdefault('assessment_complete',False)
    return message
