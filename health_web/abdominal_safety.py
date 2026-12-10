"""Abdominal context and triage only; never invent model features."""
import re

SOURCES=[dict(id='abdominal_safety', title='NHS · Karın ağrısı',
              url='https://www.nhs.uk/symptoms/stomach-ache/'),
         dict(id='appendicitis_safety', title='NHS · Apandisit',
              url='https://www.nhs.uk/conditions/appendicitis/')]

LOCATION_REPLIES={
    **{s:'alt' for s in ('alt','altta','alt kismi','alt tarafi')},
    **{s:'ust' for s in ('ust','ustte','ust kismi','ust tarafi')},
    **{s:'sag' for s in ('sag','sagda','sag tarafi')},
    **{s:'sol' for s in ('sol','solda','sol tarafi')},
    **{s:'sag alt' for s in ('sag alt','sag altta','sag alt kismi','sag alt tarafi')},
    **{s:'sol alt' for s in ('sol alt','sol altta','sol alt kismi','sol alt tarafi')},
    **{s:'sag ust' for s in ('sag ust','sag ustte')},
    **{s:'sol ust' for s in ('sol ust','sol ustte')},
    **{s:'gobek cevresi' for s in ('gobek cevresi','gobek cevresinde')},
}


def onset_reply(text):
    """Only an active onset question may bind these short time/manner replies."""
    modes={'aniden':'sudden','birden':'sudden','bir anda':'sudden',
           'yavas yavas':'gradual','giderek':'progressive'}
    mode_pattern=r'aniden|birden|bir anda|yavas yavas|giderek'
    time_pattern=r'dunden beri|bu sabah(?:tan beri)?|(?:\d+|bir|iki|uc|dort|bes|alti|yedi) (?:saat|gun) once'
    pattern=r'\b(?:'+time_pattern+'|'+mode_pattern+r')\b'
    matches=list(re.finditer(pattern,text))
    remaining=re.sub(pattern,'',text)
    remaining=re.sub(r'\bbasladi\b','',remaining)
    if not matches or remaining.strip(' ,;.!?'):return {}
    if len({m[0] for m in matches if m[0] in modes})>1:return {}
    if len({m[0] for m in matches if m[0] not in modes})>1:return {}
    context={}
    for match in matches:
        token=match[0]
        if token in modes:context['abdominal_onset']=modes[token]
        else:context['abdominal_onset_time']=token
    return context


OTHER_SITE=re.compile(r'\b(?:bas ?agri\w*|basim\w*|kafam\w*|gogs\w*|gogus\w*|belim\w*|sirtim\w*|disim\w*|'
                      r'bogazim\w*|kulagim\w*|gozum\w*|gozlerim\w*|bacagim\w*|kolum\w*|eklem\w*|boynum\w*|'
                      r'ensem\w*|dizim\w*|omzum\w*|ayagim\w*|elim\w*)\b')


def parse(text, polarity):
    context={};triage={}
    abdominal_site_in_message=bool(re.search(r'\b(?:karnim\w*|karin)\b',text))
    for clause in re.split(r'[.!?;,]|\b(?:ve|ama|fakat)\b', text):
        if re.search(r'\b(?:annem\w*|babam\w*|cocugum\w*|olursa|olsaydi|nedir|ornek)\b',clause):continue
        abdominal_description=bool(re.search(r'\b(?:karnim\w*|karin)\b',clause) or re.match(
            r'^\s*(?:agri\w*\b|hafif\b|orta siddet(?:te|li)\b|cok siddetli\b|dayanilmaz\b|aniden\b|birden\b|yavas yavas\b)',clause))
        # A bare qualifier ("aniden çok şiddetli ...") describes the abdomen only when the clause
        # names no other body site: "aniden çok şiddetli baş ağrısı" is a headache, not the abdomen.
        if abdominal_description and not re.search(r'\b(?:karnim\w*|karin)\b',clause) and OTHER_SITE.search(clause):
            abdominal_description=False
        if re.search(r'\b(?:karnim\w*|karin)\b.*\bagri\w*\b',clause):
            triage['abdominal_pain_reported']=polarity(clause)
        location_fragment=bool(abdominal_site_in_message and re.fullmatch(
            r'\s*(?:ozellikle\s+)?(?:sag alt|sol alt|sag ust|sol ust)(?:\s+(?:kisminda|tarafinda|bolgesinde))?\s*',clause))
        if re.search(r'\b(?:karnim\w*|karin|agri\w*)\b',clause) or location_fragment:
            sites=list(re.finditer(r'\b(sag alt|sol alt|sag ust|sol ust|ust|alt)(?: taraf\w*| bolge\w*| kism\w*|ta|te|inda|unde|a|e)?\b',clause))
            # Prefer an explicit quadrant over an earlier broad "alt tarafı".
            site=max(sites,key=lambda m:len(m[1]),default=None)
            if site:
                value=polarity(clause)
                if value=='var':context['abdominal_pain_location']=site[1]
                if site[1]=='sag alt':triage['right_lower_abdominal_pain']=value
        if re.search(r'\b(?:yururken|hareket(?:le| edince))\b.*\b(?:agri\w*|art\w*)\b',clause):
            triage['abdominal_movement_pain']=polarity(clause)
        if (re.search(r'\b(?:cok siddetli|dayanilmaz)\b',clause) and
                abdominal_description):
            triage['severe_abdominal_pain']=polarity(clause)
        if abdominal_description and re.search(r'\b(?:aniden|birden) basla\w*\b',clause):
            context['abdominal_onset']='sudden' if polarity(clause)=='var' else 'not_sudden'
        elif abdominal_description and re.search(r'\byavas yavas basla\w*\b',clause):context['abdominal_onset']='gradual'
        if abdominal_description and re.search(r'\b(?:hafif|orta siddet(?:te|li))\b',clause):
            context['abdominal_severity']='mild' if 'hafif' in clause else 'moderate'
    return context,triage


def assessment(facts,triage,context):
    # Abdominal cramps share the abdominal red-flag and location triage (context only).
    abdominal=any(facts.get(t)=='var' for t in ('abdominal_pain','abdominal_cramps','stomach_pain','sharp_abdominal_pain',
                  'lower_abdominal_pain','upper_abdominal_pain')) or any(triage.get(t)=='var' for t in
                    ('right_lower_abdominal_pain','abdominal_pain_reported'))
    if not abdominal:return None
    if context.get('abdominal_red_flags_confirmed'):
        return 'emergency',('Karın ağrısına eşlik ettiğini belirttiğiniz tehlike bulgusu acil değerlendirme gerektirir. '
                           '112’yi arayın; sohbetin sonucunu beklemeyin. Bu bir tanı değildir.')
    if triage.get('severe_abdominal_pain')=='var':
        return 'emergency','Çok şiddetli karın ağrısı acil değerlendirme gerektirir. 112’yi arayın; sohbetin sonucunu beklemeyin.'
    if triage.get('right_lower_abdominal_pain')=='var':
        movement=triage.get('abdominal_movement_pain')=='var'
        return 'urgent_assessment',('Sağ alt karın ağrısı'+(' ve hareketle artması' if movement else '')+
            ', apandisit dahil gecikmeden değerlendirilmesi gereken durumlarla ilişkili olabilir. '
            'Bu bir tanı değildir. Sohbete devam ederek beklemeyin; gecikmeden acil serviste tıbbi değerlendirme alın. '
            'Ağrı çok şiddetliyse, bayılma veya nefes alma güçlüğü varsa 112’yi arayın.')
    return None


def unresolved_report(context):
    return bool(context.get('abdominal_red_flags_possible_positive') or
                context.get('abdominal_red_flags') in ('var','bilmiyorum','unknown'))


def clarify_report(chat):
    """One explicit detail request; no repeated loop or implied symptom."""
    context=chat['context']
    positive=context.get('abdominal_red_flags_possible_positive',False)
    if not context.get('abdominal_red_flags_detail_requested'):
        context['abdominal_red_flags_detail_requested']=True
        lead=('Bir uyarı belirtisi olabileceğini bildirdiniz; hangisi olduğunu henüz bilmiyorum.' if positive else
              'Eşlik eden uyarı belirtileri henüz netleşmedi.')
        return ('safety_clarification',
                lead+' Şu anda nefes alamıyor, bayılıyor veya kan kusuyorsanız 112’yi arayın; yanıt vermek için beklemeyin.',
                dict(id=None,context_key='abdominal_red_flags_detail',question_type='explanation',
                     answer_type='text',safety=True,
                     text='Hangisini yaşıyorsunuz: bayılma, kanlı kusma veya nefes alma güçlüğü? Belirtinin adını yazın; emin değilseniz bunu belirtin.'))
    context['abdominal_red_flags_escalated']=True
    return ('urgent_assessment',
            ('Önceki olası tehlike bildiriminiz netleşmedi; bunu yok saymıyorum. ' if positive else
             'Karın ağrısına eşlik eden tehlike belirtilerini netleştiremedik. ')+
            'Sıradan hastalık değerlendirmesine devam etmek yerine gecikmeden tıbbi değerlendirme alın. '
            'Şu anda nefes alamama, bayılma/bilinç bozukluğu veya kanlı kusma varsa 112’yi arayın; sohbeti beklemeyin.',None)
