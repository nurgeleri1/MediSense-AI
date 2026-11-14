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
    if named:
        return 'information', named
    if re.search(r'\b(?:icimde|garip bir his|tarif edemedigim|yeni bir sey soyleyemiyorum)\b',normalized):
        return 'clarification', []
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
