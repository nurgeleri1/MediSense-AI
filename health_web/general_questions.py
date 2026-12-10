"""Site-appropriate general questions when no catalog candidate is supported (2026-12-08, round 5).

A complaint such as "dizim ağrıyor" or "kolum şişti" may match no source-supported candidate
yet; the chat must not then finish without asking anything. These few yes/no questions ask
about ordinary findings of the same body area (swelling, redness/warmth, injury, morning
stiffness, movement). A "yes" becomes a reported symptom and the normal source-supported
flow takes over; nothing is assumed or scored here. Each token's source is the catalog rule
that already documents it.
"""
import re
try:
    from .symptom_compatibility import knowledge, reference
    from .labels import LABELS
except ImportError:
    from symptom_compatibility import knowledge, reference
    from labels import LABELS

LIMIT = 3  # general questions per chat; they never replace safety questions

GROUPS = [
    ('locomotor',
     re.compile(r'^(?:knee|elbow|wrist|ankle|hip|shoulder|arm|leg|hand_or_finger|foot_or_toe|joint|back|neck)_'
                r'(?:pain|swelling|stiffness)$|^(?:swollen_legs|swelling_joints|wrist_mass|hand_mass)$'),
     [('swelling_joints', 'Ağrıyan eklemde veya bölgede şişlik var mı?'),
      ('joint_warmth', 'O bölgede kızarıklık, sıcaklık veya dokununca hassasiyet var mı?'),
      ('recent_injury', 'Yakınmanızdan önce o bölgede düşme, çarpma veya zorlanma oldu mu?'),
      ('morning_joint_stiffness', 'Sabahları o eklemde belirgin bir tutukluk oluyor mu?'),
      ('pain_worse_movement', 'Ağrı o bölgeyi hareket ettirdikçe artıyor mu?')]),
    ('skin',
     re.compile(r'^(?:skin_\w+|itching|blisters|bruising|jaw_swelling|facial_swelling|neck_swelling|arm_swelling)$'),
     [('skin_redness', 'O bölgede kızarıklık var mı?'),
      ('itching', 'Kaşıntı var mı?'),
      ('fever', 'Ateşiniz var mı?'),
      ('recent_injury', 'Yakınmanızdan önce o bölgede çarpma veya yaralanma oldu mu?')]),
    ('eye',
     re.compile(r'^(?:pain_in_eye|swollen_eye|bleeding_from_eye|itchy_eyelid|eyelid_\w+)$'),
     [('redness_of_eyes', 'Gözünüzde kızarıklık var mı?'),
      ('eye_discharge', 'Gözde akıntı veya çapak var mı?'),
      ('blurred_vision', 'Görmenizde bulanıklık var mı?')]),
    ('ear',
     re.compile(r'^(?:redness_in_ear|bleeding_from_ear|ear_\w+|plugged_ear)$'),
     [('ear_pain', 'Kulak ağrısı var mı?'),
      ('ear_discharge', 'Kulaktan akıntı geliyor mu?'),
      ('hearing_difficulty', 'İşitmenizde azalma var mı?')]),
]


# Key questions (scenario ⚖ items, 2026-12-08): asked once before the result whenever the
# reported complaint is present and the answer is unknown, even if the catalog shortlist alone
# would not change. Fever and breathlessness separate a chest infection from a simple cough;
# heartburn the reflux/indigestion group; blood in urine an uncomplicated urinary infection;
# eyelid pain a stye from a chalazion.
FAMILIES = {
    'fever': ('fever', 'high_fever', 'mild_fever'),
    'breathlessness': ('breathlessness', 'shortness_of_breath', 'difficulty_breathing', 'severe_difficulty_breathing'),
    'heartburn': ('heartburn', 'regurgitation', 'acidity'),
    'blood_in_urine': ('blood_in_urine',),
    'eyelid_pain': ('eyelid_pain', 'pain_in_eye'),
}
KEY = {
    'cough': ('fever', 'breathlessness'), 'sputum': ('fever', 'breathlessness'),
    'runny_nose': ('fever',), 'sneezing': ('fever',), 'blocked_nose': ('fever',),
    'stomach_pain': ('heartburn',), 'bloating': ('heartburn',),
    'burning_micturition': ('blood_in_urine',), 'painful_urination': ('blood_in_urine',),
    'eyelid_swelling': ('eyelid_pain',),
}
KEY_TEXT = {'breathlessness': 'Nefes darlığınız var mı?', 'heartburn': 'Göğsünüzde yanma veya ağzınıza ekşi su gelmesi oluyor mu?',
            'blood_in_urine': 'İdrarınızda kan görüyor musunuz?', 'eyelid_pain': 'Göz kapağınızda ağrı var mı?'}


def key_questions(facts, triage, asked):
    known = set(facts) | set(triage)
    result = []
    for symptom, wanted in KEY.items():
        # Only for a complaint the user reported, not one confirmed in answer to a question.
        if facts.get(symptom) != 'var' or symptom in asked:
            continue
        for token in wanted:
            if any(t in known or t in asked for t in FAMILIES[token]) or token not in LABELS:
                continue
            if any(q['symptom'] == token for q in result):
                continue
            result.append(dict(symptom=token, text=KEY_TEXT.get(token) or (LABELS[token] + ' var mı?'),
                               sources=_sources(token), key=True, related_conditions=[],
                               reason='Bu yakınmada her zaman sorulan temel bir sorudur; tek başına tanı koydurmaz.'))
    return result


def anatomy_question(audit, facts, context, asked):
    """Prostate-anatomy question, only when a sex-specific candidate is held back by exactly that
    anchor and rests on at least two reported symptoms; never when the user stated their sex
    ("kadınım" / "erkeğim") or the question was already asked."""
    if context.get('sex') or 'prostate_context' in facts or 'prostate_context' in asked:
        return None
    for record in audit[:8]:
        if (record.get('compatibility') == 'needs_clarification'
                and record.get('missing_discriminators') == ['prostate_context']
                and len(record.get('matched_symptoms', [])) >= 2):
            return dict(symptom='prostate_context', text='Erkek misiniz?',
                        sources=record.get('sources', []), key=True, related_conditions=[record.get('display_name')],
                        reason='Adaylardan biri yalnız prostatı olan kişilerde görüldüğü için sorulur; tek başına tanı koydurmaz.')
    return None


def question_text_for(token):
    try:
        from .followup_prompts import question_text
    except ImportError:
        from followup_prompts import question_text
    return question_text(token, LABELS)


def _sources(token):
    for rule in knowledge()['rules']:
        if token in rule.get('questions', []) + rule.get('support', []):
            return [reference(rule)]
    return []


def pick(facts, triage, asked):
    """Next general questions for the reported body areas; [] once LIMIT were asked."""
    positive = [t for t, v in facts.items() if v == 'var']
    groups = [g for g in GROUPS if any(g[1].match(t) for t in positive)]
    known = set(facts) | set(triage)
    already = sum(1 for g in GROUPS for token, _ in g[2] if token in asked)
    if already >= LIMIT:
        return []
    result = []
    for name, _, items in groups:
        for token, text in items:
            if token in known or token in asked or token not in LABELS:
                continue
            if any(q['symptom'] == token for q in result):
                continue
            result.append(dict(symptom=token, text=text, sources=_sources(token), general=True,
                               related_conditions=[],
                               reason='Yakınmanızın olduğu bölgeyle ilgili genel bir sorudur; tek başına tanı koydurmaz.'))
    return result


# 2026-12-09: "anlayamadım, biraz açar mısınız" for a symptom-like message that no pattern
# recognised. Questions about the body area the message names (first match per area, at most two
# areas), then onset; nothing is recorded or guessed from the message itself.
REGIONS = [
    # A skin finding is asked about as skin wherever it is ("karnında kabarcıklar", "kulağımın arkasında yumru").
    ('lezyon', re.compile(r'\b(?:kabarcik\w*|kabarik\w*|sivilce\w*|leke\w*|yumru\w*|kabuk\w*|dokuntu\w*|benler\w*|'
                          r'deri altinda|yara\w*|pul\w*|kepek\w*|kel\b|sacsiz\w*)'),
     'Bu oluşum ya da lekede kızarıklık, kaşıntı, ağrı, akıntı veya kabuklanma var mı? Ne büyüklükte, sayısı veya '
     'boyutu artıyor mu?'),
    ('gogus', re.compile(r'\b(?:gogs\w*|gogus\w*|kalb\w*)'),
     'Göğsünüzde ağrı, baskı, yanma ya da nefes darlığı var mı? Göğüs ağrısı veya baskısı kola, çeneye '
     'yayılıyorsa ya da terleme eşlik ediyorsa hemen 112’yi arayın.'),
    ('karin', re.compile(r'\b(?:karn\w*|karin|mide\w*|bagirsa\w*|gobe\w*)'),
     'Karnınızda ağrı, kramp, şişkinlik ya da yanma mı var? Bulantı, kusma, ishal veya kabızlık eşlik ediyor mu?'),
    ('sacli_deri', re.compile(r'\b(?:kafa\w*|sac(?:im|i|imda|inda|imin|larim\w*|lari\w*)|bas(?:im|i|imda|inda))\b'),
     'Başınızda ağrı ya da baş dönmesi mi var, yoksa saçlı deride kaşıntı, pullanma, kızarıklık veya saç '
     'dökülmesi gibi bir değişiklik mi?'),
    ('goz', re.compile(r'\bgoz\w*'),
     'Gözünüzde ağrı, kızarıklık, kaşıntı, akıntı ya da görmenizde bir değişiklik var mı?'),
    ('kulak', re.compile(r'\b(?:kulag\w*|kulak\w*)'),
     'Kulağınızda ağrı, akıntı, tıkanma, çınlama ya da işitmede azalma var mı?'),
    ('bas_boyun', re.compile(r'\b(?:burn\w*|burun|agz\w*|dis\w*|dil(?:im|i)|bogaz\w*|boyn\w*|ense\w*|dudag\w*|cene\w*)'),
     'O bölgede ağrı, şişlik, tıkanıklık, akıntı, yara ya da yutkunurken zorlanma var mı?'),
    ('idrar_genital', re.compile(r'\b(?:idrar\w*|cis\w*|kasig\w*|kasik\w*|genital\w*|makat\w*|popo\w*)'),
     'İdrar yaparken yanma, sık idrara çıkma, idrarda kan ya da o bölgede ağrı, şişlik veya kaşıntı var mı?'),
    ('sirt_bel', re.compile(r'\b(?:sirt\w*|bel(?:im|i|imde|inde))\b'),
     'Sırtınızda veya belinizde ağrı ya da tutulma var mı? Ağrı bacağınıza yayılıyor mu, bacaklarda uyuşma var mı?'),
    ('uzuv', re.compile(r'\b(?:kol(?:um|u|umda|unda|lar\w*)|el(?:im|i|imde|inde|ler\w*)|parmag\w*|parmak\w*|bacag\w*|'
                        r'bacak\w*|ayag\w*|ayak\w*|diz\w*|omz\w*|omuz\w*|kalca\w*|bileg\w*|bilek\w*|dirse\w*|eklem\w*)'),
     'O bölgede ağrı, şişlik, kızarıklık, uyuşma, güçsüzlük ya da hareket kısıtlılığı var mı? Öncesinde düşme, '
     'çarpma veya zorlanma oldu mu?'),
    ('cilt', re.compile(r'\b(?:cild\w*|cilt\w*|deri\w*|vucud\w*|leke\w*|sivilce\w*|yara\w*|tirnag\w*|tirnak\w*)'),
     'Ciltte kızarıklık, kaşıntı, döküntü, pullanma, şişlik ya da renk değişikliği var mı? Ne büyüklükte ve '
     'büyüyor mu?'),
]
GENERAL_PROMPT = ('Ne hissettiğinizi (ağrı, yanma, kaşıntı, şişlik, uyuşma gibi) ve vücudunuzun neresinde '
                  'olduğunu yazabilir misiniz?')
ONSET_PROMPT = 'Ne zamandır sürüyor; aniden mi başladı, yavaş yavaş mı?'
CLARIFY_INTRO = 'Anlattığınızı tam anlayamadım; biraz açar mısınız?'
CLARIFY_SAFETY = ('Yakınma aniden başladıysa, çok şiddetliyse veya sizi endişelendiriyorsa sağlık uzmanına başvurun; '
                  'nefes darlığı, bilinç bulanıklığı ya da şiddetli göğüs ağrısı varsa 112’yi arayın.')


def region_questions(normalized):
    """Body-area questions for a folded message (at most two areas), then the onset question."""
    found = [text for _, pattern, text in REGIONS if pattern.search(normalized)][:2]
    return (found or [GENERAL_PROMPT]) + [ONSET_PROMPT]


def clarify_text(normalized):
    """(message text, question text) for an unrecognised symptom-like message."""
    questions = region_questions(normalized)
    question = ' '.join(questions)
    text = CLARIFY_INTRO + '\n' + '\n'.join('• ' + q for q in questions) + '\n\n' + CLARIFY_SAFETY
    return text, question
