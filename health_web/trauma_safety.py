"""Ankle and foot injury context, red flags and follow-up order (stage 1).

Context only: nothing here becomes a model feature. Explicit symptoms such as
ankle_pain or recent_injury are extracted by turkish_nlp and reach the
unchanged 102-condition model as before. This module never names a diagnosis;
it decides safety routing and the next injury question.

Sources (opened and reviewed 2026-11-14; not clinician approval):
- NHS Sprains and strains (last reviewed 23 April 2024)
- NHS Broken ankle (last reviewed 05 November 2025)
- Ottawa ankle/foot rules: MDCalc summary only (secondary source). The rules
  are a clinician examination tool; here they only explain why an in-person
  assessment may be needed. They never become an X-ray decision.
"""
import re

CHECKED_ON = '2026-11-14'
SPRAIN_SOURCE = dict(id='trauma_sprain', title='NHS · Burkulma ve zorlanmalar',
                     url='https://www.nhs.uk/conditions/sprains-and-strains/', checked_on=CHECKED_ON)
ANKLE_SOURCE = dict(id='trauma_broken_ankle', title='NHS · Ayak bileği kırığı',
                    url='https://www.nhs.uk/conditions/broken-ankle/', checked_on=CHECKED_ON)
OTTAWA_SOURCE = dict(id='trauma_ottawa', title='MDCalc · Ottawa ayak bileği kuralı (ikincil kaynak)',
                     url='https://www.mdcalc.com/calc/1670/ottawa-ankle-rule', checked_on=CHECKED_ON)
SOURCES = [SPRAIN_SOURCE, ANKLE_SOURCE]

SITES = ('ankle', 'foot')
SITE_NAMES = {'ankle': 'ayak bileği', 'foot': 'ayak'}
SITE_LOCATIVE = {'ankle': 'ayak bileğinizde', 'foot': 'ayağınızda'}

ANKLE = r'\bayak bileg\w*'
FOOT = r'\b(?:ayag(?:im|imi|imin|imda|imdan|ima)|ayak (?:parmag\w*|tarag\w*|tabanim\w*|ustum\w*|sirtim\w*))\b'
WRIST = r'\bel bileg\w*'
BARE_WRIST_OR_ANKLE = r'\bbileg(?:im|imi|imde|imin)\b'
SITE_WORD = r'\b(?:ayak\w*|ayag\w*|bileg\w*|parmak\w*|parmag\w*|topug\w*)\b'
SKIP = r'\b(?:annem\w*|babam\w*|cocugum\w*|esim\w*|arkadasim\w*|olursa|olsaydi|nedir|ne demek|ornek\w*|hakkinda)\b'

MECHANISMS = (
    ('fall', r'(?<!yataga )\b(?:dustum|dustugum\w*|dusup (?:ayagimi|ayak bilegimi|bilegimi))\b'),
    ('twist', r'\b(?:burktum|burkuldu|burkulmus|burkulma\w*)\b|'
              r'\b(?:ayagim|ayak bilegim|bilegim) (?:dondu|kivrildi|bukuldu)\b'),
    ('impact', r'\b(?:carptim|(?:ayagimi|ayak bilegimi|bilegimi) vurdum|(?:ayagim|ayak bilegim) \w+ carpti)\b'),
    ('injury', r'\b(?:incittim|incindi|sakatlandim|yaralandim)\b'),
)

# Red flags the NHS pages list for 999/A&E. Values: var / yok / bilmiyorum.
RED_FLAGS = {
    'trauma_flag_deformity': r'\b(?:sekli bozuldu|sekil bozuklugu|seklim bozuldu|yamuk duruyor|egri duruyor|'
                             r'egrildi|ters dondu|ters duruyor|garip (?:bir )?aci(?:yla|da|li) duruyor|cikik)\b',
    'trauma_flag_open': r'\b(?:kemik (?:disari )?cikti|kemik(?:i)? gorunuyor|kemik deriden \w+|'
                        r'(?:derin|acik) (?:bir )?yara|kanama(?:m)? durmuyor)\b',
    'trauma_flag_circulation': r'\b(?:uyus\w*|karincalan\w*|hissetmiyorum|his kaybi|buz gibi|soguk|'
                               r'mavi\w*|gri(?:lesti|lesmis)?|bembeyaz|beyazladi)\b',
}
FLAG_NAMES = {
    'trauma_flag_deformity': 'belirgin şekil bozukluğu',
    'trauma_flag_open': 'açık yara, görünen kemik veya durmayan kanama',
    'trauma_flag_circulation': 'uyuşma, karıncalanma, soğukluk veya renk değişikliği',
}
# A crack heard at injury needs medical assessment, not 112 by itself.
CRACK = r'\b(?:(?:cat|catirti|kirilma|krak|citirti) ses\w*|catirti(?: duydum)?)\b'
# Answered severities are not overwritten by a later vague "çok ağrıyor".
ANSWERED_SEVERITY = ('mild', 'moderate', 'severe')
UNABLE_TO_WALK = r'\b(?:basamiyorum|basamadim|yuruyemiyorum|yuruyemedim|adim atamiyorum|adim atamadim|' \
                 r'ayaga kalkamiyorum|yuk veremiyorum)\b'
ABLE_TO_WALK = r'\b(?:basabiliyorum|yuruyebiliyorum|adim atabiliyorum|(?:topallayarak|aksayarak) (?:da )?yuru\w*)\b'
BONE_TENDER = r'\bkemig\w* (?:bastirinca|bastirdigimda|dokununca|dokundugumda) (?:cok )?(?:aciyor|agriyor|hassas\w*)'
UNSURE = r'\b(?:bilmiyorum|emin degil\w*|galiba|sanirim|belki|sanki)\b'


def _value(local):
    """Polarity bound to this finding only. 'Hissetmiyorum' is itself a positive finding."""
    if re.search(UNSURE, local):
        return 'bilmiyorum'
    cleaned = re.sub(r'\bhissetmiyorum\b', '', local)
    if re.search(r'\b(?:yok|degil|olmadi|olmuyor)\b|\b\w+(?:muyor|miyor|madi|medi|mamis|memis)\b', cleaned):
        return 'yok'
    return 'var'


def _site(text):
    if re.search(ANKLE, text):
        return 'ankle'
    if re.search(FOOT, text):
        return 'foot'
    if re.search(WRIST, text):
        return 'wrist'
    if re.search(BARE_WRIST_OR_ANKLE, text):
        return 'unclear'
    return None


def parse(text, polarity=None):
    """Return injury context from folded text. Only explicit statements are recorded."""
    context = {}
    stripped = text.strip(' .!?')
    # A bare answer to "ayak bileği mi, el bileği mi?" names only the site.
    if re.fullmatch(r'(?:ayak bilegi(?:m|mi|mde)?|ayak bilegimi)', stripped):
        return {'injury_site': 'ankle'}
    if re.fullmatch(r'(?:ayak|ayagim|ayagimi|ayak parmagim)', stripped):
        return {'injury_site': 'foot'}
    if re.fullmatch(r'(?:el bilegi(?:m|mi)?|el)', stripped):
        return {'injury_site': 'wrist'}
    site = _site(text)
    if site:
        context['injury_site'] = site
    for clause in re.split(r'[.!?;,\n]|\b(?:ve|ama|fakat|ancak)\b', text):
        clause = clause.strip()
        if not clause or re.search(SKIP, clause):
            continue
        for name, pattern in MECHANISMS:
            if re.search(pattern, clause):
                context.setdefault('injury_mechanism', name)
        sited = bool(re.search(SITE_WORD, clause)) or bool(site)
        for key, pattern in RED_FLAGS.items():
            match = re.search(pattern, clause)
            if not match:
                continue
            if key == 'trauma_flag_circulation' and (not re.search(SITE_WORD, clause) or
                                                     re.search(r'\bsoguk algin\w*', clause)):
                continue
            if key != 'trauma_flag_circulation' and not sited:
                continue
            value = _value(clause[match.start():])
            if context.get(key) != 'var':
                context[key] = value
        crack = re.search(CRACK, clause)
        if crack and sited and context.get('trauma_crack') != 'var':
            context['trauma_crack'] = 'bilmiyorum' if re.search(UNSURE, clause) else (
                'yok' if re.search(r'\b(?:duymadim|yok|olmadi)\b', clause[crack.start():]) else 'var')
        if re.search(UNABLE_TO_WALK, clause):
            context['trauma_can_walk'] = 'bilmiyorum' if re.search(UNSURE, clause) else 'yok'
        elif re.search(ABLE_TO_WALK, clause):
            context['trauma_can_walk'] = 'var'
        tender = re.search(BONE_TENDER, clause)
        if tender:
            context['trauma_bone_tenderness'] = _value(clause[tender.end():]) if re.search(
                r'\b(?:yok|degil)\b', clause[tender.end():]) else 'var'
        if (re.search(SITE_WORD, clause) or site) and re.search(r'\bagri\w*\b', clause) and not re.search(
                r'\bagrimiyor\b', clause):
            level = severity_reply(clause)
            if level == 'severe':
                context['trauma_pain_severity'] = 'severe'
            elif re.search(r'\b(?:cok|asiri)\b', clause):
                context.setdefault('trauma_pain_severity', 'high')
            elif level:
                context.setdefault('trauma_pain_severity', level)
    return context


def severity_reply(text):
    """Pain severity words in folded text: 'severe' | 'moderate' | 'mild' | None."""
    if re.search(r'\b(?:cok siddetli|dayanilmaz|asiri siddetli|cok fena|cok kotu)\b|(?<!orta )\bsiddetli\b', text):
        return 'severe'
    if re.search(r'\borta\b', text):
        return 'moderate'
    if re.search(r'\b(?:hafif|biraz)\b', text):
        return 'mild'
    return None


def merge(previous, new):
    """Keep conversation-level injury context stable across turns (mutates `new`).

    An established ankle/foot site is not replaced by a later site word, and an
    answered pain severity is not downgraded to the vague 'high' level."""
    if previous.get('injury_site') in SITES and new.get('injury_site') != previous['injury_site']:
        new.pop('injury_site', None)
    if previous.get('trauma_pain_severity') in ANSWERED_SEVERITY and new.get('trauma_pain_severity') == 'high':
        new.pop('trauma_pain_severity', None)
    if previous.get('injury_mechanism'):
        new.pop('injury_mechanism', None)
    return new


def _injured(facts, context):
    # An explicit later correction ("düşmedim") closes the injury flow.
    if facts.get('recent_injury') == 'yok':
        return False
    return facts.get('recent_injury') == 'var' or bool(context.get('injury_mechanism'))


def active(facts, context):
    """Injury of the ankle or foot reported in this conversation."""
    return _injured(facts, context) and context.get('injury_site') in SITES


def site_unclear(facts, context):
    return _injured(facts, context) and context.get('injury_site') == 'unclear'


def _flags(context):
    return [key for key in RED_FLAGS if context.get(key) == 'var']


def urgent_key(facts, context):
    """Identity of the current urgent findings; the advice is shown once per change."""
    result = assessment(facts, context)
    return result[3] if result and result[0] == 'urgent_assessment' else None


def assessment(facts, context):
    """('emergency'|'urgent_assessment', text, sources, key) or None. Never a diagnosis."""
    if not active(facts, context):
        return None
    site = context['injury_site']
    flags = _flags(context)
    if flags or context.get('trauma_red_flags') == 'var':
        named = ', '.join(FLAG_NAMES[k] for k in flags) or 'bildirdiğiniz uyarı bulgusu'
        return ('emergency',
                f'Yaralanma sonrası {SITE_NAMES[site]} bölgesinde {named} acil değerlendirme gerektirir. '
                'Acil servise başvurun; kendiniz araç kullanmayın, gerekirse 112’yi arayın. '
                'Bu bir tanı değildir; kırık olup olmadığını ancak muayene ve gerekirse görüntüleme gösterebilir. '
                'Beklerken ayağınıza yük vermeyin, mümkünse yukarıda tutun, havluya sarılı buzu 15–20 dakika uygulayın, '
                'kanayan bir yara varsa kemiğe bastırmadan yaraya baskı yapın ve olası bir işlem ihtimaline karşı '
                'bir şey yiyip içmeyin.',
                SOURCES, tuple(flags) or ('grouped',))
    reasons = []
    if context.get('trauma_pain_severity') == 'severe':
        reasons.append('çok şiddetli ağrı')
    if context.get('trauma_crack') == 'var':
        reasons.append('yaralanma anında duyulan çatırtı/kırılma sesi')
    if context.get('trauma_can_walk') == 'yok':
        reasons.append('üzerine basamama veya birkaç adımdan fazla yürüyememe')
    if context.get('trauma_bone_tenderness') == 'var':
        reasons.append('kemik çıkıntısı üzerinde belirgin hassasiyet')
    unclear = context.get('trauma_red_flags') in ('bilmiyorum', 'unknown')
    if not reasons and not unclear:
        return None
    text = []
    if reasons:
        text.append('Bildirdiğiniz ' + ', '.join(reasons) + ' önemli bir uyarı bulgusudur. '
                    'Bu, kırık olduğunu göstermez; ancak sohbete devam ederek beklemeyin, '
                    'gecikmeden (bugün) acil serviste veya bir sağlık kuruluşunda muayene olun.')
    if unclear:
        text.append('Acil uyarı bulguları netleşmedi; bunu yok saymıyorum. Gecikmeden tıbbi değerlendirme alın.')
    if context.get('trauma_can_walk') == 'yok' or context.get('trauma_bone_tenderness') == 'var':
        text.append('Üzerine basabilme ve belirli kemik noktalarındaki hassasiyet, sağlık uzmanlarının muayene sırasında '
                    'röntgen gerekip gerekmediğini değerlendirirken kullandığı ölçütler arasındadır (Ottawa ayak bileği ve '
                    'ayak kuralları). Tek başına röntgen gerektiği anlamına gelmez; kararı muayene eden sağlık uzmanı verir.')
    text.append('Beklerken ayağınıza yük vermemeye çalışın, yukarıda tutun ve havluya sarılı buzu 15–20 dakika uygulayın. '
                'Şekil bozukluğu, uyuşma, soğukluk ya da parmaklarda mavi, gri veya beyaz renk gelişirse 112’yi arayın.')
    refs = SOURCES + ([OTTAWA_SOURCE] if len(text) > 2 else [])
    return ('urgent_assessment', ' '.join(text), refs, tuple(reasons) + (('unclear',) if unclear else ()))


def intro(context):
    site = SITE_NAMES[context['injury_site']]
    text = (f'Yaralanma sonrası {site} ağrısı; burkulma, bağ yaralanması veya kırık gibi farklı durumlarla ilişkili olabilir. '
            'Bu sohbet bunları birbirinden ayıramaz ve kırığı dışlayamaz. Önce birkaç güvenlik sorusu soracağım.')
    if context.get('trauma_pain_severity') == 'high':
        text += ' Ağrınızın çok olduğunu not ettim; şiddetini ayrıca soracağım.'
    return text


def tenderness_text(site):
    if site == 'ankle':
        return ('Ayak bileğinizin iç veya dış yanındaki yuvarlak kemik çıkıntısının arka kenarına ya da ucuna '
                'hafifçe dokunduğunuzda belirgin, noktasal bir hassasiyet var mı? Ağrıyı artıracak şekilde bastırmayın.')
    return ('Ayağınızın dış kenarında, küçük parmağa uzanan kemiğin topuğa yakın ucunda ya da ayağınızın iç tarafında, '
            'orta bölgedeki kemik çıkıntısında hafifçe dokununca belirgin hassasiyet var mı? Ağrıyı artıracak şekilde bastırmayın.')


def next_question(facts, context, urgent_shown=False):
    """The next injury question, safety first; None when nothing is left to ask.

    After urgent advice only the safety question may still be asked: the person
    is already advised to be examined, so routine injury questions stop."""
    if site_unclear(facts, context) and 'trauma_site' not in context:
        return dict(id=None, context_key='trauma_site', question_type='explanation', answer_type='text',
                    text='Hangi bileğinizi incittiniz: ayak bileğinizi mi, el bileğinizi mi?')
    if not active(facts, context):
        return None
    site = context['injury_site']
    # Denying one flag ("uyuşma yok") does not answer the grouped safety question.
    if 'trauma_red_flags' not in context:
        return dict(id=None, context_key='trauma_red_flags', safety=True,
                    text=f'Güvenlik için soruyorum: {SITE_LOCATIVE[site]} belirgin şekil bozukluğu, deriden çıkan kemik '
                         'ya da derin yara, ayakta veya parmaklarda uyuşma, karıncalanma, soğukluk ya da mavi, gri '
                         'veya beyaz renk var mı?')
    if urgent_shown:
        return None
    if context.get('trauma_pain_severity') in (None, 'high'):
        return dict(id=None, context_key='trauma_pain_severity', answer_type='text',
                    text='Ağrınız hafif mi, orta şiddette mi, yoksa çok şiddetli mi?')
    if 'trauma_can_walk' not in context:
        return dict(id=None, context_key='trauma_can_walk',
                    text='Yaralandığınız andan beri ve şu anda, aksayarak da olsa yardımsız dört adım atabiliyor musunuz?')
    if 'trauma_bone_tenderness' not in context:
        return dict(id=None, context_key='trauma_bone_tenderness', text=tenderness_text(site))
    swelling = 'ankle_swelling' if site == 'ankle' else 'foot_or_toe_swelling'
    if swelling not in facts:
        return dict(id=swelling, text=f'{SITE_LOCATIVE[site].capitalize()} şişlik var mı?')
    if 'bruising' not in facts:
        return dict(id='bruising', text=f'{SITE_LOCATIVE[site].capitalize()} morarma var mı?')
    return None


def self_care():
    return ('Şu anda acil bir uyarı bulgusu bildirmediniz. NHS’nin burkulma ve zorlanma önerilerine göre ilk 2–3 gün '
            'bölgeyi koruyup dinlendirin, havluya sarılı buzu 2–3 saatte bir en fazla 20 dakika uygulayın, gündüz '
            'bandajla destekleyin ve mümkün olduğunca yastıkla yukarıda tutun. İlk birkaç gün sıcak uygulama, alkol ve '
            'masajdan; 8 haftaya kadar koşu ve zorlayıcı egzersizden kaçının. Ağrı kesici kullanımı için eczacınıza danışın. '
            'Ağrı çok artarsa, şişlik veya morarma büyürse, hiç basamaz ya da birkaç adımdan fazla yürüyemez hale gelirseniz, '
            'ateş veya üşüme olursa ya da kendi bakımınızla düzelmezse sağlık kuruluşuna başvurun. '
            'Bu öneriler kırığı veya bağ yaralanmasını dışlamaz.')


def candidate_note():
    return 'Burkulma veya zorlanma olasılığı, kırık veya bağ yaralanmasını dışlamaz; şüphede muayene gerekir.'


def fallback():
    """Safe routing for an injury report whose details could not be parsed."""
    return ('Yaralanmanız için geçmiş olsun. Şekil bozukluğu, deriden çıkan kemik, durmayan kanama, uyuşma, '
            'soğukluk ya da mavi/gri renk değişikliği varsa veya başınızı çarptıktan sonra bilinç kaybı, kusma ya da '
            'bilinç bulanıklığı olduysa hemen 112’yi arayın. Bunlar yoksa nerenizi ve nasıl incittiğinizi yazar mısınız? '
            'Örneğin “düştüm, ayak bileğim şişti”. Şu an ayak bileği ve ayak yaralanmalarını ayrıntılı değerlendirebiliyorum.')
