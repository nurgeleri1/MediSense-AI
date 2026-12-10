"""Conservative local routing; educational questions never become model facts."""
import re
try:
    from .turkish_nlp import fold
    from .medical_information import knowledge, description, source
    from .condition_catalog import entries as catalog_entries, description as catalog_description
    from .source_links import unique_sources
    from .web_safety import STROKE_SOURCE
except ImportError:
    from turkish_nlp import fold
    from medical_information import knowledge, description, source
    from condition_catalog import entries as catalog_entries, description as catalog_description
    from source_links import unique_sources
    from web_safety import STROKE_SOURCE

REFUSAL = 'Ben yalnızca sağlık konularında yardımcı olabilen bir sağlık asistanıyım. Bu konu benim alanım değil.'
# A bare closing reply ("Hayır", "Yok", "Teşekkürler") after a completed assessment
# means "nothing else"; it is not context for a complaint. Whole message only:
# "hayır ama ateşim yükseldi" carries a symptom and is processed normally.
CLOSING = re.compile(r'(?:(?:hayir|yok|hayir yok|baska yok|baska (?:bir )?(?:sey|yakinmam|sikayetim) yok|'
                     r'yok baska|tamam|anladim)(?:,? (?:tesekkurler|tesekkur ederim|sagol|sag ol))?|'
                     r'tesekkurler|tesekkur ederim|cok tesekkurler|sagol|sag ol)')
CLOSING_REPLY = ('Anladım. Değerlendirme tamamlandı; önceki sonuç ve öneriler geçerli. '
                 'Yeni bir belirti olursa yazabilirsiniz.')
# Trigger/onset context for a complaint already in the conversation
# ("Dışarı çıktığımda artıyor"): processed normally so it is kept, never a fallback.
TRIGGER_CONTEXT = {'worse_at_night', 'worse_after_meals', 'exertional', 'outdoor_trigger',
                   'frequent_bowel_movements', 'positional_trigger', 'sudden_start',
                   'lying_trigger', 'morning_pattern', 'night_pattern'}
# A first-person body site with a complaint verb that no symptom pattern recognised
# ("Kulağım uğulduyor", "Tırnaklarım kırılıyor"): a health complaint to clarify,
# never "not my field". Nothing is guessed or mapped to a symptom.
BODY_COMPLAINT = re.compile(
    r'\b(?:kulag(?:im|imda|imin)|kulaklarim\w*|tirnag(?:im)\w*|tirnaklarim\w*|dis(?:im|imde|lerim)\w*|'
    r'diz(?:im|imde|lerim)\w*|omz(?:um|umda)|omuzlarim\w*|sirtim\w*|belim\w*|boynum\w*|goz(?:um|lerim)\w*|'
    r'burnum\w*|bogazim\w*|karnim\w*|midem\w*|basim\w*|kafam\w*|kolum\w*|kollarim\w*|bacag(?:im|imda)|'
    r'bacaklarim\w*|ayag(?:im|imda)|ayaklarim\w*|elim\w*|ellerim\w*|parmag(?:im|imda|larim)\w*|gogsum\w*|'
    r'kalbim\w*|cildim\w*|derim\w*|saclarim\w*|dudag(?:im|larim)\w*|dilim\w*|agzim\w*|kasig(?:im|imda)|'
    r'kalcam\w*|bilegim\w*|yuzum\w*|vucudum\w*)\b[^.!?]*?\b\w+(?:iyor|uyor|yor|yorum|di|du|ti|tu|mis|mus)\b')
UNRECOGNIZED_COMPLAINT = ('Anlattığınız yakınmayı henüz tanıdığım bir belirtiyle güvenle eşleştiremedim. '
                          'Aynı yakınmayı başka sözcüklerle veya eşlik eden belirtilerle anlatabilir misiniz? '
                          'Yakınma ani başladıysa, çok şiddetliyse veya sizi endişelendiriyorsa sağlık uzmanına başvurun.')
# 2026-12-09: a message that looks like a symptom report (the speaker or their child + a body site or
# a bodily sensation, and not phrased as a question) is never answered with the general-information
# fallback; it gets "anlayamadım, biraz açar mısınız" with questions about the named body area.
# Real questions ("X nedir?", "Y yapar mı?") keep the information path.
QUESTION_FORM = re.compile(r'\?|\b(?:nedir|nelerdir|ne demek\w*|nasil|neden|niye|nicin|hangi\w*|kac|ne zaman|'
                           r'ne olabilir|ne yapmali\w*|ne yapabilirim|ne iyi gelir|mi|mu|midir|mudur|misin|musun|'
                           r'miyim|muyum|miyiz|muyuz|misiniz|musunuz)\b')
OWN = re.compile(r'\b(?:ben|bende|benim|bana|kendimi|kendim)\b|\b\w{2,}(?:iyorum|uyorum|yorum|dim|dum|tim|tum)\b|'
                 r'\b(?:cocug|oglum|kizim|bebeg|bebek|torun)\w*')
BODY = re.compile(r'\b(?:bas(?:im|i|imda|inda|imin|inin)|kafa\w*|goz\w*|kulag\w*|kulak\w*|burn(?:um|u|umda|unda)|'
                  r'agz\w*|dis(?:im|i|lerim|leri|imde|inde)|dil(?:im|i)|bogaz\w*|boyn\w*|ense\w*|gogs\w*|gogus\w*|'
                  r'kalb\w*|karn\w*|karin|mide\w*|bagirsa\w*|sirt\w*|bel(?:im|i|imde|inde)|kol(?:um|u|umda|unda|lar\w*)|'
                  r'el(?:im|i|imde|inde|ler\w*)|parmag\w*|parmak\w*|bacag\w*|bacak\w*|ayag\w*|ayak\w*|'
                  r'diz(?:im|i|imde|inde|ler\w*)|omz\w*|omuz\w*|kalca\w*|kasig\w*|kasik\w*|cild\w*|cilt\w*|derim\w*|'
                  r'derisi\w*|vucud\w*|sac(?:im|i|imda|inda|imin|larim\w*|lari\w*)|tirnag\w*|tirnak\w*|idrar\w*|'
                  r'diski\w*|kaka\w*|popo\w*|makat\w*|yuz(?:um|u|umde|unde)|dudag\w*|cene(?:m|si)\w*|bileg\w*|'
                  r'bilek\w*|dirsek\w*|dirseg\w*)\b')
SENSATION = re.compile(r'\b(?:agri\w*|aci(?:yor|di)\w*|sizi\w*|sizl\w*|yan(?:iyor|ma)\w*|kasin\w*|sis(?:ti|iyor|lik|mis)\w*|'
                       r'uyus\w*|karincalan\w*|zonkl\w*|ates\w*|oksur\w*|halsiz\w*|bulan\w*|tuhaf\w*|garip\w*|his\w*|'
                       r'rahatsiz\w*|kizar\w*|leke\w*|sivilce\w*|yara\w*|morar\w*|kan(?:iyor|adi|ama)\w*|akinti\w*|'
                       r'dokul\w*|kepek\w*|ishal\w*|kabiz\w*|nefes\w*|terl\w*|titr\w*|usu\w*|yorgun\w*)\b')


def symptom_report(normalized):
    """The message reads like a report of the speaker's (or their child's) complaint, not a question."""
    if QUESTION_FORM.search(normalized):
        return False
    sites = [m.group(0) for m in BODY.finditer(normalized)]
    # "kafam", "karnımda", "gözlerim": a first-person possessive body word is itself an own report.
    own_site = any(re.search(r'm(?:da|de|in|dan|den)?$', s) for s in sites)
    return bool(own_site or (OWN.search(normalized) and (sites or SENSATION.search(normalized))))


ALIASES = {
    'Influenza': ['grip'], 'Common Cold': ['soğuk algınlığı'],
    'Migraine': ['migren'], 'Acute sinusitis': ['sinüzit'],
    'COVID-19': ['covid', 'koronavirüs'], 'Acute bronchitis': ['bronşit'],
    'Pharyngitis': ['farenjit'], 'Tonsillitis': ['tonsillit', 'bademcik iltihabı'],
    'Pneumonia': ['zatürre'], 'Bronchial Asthma': ['astım'],
    'Panic attack': ['panik atak'], 'Panic disorder': ['panik bozukluğu'],
    'Allergic rhinitis': ['alerjik rinit'],
    'Tension-type headache': ['gerilim tipi baş ağrısı'],
    'Foodborne illness': ['gıda zehirlenmesi'],
}
HEALTH = re.compile(r'\b(?:saglik\w*|hastali\w*|hastalik\w*|belirti\w*|doktor\w*|ilac\w*|asi|asilar\w*|beslen\w*|uyku\w*|egzersiz\w*|vitamin\w*|gebelik\w*|hamile\w*|adet|ruh\w*|psikoloj\w*|stres\w*|diyabet\w*|kanser\w*|tansiyon\w*|alerji\w*|enfeksiyon\w*|tedavi\w*|agri\w*|ates\w*|oksur\w*|icimde|bogazim\w*|vucudum\w*|kalbim\w*|basim\w*|his\w*|pirl?pir\w*|panik\w*|sivi\w*|cilt\w*|cild\w*|deri|derim\w*|deride|derisi\w*|dokuntu\w*|kasin\w*|kizarik\w*|kizari(?:yor|di)\w*)\b')
# Injury words that the symptom extractor could not map. "Kırıklık" (malaise),
# "ateşim düşmedi" and "kalp çarpması" are deliberately not matched.
TRAUMA = re.compile(r'\b(?:kirik(?!li)\w*|kirildi\w*|kirdim|kirilmis\w*|catlak\w*|burk\w*|incin\w*|incit\w*|'
                    r'sakat\w*|yaralan\w*|dustum|dusup|dustugum\w*|carptim|travma\w*|ezildi\w*)\b')
# Stock vocabulary must not match sensory verbs: "hissediyorum", "hissetmiyorum".
OFF_TOPIC = re.compile(r'\b(?:futbol\w*|mac|borsa\w*|bitcoin\w*|hisse(?:ler\w*|si(?:ni|ne|nde|nden)?|nin|yi|ye|de|den|m|miz|niz)?|python|javascript|kod yaz|programlama|hava durumu|baskent\w*|cumhurbaskani|secim\w*|siir yaz|yemek tarifi|film oner\w*|matematik)\b')


def named_conditions(text):
    normalized = fold(text)
    # Resolve sourced stroke education through the same named-condition path
    # as other diseases, including Turkish suffixes and apostrophe spellings.
    stroke=[]
    if (re.search(r"\b(?:inme(?:['’]?(?:nin|yi|ye|de|den))?|stroke)\b",normalized)
            and re.search(r'\b(?:belirti\w*|uyari\w*|nedir|ne demek|hakkinda|anlat|acikla)\b',normalized)):
        stroke=['Stroke']
    old = [key for key in knowledge()['conditions'] if any(
        re.search(r'(?<!\w)' + re.escape(fold(name)) + r'(?!\w)', normalized)
        for name in [key] + ALIASES.get(key, []))]
    if old:return stroke+old
    return stroke+[key for key,item in catalog_entries().items() if item.get('verification_status')=='verified' and any(
        re.search(r'(?<!\w)'+re.escape(fold(name))+r'(?!\w)',normalized)
        for name in (key,item['display_name']))]


def route(text, parsed, chat):
    normalized = fold(text)
    named = named_conditions(text)
    if OFF_TOPIC.search(normalized):
        return 'out_of_scope', []
    if parsed['facts'] or parsed['triage']:
        return None, []
    if parsed['durations'] and chat['facts']:
        return None, []
    # An unparsed elaboration of a pending answer needs clarification, not the
    # general-knowledge fallback. Never guess which symptom its words describe.
    if (chat.get('pending') and not named
            and not re.search(r'\b(?:nedir|ne demek|nasil|neden|hakkinda)\b',normalized)
            and re.match(r'^(?:evet|hayir|emin degilim|bilmiyorum)\b',normalized)):
        return 'followup_clarification', []
    # Completed assessment, no open question, only a closing phrase: acknowledge
    # instead of asking which complaint the word belongs to (or greeting again).
    if (chat['facts'] and chat.get('finalized') and not chat.get('pending')
            and CLOSING.fullmatch(normalized.strip(' .!?'))):
        return 'closing', []
    if named:
        return 'information', named
    # Unparsed injury report: safe trauma routing instead of the generic fallback.
    if TRAUMA.search(normalized) and not re.search(r'\b(?:nedir|ne demek|hakkinda)\b', normalized):
        return 'trauma_guidance', []
    if re.search(r'\b(?:icimde|garip bir his|tarif edemedigim|yeni bir sey soyleyemiyorum)\b',normalized):
        return 'clarification', []
    if chat['facts'] and set(parsed['context']) & TRIGGER_CONTEXT:
        return None, []
    if BODY_COMPLAINT.search(normalized):
        return 'unrecognized_complaint', []
    # A symptom-like statement that no pattern recognised: ask, never the information fallback.
    if symptom_report(normalized) and not parsed['clarifications']:
        return 'unrecognized_complaint', []
    if chat['facts'] and not OFF_TOPIC.search(normalized) and re.search(
            r'\b(?:ne yapmaliyim|ne yapabilirim|neler yap|bu durum|bu hastalik|nedir|ne demek|bakim oner|nasil iyilesirim)\b', normalized):
        return None, []
    if HEALTH.search(normalized) or parsed['clarifications'] or parsed['context'] or re.search(
            r'\b(?:su ic\w*|sigara\w*|alkol\w*|kilo\w*|diyet\w*|protein\w*|kalori\w*|kolesterol\w*|kan tahlil\w*|check up|menopoz\w*|emzir\w*|depresyon\w*|anksiyete\w*|dis sagligi|dis agrisi|spor\w*)\b',normalized):
        return 'health_information', []
    if parsed['greeting']:
        return 'greeting', []
    if OFF_TOPIC.search(normalized):
        return 'out_of_scope', []
    if chat['facts'] and (parsed['recall'] or re.search(
            r'\b(?:ne yapmaliyim|ne yapabilirim|neler yap|bu durum|bu hastalik|nedir|ne demek)\b', normalized)):
        return None, []
    # Within an ongoing symptom conversation an unparsed short reply ("Orta",
    # "Hafif") is likely context for a reported complaint; ask, never refuse.
    # Explicit off-topic requests were already refused above.
    if chat['facts']:
        return 'context_clarification', []
    return 'out_of_scope', []


def educational(diseases):
    parts, refs = [], []
    for disease in diseases[:3]:
        if disease=='Stroke':
            # Reuse the warning signs and official source already recorded by
            # the stroke safety flow; this is not an active emergency status.
            parts.append('İnmenin uyarı belirtileri arasında yüzün bir tarafında uyuşma veya düşme, '
                         'tek taraflı kol ya da bacak güçsüzlüğü ve ani konuşma bozukluğu bulunur. '
                         'Konuşmakta veya kelimeleri söylemekte zorlanma da görülebilir.')
            parts.append('Bu belirtiler sizde veya bir başkasında şu anda varsa hemen 112’yi arayın. '
                         'Belirtiler geçmiş olsa bile beklemeyin; kendiniz araç kullanmayın.')
            refs.append(STROKE_SOURCE)
            continue
        entry = knowledge()['conditions'].get(disease,{})
        summary, sources = description(disease)
        if not summary:summary,sources=catalog_description(disease)
        if not summary:
            parts.append('Bu hastalık için doğrulanmış açıklama kayıtlı değil.')
            continue
        parts.append(summary)
        care = entry.get('care')
        parts.append('Neler yapabilirsiniz? ' + (care or
            'Bu durum için kayıtlı, kaynakla kontrol edilmiş bir evde bakım önerim yok; sağlık uzmanına danışın.'))
        parts.append('Ne zaman doktora başvurmalı? ' + entry.get('doctor',
            'Bu durum için kaynaklı başvuru ölçütü kayıtlı değil; kişisel değerlendirme için doktora danışın.'))
        refs.extend(sources)
    parts.append('Bu genel bilgi, sizde bu hastalık olduğunu göstermez.')
    return '\n\n'.join(parts), refs


def record(chat, text, status, answer, refs=()):
    message = dict(role='assistant', text=answer, status=status, candidates=[], questions=[],
                   safety_pending=False, is_diagnosis=False, narrative_candidates=True,
                   sources=unique_sources(refs), result_updated=False)
    chat['messages'].extend([dict(role='user', text=text), message])
    return message
