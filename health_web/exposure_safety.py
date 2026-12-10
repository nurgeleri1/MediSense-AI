"""Chemical exposure clarification; no model features or medication advice."""
import re
try:
    from .turkish_nlp import fold
except ImportError:
    from turkish_nlp import fold

SOURCES=[dict(id='chemical_poisoning_safety',title='NHS · Poisoning',
    url='https://www.nhs.uk/conditions/poisoning/',checked_on='2026-10-30'),
    dict(id='chemical_112_safety',title='İstanbul İl Sağlık Müdürlüğü · 112 Acil Sağlık Hizmetleri',
    url='https://istanbul.saglik.gov.tr/TR-56073/112-acil-saglik-hizmetleri.html',checked_on='2026-10-30')]


def clarify(chat,text,parsed):
    normalized=fold(text).strip(' .!?')
    context=chat['context']
    state=context.get('chemical_safety')
    # This answer is triage context only, never a disease feature.
    parsed['facts'].pop('chemical_exposure',None)
    previous=chat['messages'][-1].get('questions',[]) if chat['messages'] else []
    legacy=any(q.get('id')=='noninfectious_exposure' and
               'kimyasal' in fold(q.get('text','')) for q in previous)
    chemical=bool(re.search(r'\b(?:kimyasal\w*|camasir suyu|tuz ruhu|deterjan\w*|bocek ilaci|tarim ilaci|karbonmonoksit)\b',normalized))
    denied=bool(re.search(r'\b(?:maruz kalmadim|temas etmedim|solumadim|icmedim|yutmadim|maruziyetim yok|temasim yok)\b',normalized))
    event=bool(re.search(r'\b(?:maruz kaldim|temas etti\w*|soludum|soluyorum|ictim|yuttum|sictadi|dokuldu)\b',normalized))
    poisoning=bool(re.search(r'\b(?:zehirlendim|zehirlenmis olabilirim|zehirlenme suphem var)\b',normalized))
    # 2026-12-08 (user decision): "zehirlendim" with a food wording or only stomach/bowel complaints and
    # no chemical word is food poisoning context (gastroenteritis flow with its own GI safety question),
    # not a harmful-substance emergency. A bare "zehirlendim" or any chemical word keeps the 112 path.
    food=bool(re.search(r'\b(?:yedi\w*|yedig\w*|yemek\w*|besin\w*|gida\w*|tavuk\w*|balik\w*|sut\w*|'
                        r'mayonez\w*|bayat\w*|bozuk\w*|lokanta\w*|restoran\w*)\b|'
                        r'\b(?:ishal\w*|kus\w*|bulan\w*|karnim\w*|midem\w*)\b',normalized))
    if poisoning and food and not chemical:
        poisoning=False
    # Educational or third-person mentions do not establish self exposure.
    hypothetical=bool(re.search(r'\b(?:nedir|olursa|annem|babam|arkadasim|cocugum)\b',normalized))
    legacy_yes=legacy and parsed['facts'].get('noninfectious_exposure') in ('var','bilmiyorum')
    if legacy_yes:
        parsed['facts'].pop('noninfectious_exposure',None)
        state='confirm'
    if (chemical and event and not denied and not hypothetical) or (poisoning and not hypothetical):
        state='urgent'
    elif chemical and not denied and not hypothetical and not state:
        state='confirm'
    if state=='confirm' and (normalized in {'hayir','yok','hayir yok'} or chemical and denied):
        state=None
        context.pop('chemical_safety',None)
        parsed['context']['chemical_exposure_denied']=True
        if chat.get('pending')=='chemical_exposure':
            chat['pending']=None
            chat['pending_safety']=False
        return None
    if state=='confirm' and (normalized in {'evet','var','evet var'} and not legacy_yes):
        state='urgent'
    if not state:return None
    context['chemical_safety']=state
    if state=='urgent':
        context['chemical_exposure_report']=text
        return dict(status='emergency',sources=SOURCES,question=None,
            text='Olası zararlı madde maruziyeti acil değerlendirme gerektirir. 112’yi arayın; '
                 'bu sohbetin sonucunu beklemeyin. Kendinizi kusturmayın. '
                 'Hangi maddeyle, ne zaman ve nasıl temas ettiniz '
                 '(yutma, soluma, cilt veya göz teması)? Bu bilgileri sağlık ekibine bildirin; '
                 'buraya yazmak için yardım almayı geciktirmeyin. Biliyorsanız ürün ambalajını da iletin.')
    question='Zararlı olabilecek bir kimyasal maddeyle temas, yutma veya soluma oldu mu?'
    return dict(status='safety_clarification',sources=SOURCES,question=question,
        text='İlaç kullanımı ile kimyasal maruziyetini ayrı değerlendirmeliyiz. '+question+
             ' Zehirlenme şüphesi, nefes alma güçlüğü veya bilinç değişikliği varsa 112’yi arayın; yanıt vermeyi beklemeyin.')
