"""Conservative local Turkish phrase extraction, not a general-purpose LLM.

Only explicit, supported mentions become facts. Keep source token distinctions.
"""
import re
import unicodedata
try:
    from .labels import LABELS, AMBIGUOUS
    from . import colloquial, site_verbs
except ImportError:
    from labels import LABELS, AMBIGUOUS
    import colloquial, site_verbs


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
    # Everyday-Turkish layer (verb endings, shortenings, everyday words); see colloquial.py.
    return colloquial.normalize(normalized)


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
 'urinary_hesitancy':[r'idrara baslamakta zorlaniyorum',
     # 2026-12-08: "çişim zor başlıyor" ("çiş" -> "idrar" by colloquial.py).
     r'idrar(?:im|a)? (?:\w+ )?(?:zor|gec|gec gec|gucluk(?:le)?) basliyor',r'idrara (?:zor|gucluk(?:le)?) basliyorum',
     r'idrar(?:a)? baslamakta (?:zorlaniyorum|gucluk cekiyorum)'],
 'weak_urine_stream':[r'idrarim zayif akiyor',
     r'idrar(?:im)? (?:\w+ ){0,4}(?:ince|zayif|damla damla|kesik kesik) (?:akiyor|geliyor)'],
 # Bladder control alone is not an emergency (2026-12-08); with back pain red_flags calls 112.
 'involuntary_urination':[r'idrar(?:imi|i)? (?:\w+ )?(?:tutamiyorum|kaciriyorum)',r'idrar kacirmam(?: var)?',
     r'altima kaciriyorum'],
 'nocturia':[r'gece(?:leri)? (?:\S+ ){0,3}(?:idrara|tuvalete|idrar yapmaya) kalkiyorum'],
 'hearing_difficulty':[r'(?:kulagim|kulaklarim|o kulak|o kulagim)? ?(?:az|zor) duyuyor(?:um)?',
     r'(?:dogru duzgun|iyi|net|tam) duy(?:mu|ami)yor(?:um)?',r'sesler uzaktan geliyor'],
 'loss_of_interest':[r'hic ?bi(?:r)? ?s(?:ey|i)den (?:zevk|keyif) al(?:mi|ami)yorum',
     r'hic ?bi(?:r)? ?s(?:ey|i) (?:bana )?(?:zevk|keyif) vermiyor',
     r'canim hic ?bi(?:r)? ?s(?:ey|i) yapmak istemiyor',r'canim (?:bir|bi) s(?:ey|i) yapmak istemiyor',
     r'eskiden sevdigim seyler(?:den)? (?:artik )?(?:zevk|keyif) (?:al(?:mi|ami)yorum|vermiyor)'],
 'persistent_low_mood':[r'(?:hep|surekli|uzun suredir|haftalardir|aylardir) (?:bir |bi )?(?:mutsuzluk|keder|huzun|'
     r'karamsarlik)(?: var)?',r'icimde (?:hep )?(?:bir |bi )?(?:mutsuzluk|huzun|keder)',
     r'(?:hep|surekli|haftalardir|aylardir) (?:cok )?(?:mutsuzum|uzgunum|keyifsizim|moralim bozuk)'],
 'regurgitation':[r'(?:bogazima|agzima) eksi (?:bir s(?:ey|i)|su|sivi|bisey)? ?(?:geliyor|geri geliyor|kaciyor)',
     # 2026-12-09: bitter taste too, and food/stomach contents coming back ("yediklerim geri geliyor").
     r'(?:bogazima|agzima) (?:eksi|aci) (?:bir s(?:ey|i)|su|sivi|bisey|tat|bir tat)? ?(?:geliyor|geri geliyor|kaciyor|doluyor)',
     r'(?:yemek|yemegim|yediklerim|yedigim\w*|mide (?:suyu|suyum|icerigi|asidi)|asit) (?:\w+ )?'
     r'(?:geri (?:geliyor|kaciyor|donuyor)|agzima (?:geliyor|kaciyor)|bogazima (?:geliyor|kaciyor))'],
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
                     r'karin kramplari',r'midemde '+FILL+r'kramp(?:lar)?',
                     # Everyday forms: "karnım kramp yapıyor", "karnım kasılıyor/sancıyor", "midem kramp".
                     r'karnim '+FILL+r'(?:kramp(?:lar)? (?:yapiyor|giriyor|oluyor)|kasiliyor|kasildi|sanciyor|sancidi)',
                     r'midem '+FILL+r'(?:kramp(?:lar)?(?: (?:yapiyor|giriyor|oluyor))?|kasiliyor|sanciyor)'],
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
             # Time/persistence fillers ("başım hâlâ / yine / sürekli ağrıyor"); FILL is closed.
             r'(?:basim|kafam) '+FILL+r'agri(?:yor|di)',
             # Pressure wording: "başım mengene gibi sıkıyor" (2026-12-08).
             r'(?:basim|kafam) '+FILL+r'(?:mengene gibi |sanki )?sikiyor',
             # Pressure-type headache wording (positive forms only).
             r'basimda baski(?: hissi)?',r'basimin (?:iki|her iki|bir) tarafinda baski',
             r'basimda sikisma(?: hissi)?',r'(?:basim|kafam) sikisiyor',r'(?:basim|kafam) sikistiriliyor',
             # Everyday intensity idiom: "kafam çatlıyor" (head splitting).
             r'(?:basim|kafam) '+FILL+r'(?:catliyor|catlayacak|catlayacak gibi)'],
 # "Üşüyorum titriyorum": chills, not a hand tremor (the longer phrase wins over
 # "titriyorum"). "Titreme ile ateş": the look-ahead keeps the fever as well.
 'chills':[r'usuyorum',r'usume(?:m)?',r'usume hissi',r'usuyorum titriyorum',r'titriyorum usuyorum',
           r'titreme(?=(?: ile|yle) (?:yuksek )?ates)'],
 'cough':[r'oksur(?:uyorum|uyom|uyor|uyo|dum|uk|ugum|ugumun|ugumde|ugunuz|uyor olmak)',
          r'oksurmeye basla(?:dim|madim)'],
 'sneezing':[r'hapsir(?:iyorum|iyom|iyor|iyo|dim)'],
 'continuous_sneezing':[r'(?:surekli|araliksiz) hapsir(?:iyorum|iyom|iyor|iyo)'],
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
 'neck_tension':[r'boynumda gerginlik',r'boyun gerginli(?:gi|gim)',r'(?:ensem|boynum) (?:\w+ )?gergin(?:lesti)?'],
 'scalp_tenderness':[r'sacli derim(?:de)? hassas(?:iyet)?',r'sacli deri(?:de)? hassasiyet'],
 'dizziness':[r'basim (?:da )?(?:donuyor|dondu)',r'bas donme(?:si|m)'],
 'sweating':[r'terliyorum',r'terleme(?:m)?',r'terlemeye basl(?:iyorum|adim)'], 'trembling':[r'titriyorum',r'titredim',r'titreme(?:m|si)?',
     # Closed body-part list only: "sesim titriyor" (voice) is not hand/leg trembling.
     r'(?:elim|ellerim|ayagim|ayaklarim|bacagim|bacaklarim)(?: (?:ellerim|ayaklarim))? (?:titriyor|titredi|titreyip duruyor)'],
 'restlessness':[r'huzursuz(?:um|luk|lugum)?'], 'anxiety':[r'kaygili(?:yim)?',r'kaygi(?:m)?'],
 'breathlessness':[r'nefes darligi(?:m)?',r'nefesim daraliyor',r'nefes almakta gucluk',
                  r'nefes almakta zorlaniyorum',r'nefesim yetmiyor',
                  # Everyday forms (2026-12). At rest, or with other red flags, the independent
                  # red-flag layer still calls 112.
                  r'nefes nefese kal(?:iyorum|iyor|dim)',r'nefesim '+FILL+r'kesil(?:iyor|di)'],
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
     r'(?:cildim|derim) kasiniyor',
     # "kaşıntıdan duramıyorum / uyuyamıyorum" (2026-12-08).
     r'kasintidan (?:duramiyorum|uyuyamiyorum|olduyorum|deliriyorum|cildiriyorum)'],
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
# "gibi" after a listed intensifier ("bıçak gibi", "deli gibi") describes the symptom and is not
# uncertainty; any other "gibi" ("ateşim var gibi") still is. Fixed-width look-behinds, one per word.
GIBI_INTENSIFIERS=('deli','tas','bicak','igne','mengene','balyoz','catlayacak','patlayacak','kopacak','kum dolu',
                   'kum var','kum varmis','elektrik carpar','elektrik carpmis')
# 2026-12-08: a "gibi" that describes the shape/look of a finding ("nohut gibi (bir) şişlik", "elektrik
# çarpar gibi saniyelik ağrılar") is not uncertainty either: "gibi" followed within two words by a
# finding noun. "ağrı var gibi", "ateşim var gibi" (gibi at the end) stay uncertain.
GIBI_DESCRIBES=(r'(?!(?: \w+){0,2} (?:sislik|yumru|kitle|leke|agri|sizi|kabarcik|kabarik|sertlik|ben|olusum|'
                r'kabuk|pul|kizariklik|akinti)\w*)')
UNSURE = re.compile(r'\b(?:bilmiyorum|emin degilim|emin degil(?:im)?|belki|galiba|sanirim|olabilir|hatirlamiyorum|sanki|'
                    +''.join(r'(?<!\b'+word+r' )' for word in GIBI_INTENSIFIERS)+r'gibi'+GIBI_DESCRIBES+r')\b')
POS = re.compile(r'\b(?:var|oluyor|basladi|yasiyorum|hissediyorum|oldu)\b')
INTENTS = re.compile(r'\b(?:baska ne olabilir|baska hangi|baska bir ihtimal|sonuc ne|ne dusunuyorsun|ne olabilir)\b')

# 2026-12-08 (round 5). (1) Negative-verb complaints: "koku alamıyorum", "duyamıyorum",
# "göremiyorum", "bacağımı hissetmiyorum" ARE the complaint, not a denial. Their value is read
# from the words AFTER the phrase (extract(), NEGATIVE_FORM), so a following "yok/değil" still
# counts while the negative verb itself does not. (4) Missing everyday expressions.
SIZE_WORDS=(r'(?:findik|nohut|ceviz|bezelye|mercimek|leblebi|yumurta|misket|zeytin|uzum|kiraz|cekirdek|pinpon topu)'
            r'(?: tanesi)? (?:buyuklugunde|kadar|boyutunda|gibi)')
NEW_PHRASES = {
 'loss_of_smell':[r'koku(?:lari|yu)? (?:hic |pek |iyi |artik )?(?:alamiyorum|almiyorum|alamiyor|almiyor|duyamiyorum)',
     r'koku alma(?: duyum| hissim)? (?:yok|kayboldu|gitti|azaldi|kalmadi)',r'koku alamaz oldum',
     r'burnum (?:hic )?koku almiyor'],
 'hearing_difficulty':[r'(?<!agri )(?<!aci )(?:(?:sol |sag )?(?:kulagim|kulaklarim) )?(?:hic |pek |iyi )?duy(?:ami|mu)yorum',
     r'(?:kulagim|kulaklarim) (?:\w+ )?duy(?:ami|mu)yor',r'(?:sesleri|konusulanlari) (?:\w+ )?duy(?:ami|mu)yorum'],
 'diminished_vision':[r'(?:(?:sol |sag )?(?:gozum|gozlerim) )?(?:iyi |net |dogru duzgun |pek )?goremiyorum',
     r'(?:gozum|gozlerim) (?:\w+ )?(?:goremiyor|gormuyor)',r'gormem azaldi'],
 'insomnia':[r'uyku(?:m)? (?:hic )?tutmuyor',r'uykuya (?:hic )?dalamiyorum',r'uyuyamaz oldum',r'uykum (?:kacti|kaciyor)'],
 'difficulty_eating':[r'(?:yemek|bir sey|bisey|hicbir sey|hic bir sey) (?:hic )?yiyemiyorum'],
 'constipation':[r'(?:diski|buyuk tuvalet)(?:imi)? (?:hic |rahat )?yapamiyorum',r'diskilayamiyorum',
     r'(?:\w+ gundur|gunlerdir) diski yapamadim'],
 'numbness':[r'(?:kolumu|bacagimi|yuzumu) (?:hic |tam |pek )?(?:hissetmiyorum|hissedemiyorum)'],
 'loss_of_sensation':[r'(?:elimi|ellerimi|ayagimi|ayaklarimi|parmaklarimi|parmagimi|ayak parmaklarimi) '
     r'(?:hic |tam |pek )?(?:hissetmiyorum|hissedemiyorum)'],
 'joint_stiffness':[r'(?:dizimi|dizlerimi|dirsegimi|bilegimi|parmaklarimi|parmagimi) (?:tam |hic )?(?:bukemiyorum|katlayamiyorum)'],
 # (4) Movement-worse / rest-relieved pain; chest/breath clauses are dropped in extract().
 'pain_worse_movement':[r'(?:yurudukce|yuruyunce|hareket ettikce|hareket edince|hareket ettirince|kullandikca|'
     r'kullaninca|bastikca|basinca|egildikce|kaldirinca) (?:\w+ ){0,2}(?:artiyor|kotulesiyor|siddetleniyor|'
     r'daha (?:cok|fazla) agriyor|agriyor|aciyor)',
     r'(?:dinlenince|dinlendigimde|dinlenirken|istirahatte|durunca) (?:\w+ )?(?:geciyor|azaliyor|hafifliyor|'
     r'rahatliyor|kesiliyor)'],
 'facial_pain':[r'yuz(?:umde|de) (?:bir |bi )?(?:dolgunluk|basinc|baski|agirlik)(?: hissi)?',
     r'(?:alnimda|yanaklarimda|gozlerimin (?:etrafinda|cevresinde|arkasinda)|burnumun (?:etrafinda|cevresinde|'
     r'kokunde)) (?:bir |bi )?(?:dolgunluk|basinc|baski|agirlik|agri)'],
 'silvery_scales':[r'(?:gumus|gumusi|gumus renkli|gumus rengi|beyaz) (?:\w+ )?pul(?:lar|lanma|lu)?\w*',
     r'kalin (?:\w+ ){0,2}pul(?:lar|lanma)\w*'],
 'yellow_crust_ooze':[r'(?:sari|sarimsi|bal rengi) kabuklu (?:\w+ )?(?:yara|yaralar|lezyon|leke|sivilce)\w*'],
 'ring_shaped_rash':[r'halka (?:seklinde|gibi|biciminde)(?: (?:bir|bi))?(?: (?:leke|dokuntu|kizariklik|yara)\w*)?',
     r'(?:yuvarlak )?kenarlari kabarik(?: (?:leke|dokuntu)\w*)?'],
 'ingrowing_nail':[r'tirnag(?:im|imin|i)? (?:\w+ ){0,2}(?:batmis|batti|batiyor)',r'tirnak (?:batmasi|batmam)',
     r'batik tirnak'],
 'right_upper_abdominal_pain':[r'sag kaburga(?:m|mi|min|nin)? (?:alti|altinda|altim) (?:\w+ )?agri(?:yor|si|m)?'],
 'vaginal_itching':[r'(?:asagida|genital bolgemde|vajinamda|vajinal bolgemde|ozel bolgemde|cinsel bolgemde) '
     r'(?:\w+ ){0,2}(?:kasinti|kasiniyor)\w*'],
 'thick_white_vaginal_discharge':[r'beyaz(?:imsi)? (?:kesik kesik |kesilmis sut gibi |lor gibi |peynir gibi |yogun |koyu )?'
     r'(?:vajinal )?akinti\w*',r'(?:kesik kesik|lor gibi|peynir gibi|kesilmis sut gibi) (?:beyaz )?akinti\w*'],
 'decreased_heart_rate':[r'nabz(?:im)? (?:\w+ )?(?:dusuk|dustu|yavas|yavasladi)',
     r'kalbim (?:cok )?yavas (?:atiyor|carpiyor)'],
 # "bazen ishal bazen kabızlık": only the first "bazen" is matched (look-ahead), so diarrhoea and
 # constipation are still recorded; the alternation itself is the recurring bowel pattern.
 'recurrent_bowel_symptoms':[r'bazen(?= (?:ishal|kabiz)\w*(?: \w+){0,2} bazen (?:ishal|kabiz))'],
 # Food-related onset (2026-12-08): context for infectious gastroenteritis; never a model feature.
 'nausea':[r'midem (?:\w+ )?bulandi'],
 'neck_tension':[r'(?:ensem|boynum) (?:\w+ )?(?:tutuldu|tutuk|kaskati|kasildi|sertlesti)'],
 # Reducible groin lump (NHS Hernia: bigger on coughing, smaller lying down), 2026-12-08.
 'groin_lump_reducible':[r'(?:ikininca|ikindigimda|oksurunce|oksurdugumde|zorlaninca|ayaga kalkinca|ayakta) '
     r'(?:\w+ ){0,2}(?:cikiyor|beliriyor|buyuyor|sisiyor|belirginlesiyor)(?: \w+){0,3} (?:yatinca|uzaninca|yattigimda) '
     r'(?:\w+ )?(?:kayboluyor|kuculuyor|geciyor|iniyor|gidiyor|duzeliyor)',
     r'(?:yatinca|uzaninca|yattigimda) (?:\w+ )?(?:kayboluyor|kuculuyor|iniyor)'],
 'food_exposure':[r'(?:yedigim|ictigim|yedigimiz) (?:bir |bi )?(?:sey|seyler)(?: \w+)? (?:dokundu|bozdu|carpti)',
     r'(?:bir |bi )?(?:sey|yemek) dokundu',r'zehirlendim',r'(?:besin|gida|yemek)(?:ten|den)? zehirlenme\w*',
     r'(?:bozuk|bayat|kokmus|ekshimis) (?:bir |bi )?(?:\w+ )?(?:yedim|ictim)',
     r'(?:disarida|lokantada|restoranda|sokakta|dugunde|piknikte) (?:\w+ )?(?:yedikten sonra|yedim)'],
 'bruising':[r'(?<=sisti )(?:morardi|morarmis)',r'(?<=sismis )(?:morardi|morarmis)'],
 'weight_gain':[r'(?:hizla |cok |surekli )?kilo al(?:iyorum|dim|maya basladim)'],
 'hair_loss':[r'sac(?:larim|im) (?:\w+ )?(?:dokuluyor|dokuldu|azaldi|seyreldi|incel(?:di|iyor))',r'sac dokulme(?:si|m)'],
 # 2026-12-09: dandruff is a scalp finding wherever it is named ("kepeğim var", "kepeklendi").
 'flaky_scalp':[r'kepe(?:k|gim|klerim|klenme|klendi|kleniyor|klenmis)(?: var| oldu| yapti| yapiyor)?'],
 # Bald patch without a named site: "kel bir alan", "saçsız yerler" (the scalp is implied by "kel/saçsız").
 'scalp_bald_patch':[r'(?:kel|sacsiz) (?:bir |bi )?(?:yer|bolge|alan|leke|kisim|nokta)\w*',r'kellesme\w*',
     r'(?:para|bozuk para) (?:buyuklugunde|kadar) (?:\w+ )?(?:kel|sacsiz) \w+'],
 'bad_breath':[r'agz(?:im|imin kokusu) (?:\w+ )?(?:kokuyor|kotu kokuyor|agir kokuyor)',r'agiz koku(?:su|m)'],
 'flank_pain':[r'bel(?:imin|in) (?:sag |sol )?yan(?: tarafi| tarafinda| taraflari|i|inda)? (?:\w+ )?agri(?:yor|si|m)?',
     r'(?:sag|sol) (?:yan(?:im|imda)|bogrum|bogrumda) (?:\w+ )?agri(?:yor|si|m)?'],
 'burning_micturition':[r'idrarim (?:\w+ )?(?:yaniyor|yakiyor)',r'idrar(?:a| yapmak) (?:\w+ )?(?:yakiyor|aciyor)'],
 'blisters':[r'su topla(?:di|mis|yor|yan)\w*',r'su kabarcik\w*',r'icleri su dolu kabarcik\w*'],
 'contact_exposure':[r'(?:yeni )?(?:bir |bi )?(?:krem|sabun|deterjan|parfum|sampuan|boya|losyon|kozmetik|makyaj malzemesi|'
     r'yuzuk|kolye|saat kordonu) (?:\w+ )?(?:surdum|kullandim|kullanmaya basladim|degistirdim|taktim)'],
 'itching':[r'kasintili (?:\w+ ){0,2}(?:leke|dokuntu|kizariklik|yara|kabarik|sislik)\w*'],
 'burning_pain':[r'(?:ayaklarimda|ellerimde|ayagimda|elimde|bacaklarimda|parmaklarimda) (?:\w+ )?yanma'],
 'persistent_worry':[r'(?:surekli|hep|aylardir|haftalardir|devamli) (?:bir |bi )?(?:endise|kaygi|tasa)'
     r'(?: icindeyim| duyuyorum| var|m)?',r'(?:surekli|hep|devamli) endiseleniyorum',r'her seyi dert ediyorum'],
}
# Clause-level re-maps: a size comparison turns a site swelling into a mass (catalog label).
MASS_OF={'wrist_swelling':'wrist_mass','hand_or_finger_swelling':'hand_mass','eyelid_swelling':'eyelid_mass',
         'swollen_eye':'eyelid_mass','scrotal_swelling':'scrotal_mass'}
MASS_WORDING=re.compile(r'\b(?:'+SIZE_WORDS+r'|yumru\w*|kitle\w*)\b')
NOT_LOCOMOTOR=re.compile(r'\b(?:gogs\w*|gogus\w*|kalb\w*|kalp\w*|nefes\w*|karn\w*|mide\w*|bas(?:im|imda|imin)|kafa\w*)\b')
_NUMBERS={'bir':1,'iki':2,'uc':3,'dort':4,'bes':5,'alti':6,'yedi':7,'sekiz':8,'dokuz':9,'on':10}


def duration_class(durations):
    """'chronic' (about three months or more), 'long' (weeks) or None, from reported duration text only."""
    level=None
    for text in durations:
        words=text.split()
        if words[-1] in ('aylardir','yillardir','senelerdir','uzun suredir','cok uzun zamandir') or text in (
                'uzun suredir','cok uzun zamandir'):
            return 'chronic'
        if len(words)==2 and words[1] in ('yildir','senedir'):return 'chronic'
        if len(words)==2 and words[1]=='aydir':
            count=int(words[0]) if words[0].isdigit() else _NUMBERS.get(words[0],0)
            if count>=3:return 'chronic'
            level='long'
        if text in ('haftalardir','epey zamandir') or (len(words)==2 and words[1]=='haftadir' and
                (int(words[0]) if words[0].isdigit() else _NUMBERS.get(words[0],0))>=2):
            level='long'
    return level


# A complaint reported as lasting about three months or more answers the catalog's duration
# anchor for these groups (the anchor question itself asks exactly that).
CHRONIC_ANCHORS={
    'sinus_over_three_months':{'blocked_nose','facial_pain','loss_of_smell','runny_nose'},
    'persistent_back_pain':{'back_pain','lower_back_pain'},
    'recurrent_ear_symptoms':{'ear_pain','plugged_ear','ear_discharge','pus_draining_from_ear','hearing_difficulty'},
    'recurrent_bowel_symptoms':{'abdominal_cramps','abdominal_pain','bloating','diarrhoea','constipation'},
}
CHRONIC_DAYS=90  # "about three months or more", the same threshold as duration_class() 'chronic'
_UNIT_DAYS={'saattir':1/24,'gundur':1,'haftadir':7,'aydir':30,'yildir':365,'senedir':365}
# Open spans: (shortest, longest) in days. "aylardır/uzun süredir" stay chronic as in duration_class().
_OPEN_DAYS={'gunlerdir':(2,30),'haftalardir':(14,120),'aylardir':(90,None),'yillardir':(730,None),
            'senelerdir':(730,None),'uzun suredir':(90,None),'cok uzun zamandir':(90,None),'epey zamandir':(14,None)}


def duration_days(durations):
    """(shortest, longest) span in days that the stated durations allow; longest None = open. None if
    no duration was stated. Several durations: the longest stated one counts (it bounds the complaint)."""
    spans=[]
    for text in durations:
        words=text.split()
        if text in _OPEN_DAYS:
            spans.append(_OPEN_DAYS[text])
        elif len(words)==2 and words[1] in _UNIT_DAYS:
            count=int(words[0]) if words[0].isdigit() else _NUMBERS.get(words[0],0)
            if count:
                unit=_UNIT_DAYS[words[1]]
                spans.append((count*unit,(count+1)*unit))  # "1 haftadır" = at least 7, under 14 days
        elif re.match(r'(?:bugun|bu sabah|bu aksam)',text):
            spans.append((0,1))
        elif re.match(r'dun',text):
            spans.append((0.5,2))
        elif re.match(r'gecen hafta',text):
            spans.append((5,14))
    if not spans:
        return None
    low=max(s[0] for s in spans)
    high=None if any(s[1] is None for s in spans) else max(s[1] for s in spans)
    return low,high


# 2026-12-09: duration questions are answered by a stated duration instead of being asked.
# anchor: (reported complaints it belongs to, threshold in days, also 'yok' when clearly shorter).
# Only the pure-duration anchors are denied by a short duration; the "persistent OR recurrent"
# anchors can still be true for a short episode, so they are asked as a recurrence question instead.
DURATION_ANCHORS={
    'persistent_respiratory':({'cough','sputum','phlegm','mucoid_sputum','shortness_of_breath','breathlessness',
                               'wheezing'},CHRONIC_DAYS,True),
    'sinus_over_three_months':(CHRONIC_ANCHORS['sinus_over_three_months'],CHRONIC_DAYS,True),
    'vulvar_pain_over_three_months':({'vulvar_pain','touch_triggered_vulvar_pain'},CHRONIC_DAYS,True),
    'persistent_back_pain':(CHRONIC_ANCHORS['persistent_back_pain'],CHRONIC_DAYS,False),
    'recurrent_ear_symptoms':(CHRONIC_ANCHORS['recurrent_ear_symptoms'],CHRONIC_DAYS,False),
    'recurrent_bowel_symptoms':(CHRONIC_ANCHORS['recurrent_bowel_symptoms'],CHRONIC_DAYS,False),
    'persistent_constipation':({'constipation'},CHRONIC_DAYS,False),
    'pain_over_half_hour':({'abdominal_pain','abdominal_cramps','stomach_pain','sharp_abdominal_pain',
                            'lower_abdominal_pain','upper_abdominal_pain'},1/48,False),
}
# Source of each 3-month threshold (2026-12-09). checked_on only for a page that was opened and compared;
# NICE/CKS pages answered HTTP 403 and were not read, so they carry no date (see medisense source rule).
ROME_IV = dict(title='Rome Foundation · Rome IV Criteria', url='https://theromefoundation.org/rome-iv/rome-iv-criteria/')
DURATION_SOURCES={
    'recurrent_bowel_symptoms':dict(ROME_IV,checked_on='2026-12-09',verification='doğrulandı',
        quote='C1 Irritable Bowel Syndrome: "Recurrent abdominal pain on average at least 1 day/week in the last '
              '3 months" ... "Criteria fulfilled for the last 3 months with symptom onset at least 6 months prior '
              'to diagnosis"'),
    'persistent_constipation':dict(ROME_IV,checked_on='2026-12-09',verification='doğrulandı',
        quote='C2 Functional Constipation: "Criteria fulfilled for the last 3 months with symptom onset at least '
              '6 months prior to diagnosis"'),
    # NHS COPD symptoms (opened 2026-12-09, reviewed 2 Nov 2026) states no 3-month rule, only "coughing for
    # 3 weeks or more" as GP advice; NICE CKS COPD definition: 403, not read.
    'persistent_respiratory':dict(title='NHS · COPD symptoms',
        url='https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/symptoms/',
        verification='doğrulanmadı',
        note='3 ay projenin kronik eşiğidir; NHS sayfasında KOAH için süre eşiği yok, NICE CKS sayfası açılamadı (403).'),
    # NHS Back pain (opened 2026-12-09, reviewed 5 Mar 2026): "often improves on its own within a few weeks",
    # no chronic threshold; NICE NG59 and CKS low back pain: 403, not read.
    'persistent_back_pain':dict(title='NHS · Back pain', url='https://www.nhs.uk/conditions/back-pain/',
        verification='doğrulanmadı',
        note='3 ay projenin kronik eşiğidir; NHS sayfasında kronik bel ağrısı için süre yok, NICE NG59 açılamadı (403).'),
}
# Question wording with an explicit duration (asked only when the stated duration does not settle it).
DURATION_QUESTIONS={
    'persistent_respiratory':'Öksürük, balgam veya nefes darlığı gibi solunum yakınmalarınız 3 aydan uzun süredir mi devam ediyor?',
    'persistent_back_pain':'Sırt veya bel ağrınız 3 aydan uzun süredir mi devam ediyor, ya da sık sık tekrar ediyor mu?',
    'recurrent_bowel_symptoms':'Karın ve dışkılama yakınmalarınız 3 aydan uzun süredir mi devam ediyor, ya da sık sık tekrar ediyor mu?',
    'persistent_constipation':'Kabızlığınız 3 aydan uzun süredir mi devam ediyor, ya da sık sık tekrar ediyor mu?',
}
# After a stated short duration only the recurrence part is still open.
RECURRENCE_QUESTIONS={
    'persistent_back_pain':'Bu sırt veya bel ağrısı daha önce de tekrar tekrar oldu mu?',
    'recurrent_ear_symptoms':'Bu kulak yakınması daha önce de tekrar tekrar oldu mu?',
    'recurrent_bowel_symptoms':'Karın ve dışkılama yakınmalarınız daha önce de tekrar tekrar oldu mu?',
    'persistent_constipation':'Kabızlık daha önce de sık sık tekrar etti mi?',
}


def duration_answers(facts,durations,reported=None):
    """{anchor: 'var'|'yok'} that the stated duration settles for reported complaints; never over an
    explicit answer. reported: the complaints the user named on their own (not a "yes" to a question);
    a duration is never applied to a complaint the user only confirmed (2026-12-09 user decision)."""
    span=duration_days(durations)
    if not span:
        return {}
    low,high=span
    answers={}
    for anchor,(group,days,deny) in DURATION_ANCHORS.items():
        own=[t for t in group if facts.get(t)=='var' and (reported is None or t in reported)]
        if anchor in facts or not own:
            continue
        if low>=days:
            answers[anchor]='var'
        elif deny and high is not None and high<=days:
            answers[anchor]='yok'
    return answers


def duration_question(token,durations):
    """Wording for a duration anchor question: an explicit duration, or recurrence only once a short
    duration was stated. None = keep the catalog wording."""
    span=duration_days(durations)
    if token in RECURRENCE_QUESTIONS and span and span[1] is not None and span[1]<=DURATION_ANCHORS[token][1]:
        return RECURRENCE_QUESTIONS[token]
    return DURATION_QUESTIONS.get(token)


# Complaints whose own wording is a negative verb or "yok" (see the note above NEW_PHRASES).
NEGATIVE_FORM={'loss_of_smell','hearing_difficulty','diminished_vision','insomnia','difficulty_eating',
               'constipation','numbness','loss_of_sensation','joint_stiffness'}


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
        'heartburn':[r'midem yaniyor',r'midemde yanma(?: hissi)?',r'mide yanmam',
                     # Behind the breastbone (2026-12-08); chest red flags still run on the raw text.
                     r'gogus kemig(?:imin|inin) (?:arkasi|arkasinda|alti|altinda) (?:\w+ )?(?:yaniyor|yanma)'],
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
        # Scenario-suite expression gaps (2026-12). Positive forms only: a negated verb
        # ("uyuşmuyor", "tutulmuyor") matches nothing; "... yok" is negated by polarity().
        # Spoken "-yo/-yom" endings are accepted for these verbs only.
        'hand_numbness':[r'el(?:im|lerim)(?:de)? (?:ve parmak(?:lar)?(?:im|imda|larim|larimda) )?'
                         r'uyus(?:uyo(?:r(?:um)?|m)?|tu|ma|maya basladi|up|ukluk)',
                         r'el(?:ler)?(?:de|imde|lerimde)? ve parmak(?:lar)?(?:da|imda|larimda) uyusma',
                         r'(?:el )?parmak(?:larim|larimda|im|imda) uyus(?:uyo(?:r(?:um)?|m)?|tu|ma|up|ukluk)'],
        'joint_stiffness':[r'eklem(?:im|lerim|imde|lerimde|de|lerde)? (?:sertlik|tutukluk|tutulma|sertlesme)',
                           r'eklem(?:im|lerim) (?:tutuluyo(?:r)?|tutuldu|sertlesti|kaskati|tutuk)',
                           r'(?:dizim|dizlerim|dirsegim|kalcam|bilegim|parmaklarim|eklemlerim) '+FILL
                           +r'(?:tutuluyo(?:r)?|tutuldu|kaskati oluyor|tutuk(?: oluyor)?)'],
        'joint_warmth':[r'eklem(?:im|lerim|imde|lerimde|de)? (?:cevresinde )?(?:sicaklik|sicak|sicacik|isiniyor|isindi)',
                        r'(?:dizim|dizlerim|dirsegim|bilegim|parmagim|parmak|eklemim|bas parmagim) '+FILL
                        +r'(?:sicacik|sicak|isindi|isiniyor)(?: oldu)?'],
        # "bi kabız bi ishal": the match covers only the first "bi(r)" (look-ahead), so the
        # longest-match rule still lets constipation and diarrhoea be recorded as well.
        'recurrent_bowel_symptoms':[r'(?:bir|bi)(?= kabiz (?:bir|bi) ishal\b)',r'(?:bir|bi)(?= ishal (?:bir|bi) kabiz\b)',
                                    r'bagirsaklarim (?:surekli|hep|sik sik|yillardir) bozuk',
                                    r'tuvalet aliskanligim (?:surekli |hep |sik sik )?degisiyor'],
        'recurrent_panic_concern':[r'panik ata(?:k|klar|klarim|gim)(?: \w+)? (?:tekrarliyor|tekrar ediyor|'
                                   r'sik sik oluyor|surekli oluyor|yine basladi)',
                                   r'(?:sik sik|surekli|tekrar tekrar) panik atak(?:lar)? (?:geciriyorum|yasiyorum)',
                                   r'(?:yine|tekrar) (?:atak|kriz|panik atak|nobet) (?:gelecek|olacak|gecirecegim) diye '
                                   r'(?:\w+ )?(?:korkuyorum|endiseleniyorum)',
                                   r'(?:atak|kriz)(?:\w+)? (?:\w+ ){0,3}(?:yine|tekrar) (?:olacak|gelecek|olcak) diye '
                                   r'(?:\w+ )?(?:korkuyo(?:r|rum|m)|endiseleniyo(?:r|rum|m))'],
        'scalp_bald_patch':[r'(?:kafamda|basimda|sacimda|sacli derimde)(?: \w+){0,3} (?:sacsiz|kel) (?:bir |bi )?'
                            r'(?:yer|bolge|alan|leke|kisim)',
                            r'sacim(?:in)? (?:bir|bi) (?:yeri|bolgesi|kismi) (?:tamamen )?dokuldu',
                            r'sacli deride (?:bolgesel )?sacsiz'],
        'soft_mobile_lump':[r'(?:deri|cilt)(?:min)? altinda (?:\w+ ){0,2}(?:yumusak|oynayan|hareketli|kayan)',
                            r'(?:oynayan|hareket eden|kayan|hareketli) (?:yumusak )?(?:bir |bi )?(?:sislik|kitle|yumru|ur)'],
        'thick_discolored_nails':[r'tirnak(?:larim|im|larimda|imda|ta|larda|larimin|imin|gimin)? (?:\w+ )?'
                                  r'(?:kalinlas(?:ti|iyor|ma|mis)|sarar(?:di|iyor|ma|mis)|(?:renk|rengi) degis(?:ti|iyor|tirdi))',
                                  r'tirnak(?:larim|im) (?:kalin|sari) (?:oldu|ve)'],
        'tooth_sensitivity':[r'dis(?:im|lerim|imde|lerimde)? (?:\w+ ){0,2}hassas(?:iyet(?:i)?|lasti|lik)?',
                             r'dis(?:im|lerim) kamasiyo(?:r)?',
                             r'(?:soguk|sicak|tatli)\w* (?:\w+ ){0,2}(?:icince|yiyince|yerken|icerken|degince) '
                             r'(?:dis\w* )?(?:sizliyo(?:r)?|kamasiyo(?:r)?)'],
        'waxy_stuck_on_patch':[r'yapis(?:tirilmis|mis|ik) gibi (?:duran )?(?:\w+ ){0,3}(?:leke|ben|olusum|kabarik)\w*',
                               r'mum gibi (?:\w+ ){0,2}(?:leke|ben|olusum)\w*'],
        'yellow_crust_ooze':[r'(?:sari|sarimsi|bal rengi)(?: bal gibi)? kabuk(?:lanma|lar|landi| bagladi)?',
                             r'bal gibi (?:sari )?kabuk',
                             r'sari (?:bir )?(?:sivi|akinti) (?:sizdiriyor|siziyor|sizinti)'],
    }.items():
        for value in values:entries.append((token,re.compile(r'(?<!\w)(?:'+with_fill(value)+r')(?!\w)')))
    for token,values in NEW_PHRASES.items():
        for value in values:entries.append((token,re.compile(r'(?<!\w)(?:'+with_fill(value)+r')(?!\w)')))
    # Approved body site x verb table (site_verbs.py); unmapped pairs are never recorded.
    for token,value in site_verbs.patterns(FILL):
        entries.append((token,re.compile(r'(?<!\w)(?:'+value+r')(?!\w)')))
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
DESCRIPTIVE_GIBI={'waxy_stuck_on_patch','yellow_crust_ooze'}
HEADACHE_PRESSURE=re.compile(r'\b(?:baski|sikis\w*|sikistiril\w*|sikiyor)\b')


def polarity(text):
    if re.search(r'\b(?:baslamadim|artmiyor|artmadi)\b',text):return 'yok'
    uncertainty=[m.span() for m in UNSURE.finditer(text)]
    # The "değilim" in "emin değilim" is uncertainty, not symptom denial.
    cues=[(m.start(),'yok') for m in NEG.finditer(text)
          if not any(start<=m.start() and m.end()<=end for start,end in uncertainty)]
    cues += [(m.start(),'bilmiyorum') for m in UNSURE.finditer(text)]
    cues += [(m.start(),'var') for m in POS.finditer(text)]
    if re.search(r'\b(?:oksurm(?:uyorum|uyom|uyor|uyo|edim)|hapsirm(?:iyorum|iyom|iyor|iyo)|kusmuyorum|kusmadim|terlemiyorum|titremiyor(?:um)?|titremedi(?:m)?|agrimiyor|donmuyor|donmedi|bulanmiyor|akm(?:iyor|iyo)|zorlanmiyorum|kasinmiyor|kizarmiyor|sulanmiyor|daralmiyor'
                 r'|dusmedim|burkmadim|burkulmadi|incitmedim|carpmadim|sakatlanmadim|yaralanmadim|sismiyor|sismemis|morarmadi)\b',text):
        return 'yok'
    return max(cues,key=lambda x:x[0])[1] if cues else 'var'


# 2026-12-09: adjective forms of symptom nouns ("balgamlı öksürük", "kanlı ishal", "sulu dışkı",
# "kaşıntılı leke", "ateşli", "iltihaplı sivilce"). General rule: <noun>-lı/li/lu/lü records the noun's
# symptom as well; <noun>-sız/siz/suz/süz denies it. Nouns whose meaning depends on what they describe
# ("kanlı", "sulu", "ağrılı", "iltihaplı", "pullu") are resolved from the words of the same clause; the
# first matching rule wins, None = any clause. A stem with no matching rule records nothing.
ADJECTIVE_RULES={
    'balgam':[(None,'sputum')],
    'mukus':[(r'balgam','mucoid_sputum')],
    'kan':[(r'oksur|balgam|tukur','blood_in_sputum'),(r'ishal|diski|kaka','bloody_stool'),
           (r'idrar|cis','blood_in_urine'),(r'kus','vomiting_blood')],
    'su':[(r'ishal|diski|kaka','diarrhoea'),(r'goz','watery_eyes'),(r'burn|burun|sumuk|akinti','runny_nose'),
          (r'kabarcik|sivilce|yara|dokuntu|kabarik','blisters')],
    'ates':[(None,'fever')],
    'kasinti':[(r'goz','itchy_eyes'),(r'kafa|sac','itchy_scalp'),(r'kulag|kulak','ear_itching'),
               (r'makat|popo|anus','itching_of_anus'),(None,'itching')],
    'agri':[(r'yutkun|yutma','painful_swallowing'),(r'idrar|cis|ise','painful_urination')],
    'iltihap':[(r'sivilce','pus_filled_pimples'),(r'kulag|kulak','pus_draining_from_ear'),(r'balgam','sputum'),
               (r'goz|capak','eye_discharge')],
    'irin':[(r'sivilce','pus_filled_pimples'),(r'kulag|kulak','pus_draining_from_ear'),(r'balgam','sputum'),
            (r'goz|capak','eye_discharge')],
    'hirilti':[(r'nefes|solu|oksur|gogs','wheezing')],
    'sumuk':[(None,'runny_nose')],
    'kramp':[(r'karn|karin|mide','abdominal_cramps'),(None,'cramps')],
    'pul':[(r'kafa|sac','flaky_scalp'),(r'cilt|cild|deri|leke','skin_dryness_peeling')],
    'kepek':[(None,'flaky_scalp')],
    'bulanti':[(None,'nausea')],
    'kusma':[(None,'vomiting')],
    'ishal':[(None,'diarrhoea')],
    'oksuruk':[(None,'cough')],
}
# "-sız" is not a denial for these: "susuz" (thirsty), "kansız" (anaemic), "ağrısız" (handled elsewhere).
NO_PRIVATIVE={'su','kan','agri'}
ADJECTIVE=re.compile(r'\b('+'|'.join(sorted(ADJECTIVE_RULES,key=len,reverse=True))+r')(l[iu]|s[iu]z)\b')
NOT_CURRENT=re.compile(r'\b(?:annem|babam|arkadasim|esim|cocugum|olursa|olsaydi|ornek|ornegin|nedir|ne demek|'
                       r'olabilir mi|nasil anlasilir|eskiden|gecen yil|gecen ay|vardi|gecirdim|gecirmistim)\b')


def adjective_token(stem,clause):
    for head,token in ADJECTIVE_RULES[stem]:
        if head is None or re.search(r'\b(?:'+head+r')',clause):
            return token
    return None


# 2026-12-09: burning in the chest. With reflux wording in the message (after meals, lying down or
# bending, food coming back, sour/bitter taste) and none of the cardiac warning words, it is heartburn;
# otherwise it stays a chest-pain report (safety questions, red flags). Red-flag words always win.
CHEST_BURN=re.compile(r'\b(?:gogs\w*|gogus\w*)(?: \w+){0,3} (?:yaniyor|yandi|yanma\w*|yakiyor|alev al\w*|ates gibi)\b')
REFLUX_CONTEXT=re.compile(r'\b(?:yemek(?:ler)?(?:den|ten) sonra|yedikten sonra|yedigimde|yiyince|yemekle|'
                          r'yatinca|yattigimda|yatarken|uzaninca|uzandigimda|egilince|egildigimde|egilirken|'
                          r'geri (?:geliyor|kaciyor|donuyor)|(?:agzima|bogazima) (?:eksi|aci)|eksi (?:su|tat)|'
                          r'gegir\w*|reflu\w*)')
CHEST_WARNING=re.compile(r'\b(?:terli\w*|terledim|terleme\w*|ter bas\w*|soguk ter\w*|'
                         r'(?:kol|cene|sirt|omz|omuz|boyn)\w* (?:\w+ )?(?:vuruyor|vurdu|yayiliyor|yayildi|gidiyor|'
                         r'uzaniyor|cikiyor)|yayil\w*|merdiven\w*|yokus\w*|yururken|yuruyunce|yurudugumde|kosunca|'
                         r'kosarken|efor\w*|egzersiz\w*|spor yap\w*|zorlaninca|nefes\w* (?:\w+ )?(?:daral\w*|darlig\w*|'
                         r'kesil\w*|yetmiyor))')


SUDDEN=r'(?:birden|aniden|bir anda|birdenbire)'
# Position/pressure explanations for a numb limb ("bağdaş kurdum", "üstüne yattım", "uyanınca",
# "uzun oturunca"): an unsided numbness then follows the normal flow (2026-12-08 decision).
POSITIONAL=re.compile(r'\b(?:bagdas\w*|(?:ustune|ustunde|uzerine|uzerinde|altinda) (?:\w+ )?(?:yat\w*|uyu\w*|otur\w*)|'
                      r'uyaninca|uyandigimda|uyandim|uyanir uyanmaz|uzun (?:sure )?otur\w*|cok otur\w*|oturmaktan|'
                      r'ayak ayak ustune|comel\w*|diz cok\w*|uzun sure ayakta)\b')
# 2026-12-09: when/where a complaint happens (folded text). Context only: shown on the result as
# "Belirttiğiniz ek bilgiler" and never quoted back as "anlayamadım". Order = display order.
SITUATIONS=(
    ('exertional',r'\b(?:merdiven(?:ler)?(?:den)? (?:cik|in)\w*|yokus (?:cik|yukari)\w*|efor\w*|'
                  r'yuru(?:rken|yunce|dugumde|dukce|yus yaparken|yuse cikinca)|'
                  r'kos(?:arken|unca|tugumda|u yaparken)|spor (?:yap\w*|sirasinda)|egzersiz\w*|'
                  r'agir (?:kaldir|tasi)\w*|hareket (?:edince|ettigimde|ederken)|calisirken)\b'),
    ('lying_trigger',r'\b(?:yat(?:inca|arken|tigimda|tigim zaman)|uzan(?:inca|irken|digimda)|'
                     r'sirt(?:um)? ustu yat\w*|yuzustu yat\w*)\b'),
    ('worse_after_meals',r'\b(?:yemek(?:ler)?(?:den|ten) sonra|(?:yemek )?yedikten sonra|yemek yiyince|'
                         r'yemek yedigimde|yiyince|ac karnina|tok karnina)\b'),
    ('morning_pattern',r'\b(?:sabahlari|sabah(?:lari)? (?:kalkinca|uyaninca|kalktigimda|uyandigimda)|sabah ilk)\b'),
    ('night_pattern',r'\b(?:geceleri|gece (?:yatinca|uyurken|yattigimda)|uykuda)\b'),
)


def situation_phrases(normalized):
    """Folded situation phrases in a message, for the 'not understood' check."""
    return [m.group(0) for _,pattern in SITUATIONS for m in re.finditer(pattern,normalized)]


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
            r'yuzum '+SUDDEN+r' (?:uyustu|uyusuyor)',r'yuzumde '+SUDDEN+r' uyusma',
            SUDDEN+r' yuzum (?:uyustu|uyusuyor)',SUDDEN+r' yuzumde uyusma',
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
            # One arm or leg named without a side (2026-12-08 decision): only a SUDDEN numbness is a
            # stroke report here; a plain "kolum uyuştu" gets the grouped numbness question
            # (red_flags / dizziness_safety). Plural "bacaklarım/kollarım" is not one-sided, and the
            # hand ("elim uyuştu") stays hand_numbness. Positional context skips these (see below).
            r'(?:kolum|bacagim) '+SUDDEN+r' (?:uyustu|uyusuyor)',r'(?:kolumda|bacagimda) '+SUDDEN+r' uyusma',
            SUDDEN+r' (?:kolum|bacagim) (?:uyustu|uyusuyor)',SUDDEN+r' (?:kolumda|bacagimda) uyusma',
        ],
    }
    unsided={r'yuzum '+SUDDEN+r' (?:uyustu|uyusuyor)',r'yuzumde '+SUDDEN+r' uyusma',
             SUDDEN+r' yuzum (?:uyustu|uyusuyor)',SUDDEN+r' yuzumde uyusma',
             r'(?:kolum|bacagim) '+SUDDEN+r' (?:uyustu|uyusuyor)',r'(?:kolumda|bacagimda) '+SUDDEN+r' uyusma',
             SUDDEN+r' (?:kolum|bacagim) (?:uyustu|uyusuyor)',SUDDEN+r' (?:kolumda|bacagimda) uyusma'}
    positional=bool(POSITIONAL.search(normalized))
    for sentence in re.split(r'[.!?;\n]+',normalized):
        if re.search(r'\b(?:nedir|ne demek|hakkinda|nasil anlasilir|olursa|olsaydi|ornegin|ornek)\b',sentence):
            continue
        if re.search(r'\b(?:eskiden|gecen yil|gecen ay|yillardir|dogustan|cocuklugumdan beri|uzun suredir)\b',sentence) and not re.search(
                r'\b(?:simdi|bugun|az once|yeni basladi|aniden|birden)\b',sentence):
            continue
        for clause in re.split(r'[,]|\b(?:ve|ama|fakat|ancak)\b',sentence):
            for token,phrases in patterns.items():
                for phrase in phrases:
                    if positional and phrase in unsided:continue  # "bağdaş kurdum, bacağım uyuştu"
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
    # "boynum ve belim ağrıyor" -> both sites (site_verbs table only).
    segments=re.split(r'([.!?;,\n]+|\b(?:ama|fakat|ancak|ve)\b)',site_verbs.distribute(normalized,FILL))
    clauses=[]
    list_links=[]
    joiners=[]  # separator after each clause; used only by the skin itching fragment rule
    for i in range(0,len(segments),2):
        if segments[i].strip():
            clauses.append(segments[i].strip())
            list_links.append(i+1<len(segments) and segments[i+1].strip() in (',','ve'))
            joiners.append(segments[i+1].strip() if i+1<len(segments) else '')
    # A bare verb clause after a named table site ("dişim kırıldı, ağrıyor") inherits that site.
    for synthetic in site_verbs.carried(clauses):
        clauses.append(synthetic);list_links.append(False);joiners.append('')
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
        # "Fındık büyüklüğünde şişlik", "yumru": a site swelling with a size/lump wording is a mass.
        if MASS_WORDING.search(clause):
            candidates=[(s,e,MASS_OF.get(t,t)) for s,e,t in candidates]
        # "Ayağım burkuldu, bileğim şişti": with the foot named in the message and no "el", a bare
        # "bileğim" is the ankle (ayak bileği), not the wrist.
        if (re.search(r'\b(?:ayag\w*|ayak)\b',normalized) and not re.search(r'\bel(?:im|imin|lerim)?\b',normalized)
                and re.search(r'\bbileg\w*',clause) and not re.search(r'\bayak bileg\w*',clause)):
            candidates=[(s,e,{'wrist_pain':'ankle_pain','wrist_swelling':'ankle_swelling'}.get(t,t)) for s,e,t in candidates]
        # A bare "kaşınıyor" in a clause about a skin site ("yüzüm kızardı kaşınıyor") is skin itching;
        # eye/ear/nose/throat/genital clauses keep their own site tokens.
        bare_itch=re.search(r'(?<!\w)kasiniyor(?!\w)',clause)
        if (bare_itch and not any(s<=bare_itch.start()<e for s,e,_ in candidates)
                and re.search(r'\b(?:yuzum|cildim|derim|kolum|kollarim|bacagim|bacaklarim|vucudum|boynum|sirtim|elim|ellerim)\b',clause)
                and not re.search(r'\b(?:goz\w*|kulag\w*|kulak\w*|burn\w*|bogaz\w*|asagi\w*|genital\w*|vajin\w*|makat\w*)\b',clause)):
            candidates.append((bare_itch.start(),bare_itch.end(),'itching'))
        # Movement-worse wording counts only for the locomotor system, never for chest/abdomen/head
        # ("yürüyünce göğsüm ağrıyor, dinlenince geçiyor" stays with the chest-pain safety flow).
        if NOT_LOCOMOTOR.search(clause):
            candidates=[c for c in candidates if c[2]!='pain_worse_movement']
        # The reducible-lump wording is a hernia sign only when the groin is named in the message.
        if not re.search(r'\bkas(?:ik|ig)\w*',normalized):
            candidates=[c for c in candidates if c[2]!='groin_lump_reducible']
        # Longest explicit phrase wins (high fever must not also imply generic fever).
        chosen=[]
        for start,end,token in sorted(candidates,key=lambda x:(-(x[1]-x[0]),x[0],x[2])):
            if not any(start<e and end>s for s,e,_ in chosen):
                chosen.append((start,end,token))
        chosen.sort()
        positive_spans=set(chosen)
        # Negative verb forms cannot be recognized by the positive conjugation patterns.
        for pattern,token in [(r'oksurm(?:uyorum|uyom|uyor|uyo|edim)','cough'),
                              (r'hapsirm(?:iyorum|iyom|iyor|iyo)','sneezing'),
                              (r'(?:kusmuyorum|kusmadim)','vomiting'),
                              (r'nefes almakta zorlanmiyorum','breathlessness'),
                              (r'terlemiyorum','sweating'),(r'titremiyorum','trembling'),(r'titremedim','trembling'),
                              (r'(?:elim|ellerim|ayagim|ayaklarim|bacagim|bacaklarim) (?:titremiyor|titremedi)','trembling'),
                              (r'basim (?:da )?agrimiyor','headache'),(r'kafam agrimiyor','headache'),
                              (r'burnum '+FILL+r'akm(?:iyor|iyo)','runny_nose'),
                              (r'basim (?:donmuyor|donmedi)','dizziness'),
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
            # Likewise a "gibi" inside the matched phrase of a few descriptive findings
            # ("yapışmış gibi duran leke", "bal gibi kabuk"); elsewhere it stays uncertain.
            descriptive=(token=='electric_shock_pain' or (token in DESCRIPTIVE_GIBI
                         and re.search(r'\bgibi\b',clause[start:end])))
            cue_local=re.sub(r'\bgibi\b','',local,count=1) if descriptive else local
            # "Sanki başım sıkıştırılıyor" describes pressure, not uncertainty. Only for
            # the headache pressure phrases; every other "sanki/gibi" stays uncertain.
            if token=='headache' and HEADACHE_PRESSURE.search(clause[start:end]):
                cue_local=re.sub(r'\b(?:sanki|gibi)\b','',cue_local)
                prefix=re.sub(r'\b(?:sanki|gibi)\b','',prefix)
            # A complaint phrased with a negative verb ("koku alamıyorum", "bacağımı hissetmiyorum",
            # "koku alma duyum yok") is the complaint itself: only words after it can deny it.
            # Never for the explicit denial patterns appended below the positive ones.
            if token in NEGATIVE_FORM and (start,end,token) in positive_spans:
                cue_local=cue_local[end-start:]
            value=polarity(cue_local)
            if token=='sensitivity_to_light' and re.search(r'\b(?:etmiyor|olmuyorum)\b',cue_local):
                value='yok'
            if re.search(r'\byok (?:degil|sayilmaz)\b',local):
                value='bilmiyorum'
            # "ne ishal ne bulantı var": both items of a "ne ... ne ..." pair are denied.
            pair=re.search(r'\bne (?:\w+ ){1,3}ne\b',clause)
            if pair and start>=pair.start() and not re.search(r'\b(?:mi|mu|mı|mü)\b',clause):
                value='yok'
            # A sentence-final "galiba/sanırım" after a finite verb ("bir şey dokundu galiba") qualifies
            # that verb only, not a complaint named after it (2026-12-08).
            prefix=re.sub(r'\b\w+(?:di|du|ti|tu|dim|dum|tim|tum|mis|mus|yor|yorum) (?:galiba|sanirim|herhalde)\b',
                          ' ',prefix)
            # Prefix uncertainty ("galiba ateşim var") is not made certain by the word "var".
            if UNSURE.search(prefix+cue_local) and not NEG.search(local):
                value='bilmiyorum'
            # Bare nouns in a list share a following explicit negative/uncertain qualifier.
            declarative=re.search(r'\b\w*(?:yorum|yorsun|yor)\b|\b(?:kustum|kusmadim|halsizim|yorgunum|huzursuzum|ishalim|kabizim)\b',local)
            if token in {'cough','sneezing','continuous_sneezing','runny_nose'}:
                declarative=declarative or re.search(
                    r'\b(?:oksur(?:dum|uyo[m]?|uyor)|hapsir(?:dim|iyo[m]?|iyor)|burnum akiyor?)\b',local)
            if list_links[index] and not NEG.search(local) and not POS.search(local) and not declarative:
                for next_index in range(index+1,len(clauses)):
                    following=clauses[next_index]
                    # 2026-12-08 fix: only the FIRST qualifier of the following clause is shared
                    # ("ishal ve bulantım var ateşim yok": "var" belongs to the list, "yok" to
                    # fever). Before, any "yok" anywhere in that clause negated the bare noun.
                    cues=[(m.start(),m.end(),kind) for kind,rx in (('neg',NEG),('unsure',UNSURE),('pos',POS),
                          ('verb',re.compile(r'\b\w*(?:yorum|yorsun|yor)\b'))) for m in rx.finditer(following)]
                    if cues:
                        first=min(cues,key=lambda c:(c[0],c[2]!='unsure'))
                        if first[2] in ('neg','unsure'):
                            value=polarity(following[:first[1]])
                        break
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
        # Adjective forms of symptom nouns (ADJECTIVE_RULES): one extra fact, never over a fact
        # already read in this message; same polarity/uncertainty reading as the clause.
        if not NOT_CURRENT.search(clause):
            for adjective in ADJECTIVE.finditer(clause):
                stem,privative=adjective[1],adjective[2].startswith('s')
                if privative and stem in NO_PRIVATIVE:
                    continue
                # The head may be in the previous clause of a list ("gözlerim kaşıntılı ve sulu").
                token=adjective_token(stem,clause) or (
                    adjective_token(stem,clauses[index-1]) if index and list_links[index-1] else None)
                if not token or token in facts:
                    continue
                value=polarity(clause[adjective.start():])
                # "pembe gibi kanlı": a "gibi" right before the adjective compares, it is not doubt.
                hedge=clause[:adjective.start()].rstrip()
                hedge=hedge[:-len('gibi')] if hedge.endswith(' gibi') else hedge
                if (UNSURE.search(hedge+' '+clause[adjective.start():])
                        and not NEG.search(clause[adjective.start():])):
                    value='bilmiyorum'
                if privative:
                    if value!='var':
                        continue  # "balgamsız öksürüğüm yok": nothing to read about the sputum
                    value='yok'
                facts[token]=value
                mentions.append({'symptom':token,'value':value,'evidence':adjective[0]})
                if token=='sputum' and value=='var' and facts.get('cough')=='var':
                    context.setdefault('cough_type','productive')
    # Burning in the chest: heartburn in reflux context, otherwise a chest-pain report (CHEST_BURN).
    for clause in clauses:
        burn=CHEST_BURN.search(clause)
        if not burn or NOT_CURRENT.search(clause):
            continue
        value=polarity(clause[burn.start():])
        reflux=bool(REFLUX_CONTEXT.search(normalized)) and not CHEST_WARNING.search(normalized)
        token='heartburn' if reflux else 'burning_chest_pain'
        if token not in facts:
            facts[token]=value
            mentions.append({'symptom':token,'value':value,'evidence':burn[0]})
        if value=='var':
            context['chest_burning']='var'  # keeps chest red-flag combinations (sweating, breath) live
        if (reflux and value=='var' and 'regurgitation' not in facts
                and re.search(r'(?<!agri )(?<!agrim )(?<!agrisi )\bgeri (?:geliyor|kaciyor|donuyor)\b',normalized)):
            facts['regurgitation']='var'
            mentions.append({'symptom':'regurgitation','value':'var','evidence':'geri geliyor'})
        break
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
        # 2026-12-09: situation words ("merdiven çıkınca", "yatınca", "sabahları") are context of the
        # complaint in the same clause, never a symptom fact or model feature (SITUATIONS).
        own=[(clause.find(m['evidence']),m['symptom']) for m in mentions
             if m['value']=='var' and m['evidence'] and m['evidence'] in clause]
        for key,pattern in SITUATIONS:
            hit=re.search(pattern,clause)
            if not hit or not (own or key in ('exertional','worse_after_meals')):continue
            context[key]='var'
            # The complaint the situation belongs to: the nearest one after it ("merdiven çıkınca
            # nefesim daralıyor"), otherwise the nearest one before it ("nefesim daralıyor yürürken").
            after=[(pos,token) for pos,token in own if pos>=hit.end()]
            before=[(pos,token) for pos,token in own if pos<hit.start()]
            near=min(after)[1] if after else (max(before)[1] if before else None)
            if near:context[key+'_symptoms']=near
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
    # Round 5b: first-person sex and age stated in the message ("kadınım", "65 yaşındayım").
    # Context only (never a model feature); used to skip the anatomy question and for display.
    if re.search(r'\b(?:kadinim|kadin(?:im)? olarak|bayanim|kadin biriyim)\b',normalized):
        context['sex']='female'
    elif re.search(r'\b(?:erkegim|erkek olarak|erkek biriyim)\b',normalized):
        context['sex']='male'
    age=re.search(r'\b(\d{1,3}) yas(?:indayim|imdayim|inda biriyim|inda(?= (?:bir )?(?:erkegim|kadinim)))\b',normalized)
    if age and 0<int(age[1])<120:
        context['age']=int(age[1])
    # "Göz kapağımda ağrısız şişlik": the user's own "ağrısız" answers the eyelid pain question.
    if (re.search(r'\bagrisiz\b',normalized) and 'eyelid_pain' not in facts
            and any(facts.get(t)=='var' for t in ('eyelid_mass','eyelid_swelling'))):
        facts['eyelid_pain']='yok'
        mentions.append({'symptom':'eyelid_pain','value':'yok','evidence':'agrisiz'})
    if 'unable_to_swallow' in facts:
        triage['unable_to_swallow']=facts.pop('unable_to_swallow')
    # Duration is kept as conversational context, never fabricated into a model symptom.
    durations=re.findall(r'\b(?:(?:\d+|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on) (?:gundur|haftadir|aydir|saattir|yildir|senedir)'
        # Round 5: open long spans ("yıllardır", "aylardır", "uzun süredir").
        r'|(?:gunlerdir|haftalardir|aylardir|yillardir|senelerdir|uzun suredir|epey zamandir|cok uzun zamandir)'
        # Explicit relative onset phrases only; context, never a model symptom.
        r'|(?:dun|dun gece|dun aksam|dun sabah|bugun|bu sabah|bu aksam|gecen hafta) basladi'
        r'|(?:dunden|dun geceden|dun aksamdan|dun sabahtan|bugunden|bu sabahtan|bu aksamdan|gecen haftadan) beri)\b',normalized)
    # A bare time word is accepted only as the whole message ("Dün.", "Bu sabah").
    if not durations and re.fullmatch(r'(?:dun|dun gece|dun aksam|bugun|bu sabah|bu aksam)',stripped):
        durations=[stripped]
    return {'facts':facts,'triage':triage,'context':context,'mentions':mentions,'clarifications':list(dict.fromkeys(unclear)),
            'durations':durations,'situations':situation_phrases(normalized),'recall':bool(INTENTS.search(normalized)),
            'greeting':bool(re.fullmatch(r'(?:merhaba|selam|iyi gunler|tesekkurler|tesekkur ederim)[.! ]*',normalized))}
