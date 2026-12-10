"""Grouped first-turn red-flag questions; triage only, never model features.

One question per symptom group, asked on the first turn the group appears, never counted
in the five follow-ups, and the assessment cannot complete before it is answered:
- dizziness (also the blood-sugar red flags: the former hypo_red_flags question is merged
  here; the answer is copied to triage['hypo_red_flags']);
- fever (or a stiff neck reported without fever);
- diarrhoea / vomiting.

Sources opened and compared on 2026-12-08 (NHS Fainting, Diarrhoea and vomiting):
- NHS Fainting: call 999 after fainting with chest pain or palpitations, difficulty with
  speech or movement, or incomplete recovery.
- NHS Stroke symptoms, NHS Chest pain (existing project sources).
- NHS Meningitis and Sepsis: fever with a stiff neck, a rash that does not fade under a
  glass, confusion or drowsiness, breathing difficulty, severe headache -> 999.
- NHS Diarrhoea and vomiting: urgent same-day help when fluids cannot be kept down, signs
  of dehydration (passing little urine, dizziness on standing), bloody diarrhoea, high fever
  or severe/persistent tummy pain; vomiting blood is handled as 112 by red_flags.py, black
  stool as "bugün acil servis" alone and as 112 with dizziness, fainting or vomiting blood.
The NHS Dizziness page (opened 2026-12-08) lists these signs only under "See a GP"; it is
not the source of any 112 rule here. The urgent wording comes from the NHS Fainting, Stroke
and Chest pain pages above (documentation update only, round 6; behaviour unchanged).
"""
import re
try:
    from .web_safety import STROKE_SOURCE, SOURCES as CHEST_AND_OTHER_SOURCES
    from .red_flags import (MENINGITIS_SOURCE, SEPSIS_SOURCE, urgent_today_text, CAUDA_SOURCE, BACK_SOURCE,
                            DVT_SOURCE, SUICIDE_SOURCE)
except ImportError:
    from web_safety import STROKE_SOURCE, SOURCES as CHEST_AND_OTHER_SOURCES
    from red_flags import (MENINGITIS_SOURCE, SEPSIS_SOURCE, urgent_today_text, CAUDA_SOURCE, BACK_SOURCE,
                           DVT_SOURCE, SUICIDE_SOURCE)

KEY = 'dizziness_red_flags'
FEVER_KEY = 'fever_red_flags'
GI_KEY = 'gi_red_flags'
# 2026-12-08 (user decisions): unsided limb/face numbness, saddle numbness without back pain,
# one-leg swelling with pain/warmth (DVT) and low mood / loss of interest (self-harm thoughts).
NUMB_KEY = 'numbness_red_flags'
CAUDA_KEY = 'saddle_red_flags'
DVT_KEY = 'leg_clot_red_flags'
MOOD_KEY = 'self_harm_thoughts'
KEYS = (KEY, FEVER_KEY, GI_KEY, NUMB_KEY, CAUDA_KEY, DVT_KEY, MOOD_KEY)
NUMB_QUESTION = ('Uyuşma aniden mi başladı? Ya da yüzünüzde kayma, konuşmada güçlük veya aynı tarafta kolunuzda '
                 'ya da bacağınızda güçsüzlük var mı?')
CAUDA_QUESTION = ('Bu uyuşmayla birlikte bel ağrısı, iki bacakta uyuşma veya güçsüzlük, ya da idrarı veya dışkıyı '
                  'tutamama veya yapamama var mı?')
DVT_QUESTION = ('Tek bacakta ağrılı, sıcak şişlik bacakta pıhtı (derin ven trombozu) belirtisi olabilir. Bununla '
                'birlikte nefes darlığı, göğüs ağrısı ya da öksürükle kan gelmesi var mı?')
MOOD_QUESTION = ('Bunları paylaştığınız için teşekkür ederim. İnsan kendini uzun süre böyle hissettiğinde bazen '
                 'kendine zarar vermeyi ya da yaşamak istememeyi düşünebiliyor. Sizin aklınızdan da böyle '
                 'düşünceler geçiyor mu?')
NUMB_EMERGENCY_MESSAGE = ('Uyuşmanın aniden başlaması ya da yüzde kayma, konuşma güçlüğü veya aynı tarafta '
                          'güçsüzlük eşlik etmesi inmenin belirtisi olabilir. Hemen 112’yi arayın; belirtiler geçse '
                          'bile beklemeyin. Kendiniz araç kullanmayın ve bu sohbetin sonucunu beklemeyin. Bu bir '
                          'tanı değildir.')
CAUDA_EMERGENCY_MESSAGE = ('Kasık veya makat çevresindeki uyuşmaya bel ağrısı, iki bacakta uyuşma veya güçsüzlük '
                           'ya da idrar veya dışkı kontrolünde sorun eşlik ediyorsa sinir köklerinin sıkışması '
                           '(kauda ekina sendromu) gibi acil bir durum olabilir. Hemen 112’yi arayın veya acil '
                           'servise gidin; sohbetin sonucunu beklemeyin. Bu bir tanı değildir.')
DVT_EMERGENCY_MESSAGE = ('Tek bacakta ağrılı şişliğe nefes darlığı, göğüs ağrısı veya kan tükürme eşlik ediyorsa '
                         'pıhtının akciğere gitmesi gibi acil bir durum olabilir. Hemen 112’yi arayın; sohbetin '
                         'sonucunu beklemeyin. Bu bir tanı değildir.')
NUMB_UNRESOLVED_NOTE = ('Uyuşmanın nasıl başladığından emin olmadığınızı belirttiniz. Aniden başladıysa ya da yüzde '
                        'kayma, konuşma güçlüğü veya güçsüzlük eklenirse hemen 112’yi arayın.')
CAUDA_UNRESOLVED_NOTE = ('Bel ağrısı, iki bacakta uyuşma veya güçsüzlük, idrar ya da dışkı kontrolünde sorun '
                         'olursa hemen 112’yi arayın veya acil servise gidin.')
DVT_NOTE = ('Tek bacakta ağrılı, sıcak şişlik bacakta pıhtı (derin ven trombozu) belirtisi olabilir; bugün bir '
            'doktora veya acil servise başvurun. Nefes darlığı, göğüs ağrısı veya kan tükürme olursa 112’yi arayın.')
MOOD_UNRESOLVED_NOTE = ('Kendinize zarar verme düşünceleriniz olursa ya da kendinizi güvende hissetmezseniz lütfen '
                        'hemen 112’yi arayın ve güvendiğiniz birine ulaşın. Bu duyguları bir doktorla konuşmak da '
                        'iyi gelebilir.')
MOOD_FACTS = ('loss_of_interest', 'persistent_low_mood', 'depression')
QUESTION = ('Baş dönmesiyle birlikte bayılma, göğüs ağrısı, konuşmada güçlük, yüzünüzde, kolunuzda veya '
            'bacağınızda tek taraflı uyuşma ya da güçsüzlük veya bilinç bulanıklığı var mı?')
FEVER_QUESTION = ('Ateşle birlikte ense sertliği (başınızı öne eğememe), bastırınca solmayan döküntü, bilinç '
                  'bulanıklığı veya aşırı uyku hali, nefes darlığı ya da şiddetli baş ağrısı var mı?')
GI_QUESTION = ('İshal veya kusmayla birlikte şunlardan biri var mı: içtiğiniz sıvıları tutamama, idrarın çok '
               'azalması veya ayağa kalkınca baş dönmesi, dışkıda kan, yüksek ateş, şiddetli ya da geçmeyen karın ağrısı?')
FAINTING_SOURCE = dict(id='fainting_safety', title='NHS · Bayılma',
                       url='https://www.nhs.uk/conditions/fainting/', checked_on='2026-12-08')
GI_SOURCE = dict(id='gastro_safety', title='NHS · İshal ve kusma',
                 url='https://www.nhs.uk/conditions/diarrhoea-and-vomiting/', checked_on='2026-12-08')
SOURCES = [FAINTING_SOURCE, STROKE_SOURCE, CHEST_AND_OTHER_SOURCES[0]]
EMERGENCY_MESSAGE = ('Baş dönmesine bayılma, göğüs ağrısı, konuşma güçlüğü, bilinç bulanıklığı ya da yüzde, kolda '
                     'veya bacakta ani uyuşma veya güçsüzlük eşlik ediyorsa acil değerlendirme gerekir. Hemen '
                     '112’yi arayın; belirtiler geçmiş olsa bile beklemeyin. Kendiniz araç kullanmayın ve bu '
                     'sohbetin sonucunu beklemeyin. Bu bir tanı değildir.')
FEVER_EMERGENCY_MESSAGE = ('Ateşe ense sertliği, solmayan döküntü, bilinç bulanıklığı, nefes darlığı veya şiddetli '
                           'baş ağrısı eşlik ediyorsa menenjit veya sepsis gibi acil bir durum olabilir. Hemen '
                           '112’yi arayın; sohbetin sonucunu beklemeyin. Bu bir tanı değildir.')
UNRESOLVED_NOTE = ('Acil uyarı belirtileri konusunda emin olmadığınızı belirttiniz. Bayılma, göğüs ağrısı, '
                   'konuşma güçlüğü, bilinç bulanıklığı ya da yüzde, kolda veya bacakta ani uyuşma veya güçsüzlük '
                   'olursa 112’yi arayın.')
FEVER_UNRESOLVED_NOTE = ('Ateşle ilgili acil uyarı belirtileri konusunda emin olmadığınızı belirttiniz. Ense '
                         'sertliği, bastırınca solmayan döküntü, bilinç bulanıklığı, nefes darlığı veya şiddetli baş '
                         'ağrısı olursa 112’yi arayın.')
GI_UNRESOLVED_NOTE = ('İshal veya kusmayla ilgili uyarı belirtileri konusunda emin olmadığınızı belirttiniz. '
                      'Sıvıları tutamazsanız, idrarınız çok azalırsa, dışkıda kan görürseniz veya karın ağrısı '
                      'şiddetlenirse bugün acil servise ya da doktora başvurun; kan kusma, siyah dışkı veya bilinç '
                      'bulanıklığında 112’yi arayın.')

FEVER_FACTS = ('fever', 'high_fever', 'mild_fever')
GROUPS = {
    KEY: dict(question=QUESTION, sources=SOURCES, note=UNRESOLVED_NOTE,
              named=r'\b(?:bayil\w*|gogs\w*|gogus\w*|konusam\w*|konusma\w*|uyus\w*|gucsuz\w*|bilinc\w*)'),
    FEVER_KEY: dict(question=FEVER_QUESTION, sources=[MENINGITIS_SOURCE, SEPSIS_SOURCE], note=FEVER_UNRESOLVED_NOTE,
                    named=r'\b(?:ense\w*|boyn\w*|dokuntu\w*|leke\w*|bilinc\w*|uyku\w*|nefes\w*|bas ?agri\w*|basim\w*)'),
    GI_KEY: dict(question=GI_QUESTION, sources=[GI_SOURCE], note=GI_UNRESOLVED_NOTE,
                 named=r'\b(?:tutam\w*|idrar\w*|cis\w*|ayaga kalk\w*|kan\w*|ates\w*|karn\w*|karin\w*)'),
}
GROUPS.update({
    NUMB_KEY: dict(question=NUMB_QUESTION, sources=[STROKE_SOURCE], note=NUMB_UNRESOLVED_NOTE,
                   named=r'\b(?:aniden|birden|bir anda|ani|kay\w*|konusam\w*|konusma\w*|gucsuz\w*|kaldiram\w*)'),
    CAUDA_KEY: dict(question=CAUDA_QUESTION, sources=[CAUDA_SOURCE, BACK_SOURCE], note=CAUDA_UNRESOLVED_NOTE,
                    named=r'\b(?:bel\w*|iki bacag\w*|bacaklarim\w*|idrar\w*|diski\w*|tutam\w*|kacir\w*)'),
    DVT_KEY: dict(question=DVT_QUESTION, sources=[DVT_SOURCE], note=DVT_NOTE,
                  named=r'\b(?:nefes\w*|gogs\w*|gogus\w*|kan tukur\w*|kan geliyor\w*)'),
    MOOD_KEY: dict(question=MOOD_QUESTION, sources=[SUICIDE_SOURCE], note=MOOD_UNRESOLVED_NOTE,
                   named=r'\b(?:dusunuyor\w*|aklimdan geciyor\w*|geciyor\w*|bazen|zarar ver\w*)'),
})
GI_FINDING = 'ishal veya kusmayla birlikte uyarı belirtisi'


def _triggered(key, facts, triage):
    reported = {NUMB_KEY: 'limb_numbness_reported', CAUDA_KEY: 'saddle_numbness_reported',
                DVT_KEY: 'one_leg_swelling_reported'}
    if key in reported:
        return triage.get(reported[key]) == 'var'
    if key == MOOD_KEY:
        return any(facts.get(t) == 'var' for t in MOOD_FACTS)
    if key == KEY:
        return facts.get('dizziness') == 'var'
    if key == FEVER_KEY:
        return any(facts.get(t) == 'var' for t in FEVER_FACTS) or triage.get('stiff_neck_reported') == 'var'
    return any(facts.get(t) == 'var' for t in ('diarrhoea', 'vomiting'))


def capture(parsed, pending=None, text=''):
    """An answer to a grouped question is triage, never a symptom fact or model input.

    The short-answer binder stores it in facts; the typed follow-up layer stores it in
    context (the keys are not model labels). Both are moved here. A reply that names one
    of the listed signs ("ensem tutuldu", "sıvıları tutamıyorum") counts as "var".
    Returns True when the pending group question was answered by name.
    """
    for key in KEYS:
        for bucket in ('facts', 'context'):
            if key in parsed[bucket]:
                value = parsed[bucket].pop(key)
                if value in ('var', 'yok', 'bilmiyorum'):
                    parsed['triage'][key] = value
    named = False
    if pending in GROUPS and pending not in parsed['triage'] and text:
        if re.search(GROUPS[pending]['named'], text) and not re.search(r'\b(?:yok|degil\w*|olmadi)\b', text):
            parsed['triage'][pending] = 'var'
            named = True
    if KEY in parsed['triage']:
        # The merged question also answers the former blood-sugar red-flag question.
        parsed['triage'].setdefault('hypo_red_flags', parsed['triage'][KEY])
    return named


def next_question(facts, triage):
    """The first unanswered grouped question; any recorded answer (also 'bilmiyorum') ends it."""
    for key, group in GROUPS.items():
        if _triggered(key, facts, triage) and key not in triage:
            return dict(id=key, text=group['question'], safety=True, sources=group['sources'])
    return None


EMERGENCY_KEYS = (KEY, FEVER_KEY, NUMB_KEY, CAUDA_KEY, DVT_KEY)  # a "var" answer -> 112
MESSAGES = {KEY: EMERGENCY_MESSAGE, FEVER_KEY: FEVER_EMERGENCY_MESSAGE, NUMB_KEY: NUMB_EMERGENCY_MESSAGE,
            CAUDA_KEY: CAUDA_EMERGENCY_MESSAGE, DVT_KEY: DVT_EMERGENCY_MESSAGE}


def urgent(triage):
    return any(triage.get(key) == 'var' for key in EMERGENCY_KEYS)


def emergency_result(triage=None):
    triage = triage or {KEY: 'var'}
    key = next((k for k in EMERGENCY_KEYS if triage.get(k) == 'var'), FEVER_KEY)
    sources = SOURCES if key == KEY else GROUPS[key]['sources']
    return dict(status='emergency', candidates=[], questions=[], sources=sources, message=MESSAGES[key])


def crisis(triage):
    """A "yes" to the gentle self-harm question: the crisis flow (red_flags.CRISIS_TEXT)."""
    return triage.get(MOOD_KEY) == 'var'


def urgent_today(triage):
    return triage.get(GI_KEY) == 'var'


def urgent_today_message():
    return urgent_today_text(GI_FINDING), [GI_SOURCE]


def unresolved(triage):
    # A suspected leg clot (DVT) needs a doctor today also when the 112 signs were denied (NHS).
    return any(triage.get(key) == 'bilmiyorum' for key in KEYS) or triage.get(DVT_KEY) == 'yok'


def unresolved_notes(triage):
    return [GROUPS[key]['note'] for key in KEYS
            if triage.get(key) == 'bilmiyorum' or (key == DVT_KEY and triage.get(key) == 'yok')]
