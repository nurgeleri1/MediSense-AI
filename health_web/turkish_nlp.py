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


# Spoken/typed forms rewritten to the written form before matching. Closed rules,
# not fuzzy matching: "ağrıyo" -> "ağrıyor", "dönüyom" -> "dönüyorum",
# "hapşuruyorum" (ı typed as u) -> "hapşırıyorum". Only this closed verb-stem list
# is rewritten; cough/sneeze keep their own spoken-form patterns ("öksürüyo",
# "hapşırmıyo") and every other word (e.g. "radyo") is untouched.
_SPOKEN_STEMS=(r'agri|agrimi|donu|donmu|bulani|bulanmi|kasini|kasinmi|sulani|sulanmi|'
               r'yani|yanmi|aci|sisi|kizari|zonklu')
_SPELLING=[(re.compile(r'\b('+_SPOKEN_STEMS+r')yom(?=$|[\s.,!?;:])'),r'\1yorum'),
           (re.compile(r'\b('+_SPOKEN_STEMS+r')yo(?=$|[\s.,!?;:])'),r'\1yor'),
           (re.compile(r'\bhapsuruyor'),'hapsiriyor'),
           (re.compile(r'\bhapsurdum\b'),'hapsirdim')]


def spelling(normalized):
    for pattern,replacement in _SPELLING:
        normalized=pattern.sub(replacement,normalized)
    return normalized


# Words that may stand between a body site and its verb in everyday speech
# ("burnum SÜREKLİ akıyor", "gözlerim DE kaşınıyor", "karnım DAHA ÇOK ağrıyor",
# "karnımda ARA ARA kramplar"). Closed list only: it never changes which symptom
# a phrase names, it only stops these words from hiding an explicit complaint.
FILL = (r'(?:(?:de|da|surekli|hep|ara ara|bazen|biraz|cok|daha cok|daha fazla|yine|gene|hala|'
        r'arka arkaya|epey|cok fena|fena) )*')
# D1: possessive body sites after which FILL words are accepted in EVERY phrase that
# starts with the site ("midem DE bulanıyor", "sesim DE kısıldı", "iştahım DA kesildi").
# Applied once in patterns(); the reviewed phrase lists themselves are unchanged.
FILL_SITES = ('midem', 'midemde', 'sesim', 'istahim', 'burnum', 'bogazim', 'karnim', 'karnimda',
              'karnima', 'gozum', 'gozlerim', 'gozumde', 'gozlerimde', 'kaslarim', 'sirtim', 'belim',
              'kulagim', 'disim', 'dislerim', 'boynumda', 'basim', 'kafam', 'cildim', 'derim',
              'agzim', 'nefesim', 'bacagim', 'ayagim', 'ellerim', 'ayaklarim', 'bacaklarim')


def with_fill(value):
    """Insert FILL right after a leading possessive site, unless already present."""
    for site in FILL_SITES:
        if value.startswith(site+' ') and not value[len(site)+1:].startswith(FILL):
            return site+' '+FILL+value[len(site)+1:]
    return value


# D2: colour/texture words that may precede a finding noun ("gözümde SARIMSI
# çapaklanma"); the word is kept as context, never as a separate symptom.
QUALITY = r'(?:sari|sarimsi|yesil|yesilimsi|beyaz|beyazimsi|koyu|yogun|yapiskan|kalin|irinli)'
QUALITIES = r'(?:' + QUALITY + r' )*'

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
 'itchy_eyes':[r'gozum '+FILL+r'kasiniyor'],
 'redness_of_eyes':[r'gozum kizardi',r'gozum kizarik',r'goz(?:um|lerim) kizariyor'],
 'watery_eyes':[r'goz(?:um|lerim) '+FILL+r'sulaniyor'],
 # Site-bound cramps; a bare "kramplar" next to karın/mide is mapped in extract().
 'abdominal_cramps':[r'karnima '+FILL+r'kramp(?:lar)? (?:giriyor|oluyor)',r'karnimda '+FILL+r'kramp(?:lar)?',
                     r'karin kramplari',r'midemde '+FILL+r'kramp(?:lar)?'],
 # Göğüs/kalp bölgesinde sıkışma, baskı, daralma, ağırlık. Günlük dilde "kalbim sıkışıyor"
 # göğüste sıkışmayı anlatır; çarpıntı (palpitations) ile karıştırılmaz. Olumlu biçimler.
 'chest_tightness':[r'(?:gogsum|kalbim) (?:cok )?(?:sikisiyor|sikisti|daraliyor|daraldi)',
     r'(?:gogsum|kalbim)(?:de|un ustunde|un uzerinde|in ustunde|in uzerinde) (?:bir )?(?:baski|sikisma|sikisiklik|daralma|agirlik)(?: hissi)?',
     r'goguste (?:bir )?(?:baski|sikisma|sikisiklik|daralma|agirlik)(?: hissi)?',
     r'(?:gogsumu|kalbimi) sikistiriyor',r'(?:gogus|kalp) sikismasi'],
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
 'runny_nose':[r'burnum '+FILL+r'aki(?:yor|yo|ntili)',r'burun akinti(?:si|m)',r'burnumun akmasi'],
 'blocked_nose':[r'burnum tikali',r'burun tikanikli(?:gi|gim)'],
 'abdominal_pain':[r'karnim '+FILL+r'agriyor',r'karin agri(?:si|m)',r'karnimda '+FILL+r'agri',
     # D3: pain at a stated side/part of the abdomen ("karnımın sağ alt tarafında ağrı var").
     # The side stays in abdominal_safety context/triage (right-lower urgency unchanged);
     # "sol alt / sağ üst ... -inda/kısmında" keep their existing specific tokens.
     r'karnimin (?:(?:sag|sol) )?(?:(?:alt|ust) )?(?:tarafinda|tarafi|bolgesinde|bolgesi) '+FILL+r'agri(?:yor|m|si)?',
     r'karnimin sag alt(?:inda| kisminda) '+FILL+r'agri(?:yor|m|si)?',
     r'karnimin sol ust(?:unde| kisminda) '+FILL+r'agri(?:yor|m|si)?'],
 'stomach_pain':[r'midem agriyor',r'mide agri(?:si|m)'],
 'palpitations':[r'carpinti(?:m)?',r'kalbim (?:hizli )?carpiyor'],
 'nausea':[r'midem bulaniyor',r'mide bulanti(?:si|m)',r'bulanti(?:m)?'],
 'vomiting':[r'kusuyorum',r'kustum',r'kusma(?:m)?'],
 # Everyday stool wording; "sık tuvalete çıkmak" alone stays ambiguous (see extract()).
 'diarrhoea':[r'ishal(?:im)?',r'ishal oldum',r'diskim '+FILL+r'(?:sulu|su gibi)',r'sulu diski(?:m)?',
              r'diskim (?:sulu|su gibi) geliyor'],
 # Loss of appetite: "iştahım yok" is a positive complaint despite "yok" (see extract()).
 'loss_of_appetite':[r'istahsiz(?:im|lik|ligim)?',r'(?:hic )?istahim (?:hic )?(?:yok|kalmadi)',
                     r'istahim (?:yerinde|normal|var)',
                     # D3: "iştahım (da) kesildi / azaldı / kaçtı".
                     r'istahim (?:kesildi|azaldi|kacti)'],
 'constipation':[r'kabiz(?:im|lik|ligim)?'], 'sore_throat':[r'bogazim '+FILL+r'agriyor',r'bogaz agri(?:si|m)'],
 'difficulty_swallowing':[r'yutkunmakta zorlaniyorum',r'yutmakta zorlaniyorum',r'yutma guclugu(?:m)?',r'yutkunma guclugu(?:m)?',
     # D3: "yutkunurken zorlanıyorum" (difficulty, not pain while swallowing).
     r'(?:yutkunurken|yutarken) '+FILL+r'zorlaniyorum',r'yutkunmakta '+FILL+r'gucluk cekiyorum'],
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
 # Ankle/foot injury (stage 1). First-person, explicit forms only; "yatağa düştüm"
 # (fell ill) and third-person "düştü" are excluded. Context lives in trauma_safety.
 'recent_injury':[r'(?<!yataga )dustum',r'dustugum(?:de|den beri|den)?',r'takilip dustum',
     r'dusup (?:ayagimi|ayak bilegimi|bilegimi)',r'burktum',r'burkuldu',r'burkulmus',
     r'(?:ayagimi|ayak bilegimi|bilegimi) (?:incittim|carptim|vurdum)',r'incittim',r'carptim',
     r'sakatlandim',r'yaralandim',r'(?:ayagim|ayak bilegim|bilegim) (?:dondu|kivrildi|bukuldu|incindi)'],
 'ankle_pain':[r'ayak bilegim (?:(?:cok fena|cok siddetli|cok|fena|asiri|hafif|biraz|siddetli) )?agri(?:yor|di)',
     r'ayak bilegim(?:de|in)? (?:(?:cok|siddetli|hafif) )?agri(?:si|m)?',r'ayak bilegim sizliyor'],
 'ankle_swelling':[r'ayak bilegim (?:(?:cok|biraz) )?(?:sisti|sismis|sisik|sisiyor)',
     r'ayak bilegimde (?:(?:cok|biraz) )?sislik'],
 'foot_or_toe_pain':[r'ayagim (?:(?:cok fena|cok siddetli|cok|fena|asiri|hafif|biraz|siddetli) )?agri(?:yor|di)',
     r'ayagimda (?:(?:cok|siddetli|hafif) )?agri',r'ayak parmag(?:im|imda|larim) (?:cok )?agri(?:yor)?'],
 'foot_or_toe_swelling':[r'ayagim (?:(?:cok|biraz) )?(?:sisti|sismis|sisik|sisiyor)',
     r'ayagimda (?:(?:cok|biraz) )?sislik',r'ayak parmag(?:im|larim) (?:sisti|sismis)'],
 # Site-bound only: "dudaklarım morardı" is a breathing sign, never bruising.
 'bruising':[r'(?:ayak bilegim|ayagim|ayak parmagim)(?:de|da)? (?:morardi|morarmis|mosmor)',
     r'(?:ayak bilegimde|ayagimda) (?:morarma|morluk)',r'morluk(?: var)?'],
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
            entries.append((token,re.compile(r'(?<!\w)(?:'+with_fill(value)+r')(?!\w)')))
    for token,values in {
        'blocked_nose':[r'burnum tikali'],
        'itchy_eyes':[r'gozlerim '+FILL+r'kasiniyor',r'goz(?:lerim|lerimde|umde|de)? kasinti(?:si|m)?'],
        'redness_of_eyes':[r'gozlerim kizardi',r'gozlerim kizarik',r'goz(?:lerimde|umde|de)? kizarikli(?:gi|k|gim)'],
        'hoarse_voice':[r'sesim kisik',r'sesim kisildi',
                        # D3: other everyday forms of a hoarse voice.
                        r'sesim kisilmis',r'sesim boguk',r'sesim bogulaklasti',r'sesim bogulmus'],
        'sensitivity_to_light':[r'isiga hassas(?:im|iyet)?',r'isiktan rahatsiz ol(?:uyorum|muyorum)',
                                r'isik (?:beni )?rahatsiz (?:ediyor|etmiyor)',
                                r'isiga (?:bakinca|bakarken|baktigimda) rahatsiz ol(?:uyorum|muyorum)',
                                r'isiga bakamiyorum',r'isik gozumu rahatsiz (?:ediyor|etmiyor)',
                                # D3: light making the (head/eye) pain worse. Positive forms only.
                                r'isiga (?:bakinca|bakarken|baktigimda) (?:basimin |bas |goz )?(?:agrim|agrisi|agri) '
                                + FILL + r'artiyor',
                                r'isik (?:basimi|gozumu|gozlerimi) agritiyor'],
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
        # D2/D3: a colour/texture word may precede it ("gözümde sarımsı çapaklanma");
        # "çapaklı", "göz çapağı" and eye discharge ("gözümde akıntı") are the same finding.
        'eye_discharge':[r'goz(?:um|lerim)(?:de)? capak(?:laniyor|lanmis|lanma|landi)?',
                         r'goz(?:um|lerim)(?:de)? '+QUALITIES+r'capak(?:laniyor|lanmis|lanma|landi|li|lar)?',
                         r'goz capag(?:i|im)',r'goz(?:umde|lerimde) '+QUALITIES+r'akinti',
                         r'goz(?:umden|lerimden) '+QUALITIES+r'akinti (?:geliyor|var)'],
        # Positive forms only; "bulanik gormuyorum" matches nothing.
        'blurred_vision':[r'bulanik goruyorum',r'goz(?:um|lerim) bulanik goruyor',r'gorusum bulaniklasti'],
        'painful_urination':[r'idrar yaparken agri(?:m)?'],
        'frequent_urination':[r'sik idrara cikiyorum'],
        'burning_micturition':[r'cisimi yaparken yaniyor',r'idrar yaparken yaniyor',r'idrar yaparken yanma'],
        'ear_pain':[r'kulagim agriyor'],
        'toothache':[r'disim agriyor'],
        'leg_pain':[r'bacagim agriyor'],
    }.items():
        for value in values:entries.append((token,re.compile(r'(?<!\w)(?:'+with_fill(value)+r')(?!\w)')))
    return entries


PATTERNS=patterns()
# Bare coordinated eye fragments ("..., kızarıklık var ve sürekli sulanıyor").
# Used only when the preceding clause is an explicit eye site or eye fragment.
# D6: "çapaklı/çapaklar/çapaklandı" and "akıntı" fragments, optionally with a colour word.
EYE_FRAGMENTS=(('itchy_eyes',r'kasinti(?:m)?|kasiniyor'),
               ('redness_of_eyes',r'kizariklik|kizariyor|kizardi|kizarmiyor'),
               ('watery_eyes',r'sulaniyor|sulanma|sulanmiyor'),
               ('eye_discharge',r'capak|capaklaniyor|capaklanmis|capaklanma|'
                                +QUALITIES+r'(?:capak|capaklaniyor|capaklanmis|capaklanma|capaklandi|capakli|capaklar|akinti)'))
HEADACHE_PRESSURE=re.compile(r'\b(?:baski|sikis\w*|sikistiril\w*)\b')


def polarity(text):
    if re.search(r'\b(?:baslamadim|artmiyor|artmadi)\b',text):return 'yok'
    uncertainty=[m.span() for m in UNSURE.finditer(text)]
    # The "değilim" in "emin değilim" is uncertainty, not symptom denial.
    cues=[(m.start(),'yok') for m in NEG.finditer(text)
          if not any(start<=m.start() and m.end()<=end for start,end in uncertainty)]
    cues += [(m.start(),'bilmiyorum') for m in UNSURE.finditer(text)]
    cues += [(m.start(),'var') for m in POS.finditer(text)]
    if re.search(r'\b(?:oksurm(?:uyorum|uyom|uyo|edim)|hapsirm(?:iyorum|iyom|iyo)|kusmuyorum|kusmadim|terlemiyorum|titremiyorum|agrimiyor|donmuyor|bulanmiyor|akm(?:iyor|iyo)|zorlanmiyorum|kasinmiyor|kizarmiyor|sulanmiyor|daralmiyor'
                 r'|dusmedim|burkmadim|burkulmadi|incitmedim|carpmadim|sakatlanmadim|yaralanmadim|sismiyor|sismemis|morarmadi)\b',text):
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
    normalized=spelling(fold(text))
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
    # Ankle/foot injury context and red flags: context only, never model facts.
    try:
        from .trauma_safety import parse as trauma_parse
    except ImportError:
        from trauma_safety import parse as trauma_parse
    context.update(trauma_parse(normalized))
    unclear=[]
    # "Sık tuvalete çıkıyorum" alone may mean urine or stool: ask. With explicit stool
    # wording in the same message (ishal, sulu dışkı) it is bowel frequency, kept as
    # context only (no model feature exists for it); never guessed as urination.
    toilet=re.search(r'\b(?:sik sik tuvalete (?:gidiyorum|cikiyorum)|tuvalete (?:normalden )?(?:daha )?'
                     r'(?:sik(?: sik)?|cok sik|surekli|sikca) (?:gidiyorum|cikiyorum))\b',normalized)
    stool=re.search(r'\b(?:ishal\w*|sulu diski\w*|diskim\w*)\b',normalized)
    if toilet and stool:
        context['frequent_bowel_movements']='var'
    elif toilet:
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
        # D5: eyelids stuck together (e.g. on waking). Context only: not a symptom token,
        # never sent to the model or used as disease evidence. Positive verb forms only;
        # the clause polarity keeps "değil" as "yok" and "galiba" as "bilmiyorum".
        if re.search(r'\b(?:goz )?kapaklarim (?:birbirine )?yapis(?:iyor|mis|ik|ti)\w*|\bgozlerim (?:birbirine )?yapis(?:iyor|mis|ik|ti)\w*',clause):
            context['eyelids_stuck']=polarity(clause)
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
        # "Ayak bileğim ağrıyor ama şişmedi / morarma yok": a bare swelling or
        # bruising fragment inherits only an explicit ankle/foot site in the
        # directly preceding clause of the same sentence.
        if index and joiners[index-1] in (',','ve','ama','fakat','ancak'):
            injury_site=('ankle' if re.search(r'\bayak bileg\w*',clauses[index-1]) else
                         'foot' if re.search(r'\b(?:ayag\w*|ayak parmag\w*)',clauses[index-1]) else None)
            if injury_site:
                if re.fullmatch(r'(?:hic )?(?:sisti|sismis|sisiyor|sismedi|sismiyor|sismemis|sislik(?: var| yok)?)(?: (?:var|yok|degil|emin degilim))?',clause):
                    candidates=[(0,len(clause),'ankle_swelling' if injury_site=='ankle' else 'foot_or_toe_swelling')]
                elif re.fullmatch(r'(?:hic )?(?:morardi|morarmadi|morarmis|morluk)(?: (?:var|yok|emin degilim))?',clause):
                    candidates=[(0,len(clause),'bruising')]
        if re.search(r'\bgoz\w*\b',clause) or eye_fragment:eye_ctx=index
        # A bare "kramp(lar)" in a clause that names the abdomen ("karnımda ara ara
        # kramplar oluyor") is an abdominal cramp, not the generic muscle-cramp label:
        # otherwise the site is lost and leg-cramp questions follow.
        if re.search(r'\b(?:karn\w*|karin\w*|mide\w*)\b',clause):
            candidates=[(s,e,'abdominal_cramps' if t=='cramps' else t) for s,e,t in candidates]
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
                              (r'burnum '+FILL+r'akm(?:iyor|iyo)','runny_nose'),
                              (r'basim donmuyor','dizziness'),
                              # "Midem (de) bulanmıyor": "midem" gets FILL via with_fill().
                              (r'midem bulanmiyor','nausea'),
                              (r'kaslarim (?:da )?agrimiyor','muscle_pain'),
                              (r'bogazim '+FILL+r'agrimiyor','sore_throat'),
                              (r'yutkunmakta zorlanmiyorum','difficulty_swallowing'),
                              (r'(?:yutkunurken|yutarken) '+FILL+r'zorlanmiyorum','difficulty_swallowing'),
                              (r'basim zonklamiyor','headache'),(r'(?:gogsum|kalbim) (?:sikismiyor|daralmiyor)','chest_tightness'),
                              (r'cisimi yaparken yanmiyor','burning_micturition'),
                              (r'idrar yaparken yanmiyor','burning_micturition'),
                              (r'goz(?:um|lerim) '+FILL+r'kasinmiyor','itchy_eyes'),
                              (r'(?:cildim|derim) kasinmiyor','itching'),
                              (r'goz(?:um|lerim) kizarmiyor','redness_of_eyes'),
                              (r'goz(?:um|lerim) '+FILL+r'sulanmiyor','watery_eyes'),
                              (r'karnim '+FILL+r'agrimiyor','abdominal_pain'),
                              (r'dis(?:im|lerim) agrimiyor','toothache'),
                              (r'gogsum agrimiyor','chest_pain'),
                              # Ankle/foot injury denials ("düşmedim", "şişmedi", "morarmadı").
                              (r'(?:dusmedim|burkmadim|incitmedim|carpmadim|sakatlanmadim|yaralanmadim)','recent_injury'),
                              (r'(?:ayak bilegim|bilegim) burkulmadi','recent_injury'),
                              (r'ayak bilegim agrimiyor','ankle_pain'),(r'ayagim agrimiyor','foot_or_toe_pain'),
                              (r'ayak bilegim (?:sismedi|sismiyor|sismemis)','ankle_swelling'),
                              (r'ayagim (?:sismedi|sismiyor|sismemis)','foot_or_toe_swelling'),
                              (r'(?:ayak bilegim|ayagim) morarmadi','bruising')]:
            m=re.search(r'\b'+with_fill(pattern)+r'\b',clause)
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
            if token=='loss_of_appetite':
                phrase=clause[start:end]
                if re.search(r'\bistahim '+FILL+r'(?:yerinde|normal|var)\b',phrase):
                    value='yok'  # "İştahım yerinde": appetite is fine, the complaint is denied.
                elif (re.search(r'\bistahim '+FILL+r'(?:hic )?(?:yok|kalmadi)\b',phrase)
                        and not UNSURE.search(prefix+cue_local)):
                    value='var'  # "İştahım yok" reports loss of appetite despite the word "yok".
            facts[token]=value
            # D2: colour/texture of an eye discharge, kept as context only.
            if token=='eye_discharge' and value=='var':
                quality=re.search(r'\b'+QUALITY+r'\b',clause[start:end])
                if quality:context['eye_discharge_quality']=quality[0]
            # D4: dry or productive cough, kept as context only; cough itself stays the
            # model input. Only wording directly attached to the cough counts.
            if token=='cough' and value=='var':
                if re.search(r'\bkuru(?: kuru)? (?:bir )?oksur\w*|\boksuru\w* kuru\b',clause):
                    context['cough_type']='dry'
                elif re.search(r'\bbalgamli (?:bir )?oksur\w*|\boksururken balgam\w*|\bbalgam (?:cikariyorum|geliyor)\b',clause):
                    context['cough_type']='productive'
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
        if re.search(r'\byemek(?:ler)?(?:den|ten) sonra\b|\b(?:yemek )?yedikten sonra\b',clause):
            context['worse_after_meals']='var'
        # Outdoor trigger ("dışarı çıktığımda şikâyetlerim artıyor"): an explicit increase
        # verb is required, so "dışarı çıktım" alone records nothing.
        if (re.search(r'\b(?:disari(?:ya)? (?:ciktigimda|cikinca|ciktigim zaman)|disarida|acik havada)\b',clause)
                and re.search(r'\b(?:artiyor|kotulesiyor|siddetleniyor|fazlalasiyor|basliyor|oluyor)\b',clause)):
            context['outdoor_trigger']='var'
        if re.search(r'\b(?:merdiven|yokus) cikarken\b|\byururken\b|\befor sirasinda\b',clause):
            context['exertional']='var'
        # Trigger and onset wording of a complaint reported in the same clause
        # ("Aniden ayağa kalkınca başım dönüyor"). Context only, never a model feature;
        # the keys avoid *_onset/_location so candidate eligibility is unaffected.
        if any(m['value']=='var' and m['evidence'] in clause for m in mentions):
            if re.search(r'\b(?:ayaga kalk(?:inca|tigimda|arken|tigim zaman)'
                         r'|(?:oturdugum|yattigim) yerden kalk(?:inca|tigimda|arken)'
                         r'|yataktan kalk(?:inca|tigimda|arken))\b',clause):
                context['positional_trigger']='standing_up'
            if re.search(r'\b(?:aniden|birden|birdenbire)\b',clause):
                context['sudden_start']='var'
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
