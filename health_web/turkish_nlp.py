"""Conservative local Turkish phrase extraction, not a general-purpose LLM.

Only explicit, supported mentions become facts. Keep source token distinctions.
"""
import re
import unicodedata
try:
    from .labels import LABELS, AMBIGUOUS
except ImportError:
    from labels import LABELS, AMBIGUOUS


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFD',text.lower().replace('ı','i'))
                   if unicodedata.category(c)!='Mn')


# Morphology is deliberately enumerated rather than guessing from arbitrary stems.
PHRASES = {
 'facial_flushing':[r'yuz(?:umde|de) tekrarlayan kizarma'],
 'electric_shock_pain':[r'elektrik carpar gibi agri'],
 'retention_of_urine':[r'idrar yapamiyorum',r'cisimi yapamiyorum'],
 'blood_in_urine':[r'idrarimda kan (?:var|goruyorum)',r'kanli idrar'],
 'frequent_urination':[r'(?:cok )?sik (?:sik )?idrara cikiyorum',r'sik sik cisimi yapiyorum',
     r'sik (?:sik )?idrar yapiyorum',r'sik (?:sik )?idrara gidiyorum',r'idrara sik (?:sik )?cikiyorum',
     r'surekli idrara cikiyorum'],
 'urinary_hesitancy':[r'idrara baslamakta zorlaniyorum'],
 'weak_urine_stream':[r'idrarim zayif akiyor'],
 'flank_pain':[r'yan tarafimda agri',r'bogrum agriyor'],
 'left_lower_abdominal_pain':[r'karnimin sol alt(?:inda| kisminda) agri'],
 'right_upper_abdominal_pain':[r'karnimin sag ust(?:unde| kisminda) agri'],
 'toothache':[r'dislerim agriyor'],
 'bleeding_gums':[r'dis etlerim kaniyor'],
 'itchy_eyes':[r'gozum kasiniyor'],
 'redness_of_eyes':[r'gozum kizardi',r'gozum kizarik',r'goz(?:um|lerim) kizariyor'],
 'watery_eyes':[r'goz(?:um|lerim) sulaniyor'],
 'abdominal_cramps':[r'karnima kramp giriyor',r'karnimda kramp(?:lar)?',r'karin kramplari'],
 'chest_tightness':[r'gogsum sikisiyor',r'gogsumde baski',r'gogsumu sikistiriyor'],
 'skin_redness':[r'cildim (?:kip)?kirmizi oldu',r'cildimde kizariklik'],
 'vomiting_blood':[r'kan kusuyorum',r'kan kustum'],
 'acute_airway_swelling':[r'(?:dilim|dudaklarim|bogazim) (?:aniden|birden) sisti',r'(?:aniden|birden) (?:dilim|dudaklarim|bogazim) sisti',r'bogazim (?:aniden )?kapaniyor'],
 'headache':[r'bas(?:im|imda|imin)? (?:da )?agri(?:yor|si|m|m var|sindan)?',r'bas agr(?:isi|im|imda)',r'kafam agriyor',r'basim zonkluyor',r'bas agrim zonkluyor',
             # One explicit intensity word between site and verb; severity -> context only.
             r'(?:basim|kafam) (?:cok fena|cok|fena|asiri|hafif|biraz) agriyor',
             # Pressure-type headache wording (positive forms only).
             r'basimda baski(?: hissi)?',r'basimin (?:iki|her iki|bir) tarafinda baski',
             r'basimda sikisma(?: hissi)?',r'(?:basim|kafam) sikisiyor',r'(?:basim|kafam) sikistiriliyor'],
 'cough':[r'oksur(?:uyorum|uyom|uyo|dum|uk|ugum|ugumun|ugumde|ugunuz|uyor olmak)',
          r'oksurmeye basla(?:dim|madim)'],
 'sneezing':[r'hapsir(?:iyorum|iyom|iyo|dim)'],
 'continuous_sneezing':[r'(?:surekli|araliksiz) hapsir(?:iyorum|iyom|iyo)'],
 'fatigue':[r'halsiz(?:im|lik|ligim)?',r'yorgun(?:um|luk|lugum)?'],
 'fever':[r'ates(?:im|imin|imden)?'], 'high_fever':[r'yuksek ates(?:im)?',r'atesim (?:cok )?yuksek'],
 'mild_fever':[r'hafif ates(?:im)?'],
 'runny_nose':[r'burnum aki(?:yor|yo|ntili)',r'burun akinti(?:si|m)',r'burnumun akmasi'],
 'blocked_nose':[r'burnum tikali',r'burun tikanikli(?:gi|gim)'],
 'abdominal_pain':[r'karnim agriyor',r'karin agri(?:si|m)',r'karnimda agri'],
 'stomach_pain':[r'midem agriyor',r'mide agri(?:si|m)'],
 'palpitations':[r'carpinti(?:m)?',r'kalbim (?:hizli )?carpiyor'],
 'nausea':[r'midem bulaniyor',r'mide bulanti(?:si|m)',r'bulanti(?:m)?'],
 'vomiting':[r'kusuyorum',r'kustum',r'kusma(?:m)?'], 'diarrhoea':[r'ishal(?:im)?'],
 'constipation':[r'kabiz(?:im|lik|ligim)?'], 'sore_throat':[r'bogazim (?:da )?agriyor',r'bogaz agri(?:si|m)'],
 'difficulty_swallowing':[r'yutkunmakta zorlaniyorum',r'yutmakta zorlaniyorum',r'yutma guclugu(?:m)?',r'yutkunma guclugu(?:m)?'],
 'painful_swallowing':[r'yutkunurken agri(?:m)?',r'yutkunurken (?:bogazim )?aciyor'],
 'neck_tension':[r'boynumda gerginlik',r'boyun gerginli(?:gi|gim)'],
 'scalp_tenderness':[r'sacli derim(?:de)? hassas(?:iyet)?',r'sacli deri(?:de)? hassasiyet'],
 'dizziness':[r'basim (?:da )?donuyor',r'bas donme(?:si|m)'],
 'sweating':[r'terliyorum',r'terleme(?:m)?',r'terlemeye basl(?:iyorum|adim)'], 'trembling':[r'titriyorum',r'titreme(?:m)?',
     r'(?:ellerim|ayaklarim|bacaklarim)(?: (?:ellerim|ayaklarim))? titriyor'],
 'restlessness':[r'huzursuz(?:um|luk|lugum)?'], 'anxiety':[r'kaygili(?:yim)?',r'kaygi(?:m)?'],
 'breathlessness':[r'nefes darligi(?:m)?',r'nefesim daraliyor',r'nefes almakta gucluk',
                  r'nefes almakta zorlaniyorum',r'nefesim yetmiyor'],
 'chest_pain':[r'gogsum(?:de)? agri(?:yor)?',r'gogus agri(?:si|m)'],
 'severe_difficulty_breathing':[r'ciddi nefes darligi(?:m)?',r'ciddi solunum guclugu(?:m)?',
     r'siddetli nefes darligi(?:m)?',
     r'nefes alamiyorum',r'nefes almakta cok zorlaniyorum',r'nefesim yetmiyor ve konusamiyorum',r'nefes alamadigim icin konusamiyorum'],
 'sudden_face_droop':[r'(?:aniden|birden|ani) yuz(?:um|umde)? (?:kayma|kaydi|dusme)',r'yuzum (?:aniden|birden) kaydi'],
 'sudden_one_sided_weakness':[r'(?:ani|aniden|birden) (?:tek tarafli|tek tarafimda|bir tarafimda) gucsuzluk',
     r'(?:kolum|bacagim) (?:aniden|birden) gucsuzlesti'],
 'sudden_speech_difficulty':[r'(?:aniden|birden) konusamiyorum',r'(?:ani|aniden) konusma guclugu(?:m)?'],
 'sudden_severe_headache':[r'(?:aniden|birden) (?:baslayan )?(?:cok )?siddetli bas agri(?:si|m)',
     r'(?:aniden|birden) basim (?:cok )?siddetli agriyor'],
 'weakness_of_one_body_side':[r'vucudumun (?:bir|tek) tarafinda gucsuzluk'],
 'loss_of_consciousness':[r'bilincimi kaybettim',r'bilinc kaybi'],
 'persistent_sudden_chest_pain':[r'(?:aniden|birden) baslayan ve gecmeyen gogus agrisi'],
 'muscle_pain':[r'kaslarim (?:da )?agriyor',r'kas agrim'], 'itching':[r'kasiniyorum',r'kasinti(?:m)?',
     r'(?:cildim|derim) kasiniyor'],
 'skin_rash':[r'dokuntu(?:m)?',r'cildimde dokuntu',
     # Plural/possessive and an optional explicit "kirmizi"; colour is not recorded as skin_redness.
     r'(?:(?:cildimde|derimde|vucudumda) )?(?:kirmizi )?dokuntu(?:m|ler|lerim)?'], 'dry_mouth':[r'agzim kuru',r'agiz kurulugu(?:m)?'],
 'thirst':[r'cok susuyorum',r'susuzluk hissi'], 'back_pain':[r'sirtim agriyor',r'sirt agrim'],
 'lower_back_pain':[r'belim agriyor',r'bel agrim'], 'ear_pain':[r'kulagim agriyor',r'kulak agrim'],
 'insomnia':[r'uyuyamiyorum',r'uykusuz(?:um|luk)'],
}
NEG = re.compile(r'\b(?:yok(?:tur)?|degil(?:im)?|olmuyor|olmadi|olmayan|olmadigini|hissetmiyorum|ge(?:c|ç)ti|kalmadi|yasamiyorum|sismedi|sikismiyor|zonklamiyor|yanmiyor|kasimiyor|kizarik degil)\b')
UNSURE = re.compile(r'\b(?:bilmiyorum|emin degilim|emin degil(?:im)?|belki|galiba|sanirim|olabilir|hatirlamiyorum|sanki|gibi)\b')
POS = re.compile(r'\b(?:var|oluyor|basladi|yasiyorum|hissediyorum|oldu)\b')
INTENTS = re.compile(r'\b(?:baska ne olabilir|baska hangi|baska bir ihtimal|sonuc ne|ne dusunuyorsun|ne olabilir)\b')


def patterns():
    entries=[]
    # Shared locative form for explicit body sites: "kaslarımda ağrı var",
    # "boğazımda da ağrı yok". The site-to-feature mapping stays explicit.
    sites={'muscle_pain':r'kaslarimda','headache':r'basimda',
           'sore_throat':r'bogazimda','abdominal_pain':r'karnimda',
           'chest_pain':r'gogsumde','back_pain':r'sirtimda',
           'lower_back_pain':r'belimde','ear_pain':r'kulagimda',
           'toothache':r'disimde','leg_pain':r'bacagimda'}
    for token,site in sites.items():
        entries.append((token,re.compile(r'(?<!\w)'+site+r' (?:da )?agri(?!\w)')))
    for token,label in LABELS.items():
        if token not in AMBIGUOUS:
            entries.append((token,re.compile(r'(?<!\w)'+re.escape(fold(label))+r'(?!\w)')))
    for token,values in PHRASES.items():
        for value in values:
            entries.append((token,re.compile(r'(?<!\w)(?:'+value+r')(?!\w)')))
    for token,values in {
        'blocked_nose':[r'burnum tikali'],
        'itchy_eyes':[r'gozlerim kasiniyor',r'goz(?:lerim|lerimde|umde|de)? kasinti(?:si|m)?'],
        'redness_of_eyes':[r'gozlerim kizardi',r'gozlerim kizarik',r'goz(?:lerimde|umde|de)? kizarikli(?:gi|k|gim)'],
        'hoarse_voice':[r'sesim kisik',r'sesim kisildi'],
        'sensitivity_to_light':[r'isiga hassas(?:im|iyet)?',r'isiktan rahatsiz ol(?:uyorum|muyorum)',
                                r'isik (?:beni )?rahatsiz (?:ediyor|etmiyor)',
                                r'isiga (?:bakinca|bakarken|baktigimda) rahatsiz ol(?:uyorum|muyorum)',
                                r'isiga bakamiyorum',r'isik gozumu rahatsiz (?:ediyor|etmiyor)'],
        # Possessive form only; "basim donuyor" remains dizziness, never vertigo.
        'vertigo':[r'donme hissim'],
        # Positive forms only; negated verbs ("acikmiyorum", "acligim gecti") match nothing.
        'excessive_hunger':[r'(?:surekli|cok|hep|sik sik) acikiyorum',r'acligim gecmiyor'],
        'sensitivity_to_sound':[r'sese hassas(?:im|iyet)?',r'sesten rahatsiz oluyorum'],
        'white_mouth_patches':[r'agzimda beyaz (?:plaklar|lekeler)'],
        'diabetes_medication_context':[r'diyabetim var',r'seker hastasiyim',r'insulin kullaniyorum',
            r'kan sekerini dusuren ilac kullaniyorum'],
        'sharp_abdominal_pain':[r'karnimda keskin (?:bir )?agri'],
        'sharp_chest_pain':[r'gogsumde keskin (?:bir )?agri'],
        'lower_abdominal_pain':[r'alt karnim agriyor',r'karnimin alt(?:inda| kisminda) agri',
                                r'alt karin bolgemde agri',r'alt karnimda agri'],
        'upper_abdominal_pain':[r'ust karnim agriyor',r'karnimin ust(?:unde| kisminda) agri'],
        'heartburn':[r'midem yaniyor',r'midemde yanma(?: hissi)?',r'mide yanmam'],
        'wheezing':[r'hiriltim',r'hiriltili nefes aliyorum',r'nefes alirken hirilti(?:m)?',r'gogsumde hirilti'],
        'pale_skin':[r'cildim soluk',r'yuzum(?:un)? soluk'],
        # Positive form only; "nefes alirken zorlanmiyorum" matches nothing.
        'shortness_of_breath':[r'nefes alirken zorlaniyorum'],
        # Explicit positive forms only; "capaklanmiyor" matches nothing.
        'eye_discharge':[r'goz(?:um|lerim)(?:de)? capak(?:laniyor|lanmis|lanma|landi)?'],
        # Positive forms only; "bulanik gormuyorum" matches nothing.
        'blurred_vision':[r'bulanik goruyorum',r'goz(?:um|lerim) bulanik goruyor',r'gorusum bulaniklasti'],
        'painful_urination':[r'idrar yaparken agri(?:m)?'],
        'frequent_urination':[r'sik idrara cikiyorum'],
        'burning_micturition':[r'cisimi yaparken yaniyor',r'idrar yaparken yaniyor',r'idrar yaparken yanma'],
        'ear_pain':[r'kulagim agriyor'],
        'toothache':[r'disim agriyor'],
        'leg_pain':[r'bacagim agriyor'],
    }.items():
        for value in values:entries.append((token,re.compile(r'(?<!\w)(?:'+value+r')(?!\w)')))
    return entries


PATTERNS=patterns()
# Bare coordinated eye fragments ("..., kızarıklık var ve sürekli sulanıyor").
# Used only when the preceding clause is an explicit eye site or eye fragment.
EYE_FRAGMENTS=(('itchy_eyes',r'kasinti(?:m)?|kasiniyor'),
               ('redness_of_eyes',r'kizariklik|kizariyor|kizardi|kizarmiyor'),
               ('watery_eyes',r'sulaniyor|sulanma|sulanmiyor'),
               ('eye_discharge',r'capak|capaklaniyor|capaklanmis|capaklanma'))
HEADACHE_PRESSURE=re.compile(r'\b(?:baski|sikis\w*|sikistiril\w*)\b')


def polarity(text):
    if re.search(r'\b(?:baslamadim|artmiyor|artmadi)\b',text):return 'yok'
    uncertainty=[m.span() for m in UNSURE.finditer(text)]
    # The "değilim" in "emin değilim" is uncertainty, not symptom denial.
    cues=[(m.start(),'yok') for m in NEG.finditer(text)
          if not any(start<=m.start() and m.end()<=end for start,end in uncertainty)]
    cues += [(m.start(),'bilmiyorum') for m in UNSURE.finditer(text)]
    cues += [(m.start(),'var') for m in POS.finditer(text)]
    if re.search(r'\b(?:oksurm(?:uyorum|uyom|uyo|edim)|hapsirm(?:iyorum|iyom|iyo)|kusmuyorum|kusmadim|terlemiyorum|titremiyorum|agrimiyor|donmuyor|akm(?:iyor|iyo)|zorlanmiyorum|kasinmiyor|kizarmiyor|sulanmiyor)\b',text):
        return 'yok'
    return max(cues,key=lambda x:x[0])[1] if cues else 'var'


def stroke_warnings(normalized):
    """Explicit current stroke reports only; these are triage, not model facts."""
    findings={}
    side=r'(?:bir|tek|sag|sol)(?: taraf(?:i|inda)?)?'
    patterns={
        'stroke_face_warning':[
            r'yuzum(?:un|de)? '+side+r' (?:tarafim )?(?:uyustu|uyusuyor|uyusmadi|uyusmuyor|hissizlesti|kaydi|kayiyor|sarkti|sarkiyor|dustu|dusuyor)',
            r'yuzumun '+side+r' (?:uyusmasi|uyusma|hissizlik|kayma|dusme|sarkma)(?:si)?',
            r'yuzumun (?:saginda|solunda) (?:uyusma|hissizlik|kayma|sarkma)',
            r'yuzum (?:saga|sola) (?:kaydi|kayiyor)',
            r'(?:agzim(?:in)?|dudagim(?:in)?) (?:bir tarafi |sag tarafi |sol tarafi )?(?:kaydi|kayiyor|sarkti)',
        ],
        'stroke_speech_warning':[
            r'konusmakta (?:zorlaniyorum|zorlandim|zorlanmiyorum)',
            r'konusmam (?:birden |aniden )?(?:bozuldu|bozuluyor|pelteklesti)',
            r'konusmamda (?:bozulma|bozukluk)',
            r'konusurken (?:kelimeleri cikaramiyorum|dilim dolaniyor)',
            r'kelimeleri (?:soyleyemiyorum|cikaramiyorum)',
            r'sozcukleri (?:soyleyemiyorum|cikaramiyorum)',
            r'(?:birden|aniden) (?:dilim dolandi|konusmakta zorlaniyorum)',
        ],
        'stroke_limb_warning':[
            r'(?:sag|sol) (?:kolum(?:da)?|bacagim(?:da)?) (?:birden |aniden )?(?:gucsuzlesti|gucsuz|gucsuzluk|uyustu|uyusuyor)',
            r'(?:sag|sol) (?:kolumu|bacagimi) (?:birden |aniden )?(?:kaldiramiyorum|hareket ettiremiyorum)',
            r'(?:bir|tek) (?:kolum|bacagim) (?:gucsuzlesti|gucsuz|uyustu|uyusuyor)',
            r'vucudumun (?:bir|tek|sag|sol) taraf(?:i|inda) (?:gucsuzlesti|gucsuzluk|uyustu|uyusma)',
        ],
    }
    for sentence in re.split(r'[.!?;\n]+',normalized):
        if re.search(r'\b(?:nedir|ne demek|hakkinda|nasil anlasilir|olursa|olsaydi|ornegin|ornek)\b',sentence):
            continue
        if re.search(r'\b(?:eskiden|gecen yil|gecen ay|yillardir|dogustan|cocuklugumdan beri|uzun suredir)\b',sentence) and not re.search(
                r'\b(?:simdi|bugun|az once|yeni basladi|aniden|birden)\b',sentence):
            continue
        for clause in re.split(r'[,]|\b(?:ve|ama|fakat|ancak)\b',sentence):
            for token,phrases in patterns.items():
                for phrase in phrases:
                    match=re.search(r'(?<!\w)(?:'+phrase+r')(?!\w)',clause)
                    if not match:continue
                    if token=='stroke_speech_warning' and re.search(
                            r'\b(?:nefes darligi|nefessiz kalmam|nefesimin yetmemesi) (?:nedeniyle|yuzunden)\b',clause):
                        continue  # Existing breathing red flags handle this context.
                    local=clause[match.start():]
                    if re.search(r'\b(?:olabilir mi|uyusursa|kayarsa|zorlanirsam)\b',local):continue
                    denied=re.search(r'\b(?:uyusmadi|uyusmuyor|zorlanmiyorum|yok|degil|olmadi|olmuyor)\b',local)
                    value='yok' if denied else 'bilmiyorum' if UNSURE.search(clause) else 'var'
                    # A recent event remains urgent even if it has since resolved.
                    if findings.get(token)!='var':findings[token]=value
    return findings


def extract(text, pending=None):
    normalized=fold(text)
    context={}
    if re.search(r'\bsivi kisitlamam var\b|\bdoktorum sivi tuketimimi kisitladi\b',normalized):
        context['fluid_restriction']=True
    elif re.search(r'\bsivi kisitlamam yok\b',normalized):
        context['fluid_restriction']=False
    segments=re.split(r'([.!?;,\n]+|\b(?:ama|fakat|ancak|ve)\b)',normalized)
    clauses=[]
    list_links=[]
    joiners=[]  # separator after each clause; used only by the skin itching fragment rule
    for i in range(0,len(segments),2):
        if segments[i].strip():
            clauses.append(segments[i].strip())
            list_links.append(i+1<len(segments) and segments[i+1].strip() in (',','ve'))
            joiners.append(segments[i+1].strip() if i+1<len(segments) else '')
    facts, mentions={},[]
    triage=stroke_warnings(normalized)
    try:
        from .abdominal_safety import parse as abdominal_parse
    except ImportError:
        from abdominal_safety import parse as abdominal_parse
    abdominal_context,abdominal_triage=abdominal_parse(normalized,polarity)
    context.update(abdominal_context);triage.update(abdominal_triage)
    unclear=[]
    if re.search(r'\bsik sik tuvalete gidiyorum\b',normalized):
        unclear.append('Sık tuvalete gitmekle idrara çıkmayı mı, dışkılamayı mı kastediyorsunuz?')
    eye_ctx=None  # index of the last clause that is an explicit eye site/fragment
    for index,clause in enumerate(clauses):
        # Explicit uncertainty still answers the pending question when a user
        # separately adds a symptom ("Bilmiyorum, ayrıca öksürüyorum").
        if pending and index==0 and re.fullmatch(r'bilmiyorum|emin degilim',clause):
            facts[pending]='bilmiyorum'
        if pending and index==0 and clause in ('evet','hayir') and len(clauses)>1 and re.match(r'(?:ayrica|ek olarak|bir de)\b',clauses[1]):
            facts[pending]='var' if clause=='evet' else 'yok'
        # Web safety context only; these tokens are never sent to the model.
        if re.search(r'\b(?:yutkunamiyorum|yutamiyorum|tukurugumu yutamiyorum|sivi(?:lari)? yutamiyorum)\b',clause):
            triage['unable_to_swallow']='bilmiyorum' if UNSURE.search(clause) else 'var'
        if re.search(r'\b(?:sivilari|tukurugumu) (?:rahatca )?yutabiliyorum\b',clause):
            triage['unable_to_swallow']='yok'
        # Throat swelling is not a model feature or proof of swollen neck glands.
        # Keep an explicit report visible as a clarification, without assuming
        # the sudden airway swelling covered by the existing emergency patterns.
        throat_swelling=re.search(r'\bbogazim (?:sismis|sisti|sisiyor|sis)(?!\w)',clause)
        if throat_swelling and polarity(clause[throat_swelling.start():])!='yok':
            unclear.append('Boğazınızda şişlik bildirdiniz. Şişlik aniden mi başladı; nefes almakta veya yutkunmakta güçlük var mı?')
        candidates=[]
        for token,pattern in PATTERNS:
            candidates.extend((m.start(),m.end(),token) for m in pattern.finditer(clause))
        # A coordinated fragment inherits only an explicit eye site in this sentence:
        # the directly preceding clause names the eye or is itself an eye fragment.
        # "Göz kızarıklığı ve kaşıntı" differs from "... ve kolumda kaşıntı".
        eye_fragment=None
        if index and list_links[index-1] and eye_ctx==index-1:
            for eye_token,eye_word in EYE_FRAGMENTS:
                if re.fullmatch(r'(?:surekli |hep |cok )?(?:'+eye_word+r')(?: (?:var|yok|degil|oluyor|emin degilim))?',clause):
                    eye_fragment=eye_token;break
            if eye_fragment:candidates=[(0,len(clause),eye_fragment)]
        # Same idea for an explicit skin/rash site in the preceding clause of the
        # same sentence ("Cildimde döküntü var ve/ama kaşınıyor/kaşınmıyor").
        # The eye rule above keeps priority; a sentence boundary does not link.
        elif (index and joiners[index-1] in (',','ve','ama','fakat','ancak')
                and re.search(r'\b(?:cild\w*|cilt\w*|derim\w*|deride|dokuntu\w*)\b',clauses[index-1])):
            fragment=re.fullmatch(r'(?:kasinti(?:m)?(?: da)?|kasiniyor|kasinmiyor)(?: (?:var|yok|degil|emin degilim))?',clause)
            if fragment:candidates=[(0,len(clause),'itching')]
        # "Boğazım şişmiş ve ağrıyor": inherit only the explicit throat site
        # immediately before the conjunction, not an unrelated body location.
        if index and list_links[index-1] and re.search(
                r'\bbogazim (?:sismis|sisti|sisiyor|sis)(?: degil)?$',clauses[index-1]):
            fragment=re.fullmatch(r'(?:agriyor|agrimiyor)(?: (?:emin degilim|gibi))?',clause)
            if fragment:candidates.append((0,len(clause),'sore_throat'))
        if re.search(r'\bgoz\w*\b',clause) or eye_fragment:eye_ctx=index
        # Longest explicit phrase wins (high fever must not also imply generic fever).
        chosen=[]
        for start,end,token in sorted(candidates,key=lambda x:(-(x[1]-x[0]),x[0],x[2])):
            if not any(start<e and end>s for s,e,_ in chosen):
                chosen.append((start,end,token))
        chosen.sort()
        # Negative verb forms cannot be recognized by the positive conjugation patterns.
        for pattern,token in [(r'oksurm(?:uyorum|uyom|uyo|edim)','cough'),
                              (r'hapsirm(?:iyorum|iyom|iyo)','sneezing'),
                              (r'(?:kusmuyorum|kusmadim)','vomiting'),
                              (r'nefes almakta zorlanmiyorum','breathlessness'),
                              (r'terlemiyorum','sweating'),(r'titremiyorum','trembling'),
                              (r'basim (?:da )?agrimiyor','headache'),(r'kafam agrimiyor','headache'),
                              (r'burnum akm(?:iyor|iyo)','runny_nose'),
                              (r'basim donmuyor','dizziness'),
                              (r'kaslarim (?:da )?agrimiyor','muscle_pain'),
                              (r'bogazim (?:da )?agrimiyor','sore_throat'),
                              (r'yutkunmakta zorlanmiyorum','difficulty_swallowing'),
                              (r'basim zonklamiyor','headache'),(r'gogsum sikismiyor','chest_tightness'),
                              (r'cisimi yaparken yanmiyor','burning_micturition'),
                              (r'idrar yaparken yanmiyor','burning_micturition'),
                              (r'goz(?:um|lerim) kasinmiyor','itchy_eyes'),
                              (r'(?:cildim|derim) kasinmiyor','itching'),
                              (r'goz(?:um|lerim) kizarmiyor','redness_of_eyes'),
                              (r'goz(?:um|lerim) sulanmiyor','watery_eyes'),
                              (r'karnim agrimiyor','abdominal_pain'),
                              (r'dis(?:im|lerim) agrimiyor','toothache'),
                              (r'gogsum agrimiyor','chest_pain')]:
            m=re.search(r'\b'+pattern+r'\b',clause)
            if m: chosen.append((m.start(),m.end(),token))
        chosen.sort()
        for j,(start,end,token) in enumerate(chosen):
            local=clause[start:chosen[j+1][0] if j+1<len(chosen) else len(clause)]
            prefix=clause[:start]
            # Do not turn third-party, hypothetical, or retrospective descriptions into current self facts.
            if re.search(r'\b(?:annem|babam|arkadasim|esim|cocugum|olursa|olsaydi|ornek|ornegin)\b',clause):
                unclear.append('Kendinizde şu anda olan yakınmaları anlatır mısınız?')
                continue
            if re.search(r'\b(?:ilac|ilaci|hakkinda|tedavisi)\b',clause) and not re.search(r'\b(?:oksuruyorum|agriyor|halsizim|var)\b',local):
                unclear.append('Bu belirtiyi kendinizde şu anda yaşıyor musunuz?')
                continue
            if re.search(r'\b(?:nedir|ne demek|olabilir mi|nasil anlasilir)\b',clause):
                unclear.append('Bu belirtiyi şu anda yaşıyor musunuz, yoksa genel bilgi mi soruyorsunuz?')
                continue
            if re.search(r'\b(?:eskiden|gecen yil|gecen ay)\b',clause):
                unclear.append('Sözünü ettiğiniz yakınma şu anda da var mı?')
                continue
            if re.search(r'\bvardi\b',local) and token not in {
                'sudden_face_droop','sudden_one_sided_weakness','sudden_speech_difficulty','loss_of_consciousness'}:
                unclear.append('Sözünü ettiğiniz yakınma şu anda da var mı?')
                continue
            # "Elektrik çarpar gibi ağrı" describes pain quality, not uncertainty.
            cue_local=re.sub(r'\bgibi\b','',local,count=1) if token=='electric_shock_pain' else local
            # "Sanki başım sıkıştırılıyor" describes pressure, not uncertainty. Only for
            # the headache pressure phrases; every other "sanki/gibi" stays uncertain.
            if token=='headache' and HEADACHE_PRESSURE.search(clause[start:end]):
                cue_local=re.sub(r'\b(?:sanki|gibi)\b','',cue_local)
                prefix=re.sub(r'\b(?:sanki|gibi)\b','',prefix)
            value=polarity(cue_local)
            if token=='sensitivity_to_light' and re.search(r'\b(?:etmiyor|olmuyorum)\b',cue_local):
                value='yok'
            if re.search(r'\byok (?:degil|sayilmaz)\b',local):
                value='bilmiyorum'
            # Prefix uncertainty ("galiba ateşim var") is not made certain by the word "var".
            if UNSURE.search(prefix+cue_local) and not NEG.search(local):
                value='bilmiyorum'
            # Bare nouns in a list share a following explicit negative/uncertain qualifier.
            declarative=re.search(r'\b\w*(?:yorum|yorsun|yor)\b|\b(?:kustum|kusmadim|halsizim|yorgunum|huzursuzum|ishalim|kabizim)\b',local)
            if token in {'cough','sneezing','continuous_sneezing','runny_nose'}:
                declarative=declarative or re.search(
                    r'\b(?:oksur(?:dum|uyo[m]?)|hapsir(?:dim|iyo[m]?)|burnum akiyo)\b',local)
            if list_links[index] and not NEG.search(local) and not POS.search(local) and not declarative:
                for next_index in range(index+1,len(clauses)):
                    following=clauses[next_index]
                    if re.search(r'\b\w*(?:yorum|yorsun|yor)\b',following) and not NEG.search(following): break
                    if NEG.search(following) or UNSURE.search(following):
                        value=polarity(following); break
                    if POS.search(following): break
                    if not list_links[next_index]: break
            # Negation bound to this symptom only: "döküntü (hiç) oluşmadı/çıkmadı".
            # Shared NEG/polarity() stay unchanged (abdominal/glucose flows use them);
            # an uncertain wording ("galiba", "gibi") is never turned into "yok".
            if (re.match(r'(?:hic )?(?:olusmadi|cikmadi)\b',clause[end:].strip())
                    and not UNSURE.search(prefix+cue_local)):
                value='yok'
            # The negative verb in "nefes alamıyorum" describes a positive
            # complaint, but a subsequent explicit denial must retain its scope.
            # Conflicting/uncertain denial needs clarification, never forced yes.
            if token in {'breathlessness','severe_difficulty_breathing'} and (
                    UNSURE.search(prefix+cue_local) or
                    re.search(r'\bdegil (?:mi|demiyorum)\b',cue_local)):
                value='bilmiyorum'
            if token in {'sudden_face_droop','sudden_one_sided_weakness','sudden_speech_difficulty'} and re.search(r'\b(?:kaydi|gucsuzlesti|konusamiyorum)\b',local) and 'gecti' in local:
                value='var'  # A reported sudden event is not erased just because it resolved.
            facts[token]=value
            if token=='headache' and value=='var' and re.search(r'\bzonkluyor\b',local):
                context['headache_quality']='throbbing'
            elif token=='headache' and value=='var' and HEADACHE_PRESSURE.search(clause[start:end]):
                context.setdefault('headache_quality','pressing')  # context only, never a model feature
            # Intensity inside the matched headache phrase only; never a model feature.
            intensity=re.search(r'\b(cok fena|cok|fena|asiri|hafif|biraz)\b',clause[start:end]) if token=='headache' and value=='var' else None
            if intensity:
                context['headache_severity']='mild' if intensity[1] in ('hafif','biraz') else 'severe'
            mentions.append({'symptom':token,'value':value,'evidence':clause[start:end]})
    # Timing/trigger context only; never a symptom fact or model feature. Set only
    # for an affirmative own-complaint clause ("Geceleri öksürüğüm artıyor").
    for clause in clauses:
        if re.search(r'\b(?:annem|babam|arkadasim|esim|cocugum|olursa|olsaydi|ornek|ornegin)\b',clause):continue
        if polarity(clause)!='var' or re.search(r'\b\w+m[iu]yor\w*\b|\b\w+m[ae]d[iu]m?\b',clause):continue
        if re.search(r'\bgeceleri\b',clause) and re.search(r'\b(?:artiyor|oluyor|kotulesiyor|siddetleniyor|uyandiriyor)\b',clause):
            context['worse_at_night']='var'
        if re.search(r'\byemek(?:ler)?(?:den|ten) sonra\b',clause):
            context['worse_after_meals']='var'
        if re.search(r'\b(?:merdiven|yokus) cikarken\b|\byururken\b|\befor sirasinda\b',clause):
            context['exertional']='var'
    # A short answer is bound ONLY to the single outstanding question.
    stripped=normalized.strip(' .!?')
    if not facts and pending and not re.search(r'\b(?:nedir|ne demek|nasil|neden|hakkinda)\b',normalized):
        if re.fullmatch(r'(?:hayir[, ]*)?(?:yok|hayir|olmuyor|degil)',stripped):
            facts[pending]='yok'
        elif re.fullmatch(r'(?:evet[, ]*)?(?:var|evet|oluyor)',stripped):
            facts[pending]='var'
        elif re.fullmatch(r'(?:bilmiyorum|emin degil(?:im)?|hatirlamiyorum)',stripped):
            facts[pending]='bilmiyorum'
        elif pending=='persistent_sudden_chest_pain' and re.match(r'^(?:evet|hayir)\b',stripped) and UNSURE.search(stripped):
            facts[pending]='bilmiyorum'
        elif pending=='persistent_sudden_chest_pain' and re.fullmatch(
                r'evet[,; ]+(?:aniden|birden) basladi(?: ve gecmiyor)?',stripped):
            facts[pending]='var'
        elif pending=='persistent_sudden_chest_pain' and re.search(
                r'\b(?:aniden baslamadi|birden baslamadi|gecti|geciyor)\b',stripped):
            facts[pending]='yok'
        elif re.match(r'^(?:evet|hayir)\s*[,;]',stripped):
            # A leading answer with elaboration binds only when no other explicit
            # symptom was reported. "Evet, gözlerim sulanıyor" must not confirm
            # a pending question about spread between eyes.
            facts[pending]='var' if stripped.startswith('evet') else 'yok'
        if facts: mentions.append({'symptom':pending,'value':facts[pending],'evidence':stripped})
    if 'unable_to_swallow' in facts:
        triage['unable_to_swallow']=facts.pop('unable_to_swallow')
    # Duration is kept as conversational context, never fabricated into a model symptom.
    durations=re.findall(r'\b(?:(?:\d+|bir|iki|uc|dort|bes|alti|yedi) (?:gundur|haftadir|aydir|saattir)'
        # Explicit relative onset phrases only; context, never a model symptom.
        r'|(?:dun|dun gece|dun aksam|dun sabah|bugun|bu sabah|bu aksam|gecen hafta) basladi'
        r'|(?:dunden|dun geceden|dun aksamdan|dun sabahtan|bugunden|bu sabahtan|bu aksamdan|gecen haftadan) beri)\b',normalized)
    # A bare time word is accepted only as the whole message ("Dün.", "Bu sabah").
    if not durations and re.fullmatch(r'(?:dun|dun gece|dun aksam|bugun|bu sabah|bu aksam)',stripped):
        durations=[stripped]
    return {'facts':facts,'triage':triage,'context':context,'mentions':mentions,'clarifications':list(dict.fromkeys(unclear)),
            'durations':durations,'recall':bool(INTENTS.search(normalized)),
            'greeting':bool(re.fullmatch(r'(?:merhaba|selam|iyi gunler|tesekkurler|tesekkur ederim)[.! ]*',normalized))}
