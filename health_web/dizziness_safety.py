"""One grouped red-flag question for reported dizziness; triage only, never a model feature.

Sources checked on 2026-11-21:
- NHS Fainting (page reviewed 17 Aug 2026): call 999 after fainting with chest pain or
  palpitations, difficulty with speech or movement, or incomplete recovery.
- NHS Stroke symptoms (existing project source): sudden face/arm weakness or speech problems.
- NHS Chest pain (existing project source): chest pain with dizziness is handled as an emergency.
The NHS Dizziness page itself lists these signs only under "See a GP"; the urgent wording
therefore comes from the fainting, stroke and chest pain pages above.
"""
try:
    from .web_safety import STROKE_SOURCE, SOURCES as CHEST_AND_OTHER_SOURCES
except ImportError:
    from web_safety import STROKE_SOURCE, SOURCES as CHEST_AND_OTHER_SOURCES

KEY = 'dizziness_red_flags'
QUESTION = ('Baş dönmesiyle birlikte bayılma, göğüs ağrısı, konuşmada güçlük ya da yüzünüzde, '
            'kolunuzda veya bacağınızda ani uyuşma veya güçsüzlük oldu mu?')
FAINTING_SOURCE = dict(id='fainting_safety', title='NHS · Bayılma',
                       url='https://www.nhs.uk/conditions/fainting/', checked_on='2026-11-21')
SOURCES = [FAINTING_SOURCE, STROKE_SOURCE, CHEST_AND_OTHER_SOURCES[0]]
EMERGENCY_MESSAGE = ('Baş dönmesine bayılma, göğüs ağrısı, konuşma güçlüğü ya da yüzde, kolda veya bacakta '
                     'ani uyuşma veya güçsüzlük eşlik ediyorsa acil değerlendirme gerekir. Hemen 112’yi arayın; '
                     'belirtiler geçmiş olsa bile beklemeyin. Kendiniz araç kullanmayın ve bu sohbetin sonucunu '
                     'beklemeyin. Bu bir tanı değildir.')
UNRESOLVED_NOTE = ('Acil uyarı belirtileri konusunda emin olmadığınızı belirttiniz. Bayılma, göğüs ağrısı, '
                   'konuşma güçlüğü ya da yüzde, kolda veya bacakta ani uyuşma veya güçsüzlük olursa 112’yi arayın.')


def capture(parsed):
    """An answer to the red-flag question is triage, never a symptom fact or model input.

    The short-answer binder stores it in facts; the typed follow-up layer stores it in
    context (the key is not a model label). Both are moved here.
    """
    for bucket in ('facts', 'context'):
        if KEY in parsed[bucket]:
            value = parsed[bucket].pop(KEY)
            if value in ('var', 'yok', 'bilmiyorum'):
                parsed['triage'][KEY] = value


def next_question(facts, triage):
    """Ask once while dizziness is reported; any recorded answer (also 'bilmiyorum') ends it."""
    if facts.get('dizziness') != 'var' or KEY in triage:
        return None
    return dict(id=KEY, text=QUESTION, safety=True, sources=SOURCES)


def urgent(triage):
    return triage.get(KEY) == 'var'


def emergency_result():
    return dict(status='emergency', candidates=[], questions=[], sources=SOURCES, message=EMERGENCY_MESSAGE)


def unresolved(triage):
    return triage.get(KEY) == 'bilmiyorum'
