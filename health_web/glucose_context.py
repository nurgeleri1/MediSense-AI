"""Reported glucose-risk context and triage, independent of model features."""
import re

SOURCE=dict(id='glucose_context',title='NHS · Kan şekeri düşüklüğü',
            url='https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/')
QUESTIONS={
    'hypo_red_flags':'Bilinç bulanıklığı, bayılma veya hızla belirgin kötüleşme var mı? Varsa hangisi?',
    'hypo_diabetes':'Diyabetiniz var mı?',
    'hypo_medication':'Kan şekerini düşüren bir ilaç veya insülin kullanıyor musunuz?',
    'hypo_meal':'Uzun süre aç kaldınız mı veya öğün atladınız mı?',
    'hypo_glucose':'Ölçülmüş kan şekeri bilginiz var mı? Varsa değeri ve birimiyle yazın; bilmiyorsanız “bilmiyorum” diyebilirsiniz.',
}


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
    if pending=='hypo_glucose':
        measurement=re.search(r'\b\d+(?:[.,]\d+)?\s*(?:mg/dl|mmol/l)\b',text)
        if measurement:parsed['context'][pending]=measurement[0]


def clustered(facts):
    return (facts.get('dizziness')=='var' and any(facts.get(t)=='var' for t in ('trembling','sweating')))


def urgent(facts,triage):
    return triage.get('hypo_red_flags')=='var'


def next_question(facts,context,triage):
    if not clustered(facts):return None
    if triage.get('hypo_red_flags')!='yok':return 'hypo_red_flags'
    for key in ('hypo_diabetes','hypo_medication','hypo_meal','hypo_glucose'):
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
    return clustered(facts) and history


def safety_text(facts,context):
    labels={'hypo_diabetes':'Diyabet öyküsü','hypo_medication':'Kan şekerini düşüren ilaç/insülin kullanımı',
            'hypo_meal':'Öğün atlama veya uzun açlık','hypo_glucose':'Kan şekeri ölçümü'}
    values={'var':'Var','yok':'Yok','bilmiyorum':'Bilmiyorum'}
    records=[]
    for key,label in labels.items():
        if key in context:
            if key=='hypo_diabetes' and context.get('hypo_diabetes_question_version')!=2:
                label='Önceki ortak diyabet/ilaç sorusu (hangisi olduğu net değil)'
            records.append(label+': '+values.get(context[key],str(context[key]))+'.')
    reading=context.get('hypo_glucose')
    measurement=('Kan şekeri ölçümü bilinmiyor; kan şekeri düşüklüğü doğrulanmış veya dışlanmış değil.'
                 if reading in (None,'bilmiyorum','yok','var') else
                 'Bildirdiğiniz ölçüm '+reading+'; bu bilgi tek başına belirtilerin nedenini kesinleştirmez.')
    return ('Kan şekeri açısından güvenlik değerlendirmesi\n'
            'Baş dönmesi ve titreme/terleme ile bildirilen diyabet veya ilaç öyküsü nedeniyle '
            'kan şekeri düşüklüğü riski ayrıca değerlendirilmelidir. Bu bir hipoglisemi tanısı değildir. '+measurement+' '
            'Bu belirtileri yalnız panik veya kaygıyla açıklamak güvenli değildir. '
            'Mümkünse kan şekerinizi ölçün ve kendi sağlık ekibinizle kararlaştırılmış planı izleyin; '
            'ölçemiyorsanız veya yakınmalar sürüyorsa gecikmeden sağlık desteği alın. '
            'Bilinç bozukluğu, bayılma veya ciddi kötüleşmede 112’yi arayın. '
            'Bilinci bozuk veya güvenle yutamayan kişiye ağızdan yiyecek, içecek veya ilaç vermeyin.\n\n'
            +'\n'.join(records))


def protect(message,chat):
    """Keep unresolved physical risk visible, including after final/early stop."""
    if message.get('status')=='emergency' or not unresolved_risk(chat['facts'],chat['context']):return message
    text=safety_text(chat['facts'],chat['context'])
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
        if tokens:observations.append(title+': '+', '.join(tokens)+'.')
    message.update(text='\n\n'.join([text]+observations+[q['text'] for q in message.get('questions',[])]),
                   candidates=[],departments=[],sections=[],glucose_risk_unresolved=True,
                   sources=unique_sources(message.get('sources',[])+[SOURCE]))
    message['presentation']=dict(message.get('presentation',{}),lead_condition=None)
    message.setdefault('assessment_complete',False)
    return message
