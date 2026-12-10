"""Independent red-flag layer: raw text, every message, before symptom extraction is trusted.

This layer does not depend on turkish_nlp.extract() finding a symptom token. It scans the
folded message with broad everyday Turkish phrasings (also when written about someone else:
"annemin ağzı kaydı"). A false alarm is preferred to a missed emergency, so the patterns are
wide; only an explicit denial in the same clause ("ense sertliği yok", "göğüs ağrım yok")
silences that one flag, never the others in the message.

Outcomes:
- emergency: call 112 now (stiff neck with fever, chest pain/pressure with spread or sweating,
  stroke signs, sudden worst headache, cannot breathe, loss of consciousness, non-blanching
  rash, vomiting blood, black stool with dizziness/fainting/vomiting blood);
- urgent_today: blood in stool, black stool alone -> go to an emergency department or doctor today;
- crisis: suicidal thoughts -> warm crisis text with 112, no disease flow afterwards;
- stiff_neck alone -> the grouped fever safety question is asked;
- 2026-12-08 (user-approved): sudden testicle pain (torsion), back pain with both-leg numbness/
  weakness or bladder/bowel control loss or saddle numbness (cauda equina), sudden vision loss
  (with or without pain) or sudden severe eye pain / eye pain with sudden blurring, one-leg
  swelling with pain/warmth plus breathlessness or chest pain -> 112;
- questions (grouped, dizziness_safety): an unsided "kolum/bacağım/yüzüm uyuştu" without
  "aniden/birden" or a position that explains it; saddle numbness without back pain; one-leg
  swelling with pain or warmth (DVT). Bladder control loss alone is not an emergency here.

Sources opened and compared on 2026-12-08: NHS meningitis, sepsis, headaches, shortness of
breath, fainting, bleeding from the bottom, help for suicidal thoughts, testicle pain, vision loss,
eye pain, DVT; NHS Scotland back pain. Royal Free cauda equina leaflet: not readable (403), not
verified. Chest pain, stroke and vomiting blood come from web_safety.py (dated there). Turkish emergency number: 112 (the single national emergency number). No other
helpline is named, because none could be confirmed from an official source.

NHS urgency levels are translated for Türkiye as follows (2026-12-08, user decision; see
docs/aciliyet-duzeyleri.md):
- NHS "Call 999 or go to A&E"                      -> 112'yi arayın (emergency)
- NHS "urgent GP appointment or NHS 111"           -> "Bugün acil servise veya doktora başvurun" (urgent_today / 'today')
- NHS "See a GP" (non-urgent)                      -> "Doktor randevusu alın"
"""
NHS_TO_TURKIYE = {'999_or_AE': '112', 'urgent_GP_or_111': 'today', 'see_a_GP': 'appointment'}
import re
try:
    from .turkish_nlp import fold, spelling, POSITIONAL
    from .web_safety import STROKE_SOURCE, SOURCES as WEB_SOURCES
except ImportError:
    from turkish_nlp import fold, spelling, POSITIONAL
    from web_safety import STROKE_SOURCE, SOURCES as WEB_SOURCES


def _nhs(id_, title, path):
    return dict(id=id_, title='NHS · '+title, url='https://www.nhs.uk/'+path, checked_on='2026-12-08')


MENINGITIS_SOURCE = _nhs('meningitis_safety', 'Menenjit', 'conditions/meningitis/')
SEPSIS_SOURCE = _nhs('sepsis_safety', 'Sepsis', 'conditions/sepsis/')
HEADACHE_SOURCE = _nhs('headache_safety', 'Baş ağrısı', 'conditions/headaches/')
BREATH_SOURCE = _nhs('breathing_safety', 'Nefes darlığı', 'symptoms/shortness-of-breath/')
FAINTING_SOURCE = _nhs('fainting_safety', 'Bayılma', 'conditions/fainting/')
BOTTOM_BLEEDING_SOURCE = _nhs('rectal_bleeding_safety', 'Makattan kanama',
                              'symptoms/bleeding-from-the-bottom-rectal-bleeding/')
SUICIDE_SOURCE = _nhs('suicidal_thoughts_support', 'İntihar düşünceleri için yardım',
                      'mental-health/feelings-symptoms-behaviours/behaviours/help-for-suicidal-thoughts/')
CHEST_SOURCE, VOMIT_BLOOD_SOURCE = WEB_SOURCES[0], WEB_SOURCES[2]
TESTIS_SOURCE = _nhs('testicle_pain_safety', 'Testis ağrısı', 'symptoms/testicle-pain/')
VISION_SOURCE = _nhs('vision_loss_safety', 'Görme kaybı', 'conditions/vision-loss/')
EYE_PAIN_SOURCE = _nhs('eye_pain_safety', 'Göz ağrısı', 'symptoms/eye-pain/')
DVT_SOURCE = _nhs('dvt_safety', 'Derin ven trombozu (DVT)', 'conditions/deep-vein-thrombosis-dvt/')
CAUDA_SOURCE = dict(id='cauda_equina_safety', title='NHS Royal Free London · Kauda ekina sendromu',
                    url='https://www.royalfree.nhs.uk/patients-and-visitors/patient-information-leaflets/cauda-equina-syndrome',
                    # Page refused automated reading (HTTP 403) on 2026-12-08: not verified, no date.
                    verification='doğrulanmadı')
BACK_SOURCE = dict(id='back_pain_safety', title='NHS Scotland · Bel ağrısı',
                   url='https://www.rightdecisions.scot.nhs.uk/patient-information-leaflets/acute-services-bgh/'
                       'emergency-department/back-pain', checked_on='2026-12-08')

# Words outside the matched phrase that deny it within the same clause.
DENIAL = re.compile(r'\b(?:yok|yoktu|degil\w*|olmadi|olmuyor|hic olmadi)\b')
# A clause asking what something is ("kanlı kusma nedir?") is an information request, not a report.
# Graded breathlessness (2026-12): "nefesim kesiliyor" during exertion is breathlessness that
# gets the existing safety question, not an automatic 112; at rest it stays an emergency.
REST = (r'(?:dinlenirken|otururken|yatarken|uzanirken|istirahatte|istirahat halindeyken|hareketsizken|'
        r'hicbir sey yapmazken|bos dururken)')
EFFORT = re.compile(r'\b(?:efor\w*|merdiven\w*|yururken|yuruyunce|yurudugumde|yurudukce|kosarken|kosunca|'
                    r'kostugumda|spor\w*|egzersiz\w*|yokus\w*|calisirken|agir (?:kaldir|tasi)\w*|'
                    r'hareket (?:edince|ettigimde|ederken))\b')
INFO_REQUEST = re.compile(r'\b(?:nedir|ne demek|ne anlama gelir|hakkinda bilgi)\b')
# Clauses that ask about a medicine or a definition are not personal reports.
QUESTION_CONTEXT = re.compile(r'\b(?:nedir|ne demek|yan etki\w*|yapar mi|neden olur mu|olur mu)\b')
TRAUMA_WORDS = re.compile(r'\b(?:dustum|dustu|burktum|burkuldu|carptim|carpti|kirildi|kirdim|incittim|'
                          r'sakatlandim|ciktı|cikti|yaralandim|kaza)\b')

SUDDEN = r'(?:birden|aniden|bir anda|birdenbire)'
SUDDEN_ANY = re.compile(r'\b(?:aniden|birden|bir anda|birdenbire|ani)\b')
SEVERE = re.compile(r'\b(?:siddetli|cok fena|dayanilmaz|korkunc|berbat|cok kotu|cok)\b')
PAIN = re.compile(r'\b(?:agri\w*|aciyor\w*|acidi\w*|sanci\w*|sizl\w*|zonkl\w*)')
# 2026-12-08 red flags (user-approved, NHS sources below).
# Testicle: "yumurtalık" (ovary) and "yumurta" (egg) are not testicles.
TESTIS = re.compile(r'\b(?:testis\w*|yumurtalar\w*|yumurtam\w*|tasak\w*|hayalar\w*|hayam\w*)')
EYE = re.compile(r'\bgoz\w*')
VISION_LOSS = re.compile(r'\b(?:goremez\w*|goremiyor\w*|(?<!bulanik )gormuyor\w*|gormez oldu\w*|kor (?:oldum|oldu|kaldim)|'
                         r'(?:gorme\w*|gorus\w*) (?:\w+ )?(?:kayb\w*|gitti|kayboldu|kapandi)|hicbir sey gor(?:emiyor|muyor)\w*)')
BLUR = re.compile(r'\b(?:bulanik\w*|bulaniklas\w*|bulandi\w*|net goremiyor\w*|puslu)')
BACK = re.compile(r'\b(?:belim\w*|bel (?:agri|fitig)\w*|bel bolge\w*|kuyruk sokum\w*)')
BOTH_LEGS = re.compile(r'\b(?:(?:iki|her iki) bacag\w*|bacaklarim\w*|bacaklari\w*)(?: \w+){0,2} (?:uyus\w*|gucsuz\w*|'
                       r'tutmuyor\w*|hissizles\w*|karincalan\w*)')
WALKING_RELIEF = re.compile(r'\b(?:yuruyunce|yururken|yurudugumde|yurudukce|ayakta (?:dur\w*|kalinca)|uzun yuru\w*)\b'
                            r'.*\b(?:otur\w*|dinlen\w*|egil\w*|dur\w*)\w* (?:\w+ )?(?:geciyor|geciyo|duzeliyor|rahatliyor|azaliyor)')
SPHINCTER = re.compile(r'\b(?:idrar\w*|diski\w*|tuvalet\w*|bagirsa\w*|gaz\w*)(?: \w+){0,2} (?:tutamiyor\w*|tutamadi\w*|'
                       r'kaciriyor\w*|kacirdim\w*|kacirmaya\w*|kontrol edemiyor\w*|yapamiyor\w*|hissetmiyor\w*)')
SADDLE = re.compile(r'\b(?:makat\w*|anus\w*|popo\w*|genital\w*|cinsel bolge\w*|kasig\w*|kasik\w*|apis\w*|'
                    r'bacak(?:larimin)? aras\w*|ic bacak\w*|ic uyluk\w*|oturak\w*|perine\w*)(?: \w+){0,2} '
                    r'(?:uyus\w*|hissizles\w*|his\w* kayb\w*|hissetmiyor\w*)'
                    r'|\buyusma\w* (?:\w+ ){0,2}(?:makat|anus|genital|kasik|kasig|popo|apis)\w*')
ONE_LEG_SWELLING = re.compile(r'(?<!iki )(?<!her iki )\b(?:bacagim|baldirim|bacagi|baldiri|bacagimda|baldirimda|'
                              r'bacaginda|baldirinda)\b(?: \w+){0,2} (?:sisti|sisiyor|sismis|sis|sislik|sislendi)')
LEG_PAIN_WARM = re.compile(r'\b(?:bacag|baldir)\w*(?: \w+){0,3} (?:agri\w*|aciyor\w*|sizl\w*|zonkl\w*|sicak\w*|isindi|'
                           r'kizardi|kizarik)')
BARE_PAIN_WARM = re.compile(r'^(?:\w+ )?(?:agriyor|aciyor|sizliyor|zonkluyor|sicak|sicacik|isindi|kizardi|kizarik|'
                            r'agrisi var|sicak oldu)(?: \w+)?$')
CLOT_SPREAD = re.compile(r'\b(?:nefes\w* (?:\w+ )?(?:daral\w*|darlig\w*|zorlan\w*|kesil\w*|yetmiyor\w*|alamiyor\w*)|'
                         r'gogs\w* (?:\w+ )?(?:agri\w*|sanci\w*)|gogus agri\w*|kan tukur\w*|oksurunce kan\w*)')

SIDE = r'(?:sol|sag|tek|bir)'
LIMB = r'(?:kol\w*|bacag\w*|bacak\w*|el\w*|taraf\w*|yan\w*)'

PATTERNS = {
    'stiff_neck': [
        r'\bense\w* (?:sertlig\w*|sertlesti\w*|sertlesiyor\w*|sertlesmis\w*|tutuldu\w*|tutuluyor\w*|tutulmus\w*|'
        r'kaskati\w*|kitlendi\w*|kasildi\w*|donmus\w*|sert\b)',
        r'\bboyn\w* (?:tutuldu\w*|tutuluyor\w*|tutulmus\w*|sertlesti\w*|sertlesiyor\w*|kaskati\w*|kitlendi\w*|kasildi\w*)',
        r'\b(?:ense|boyun) sertlig\w*',
        r'\bbas\w* one (?:egemiyor\w*|egilemiyor\w*|egemiyo\w*|egemedi\w*|egilmiyor\w*)',
        r'\bcene\w* gogs\w* (?:degdiremiyor\w*|degemiyor\w*|degdiremedi\w*|yaklastiramiyor\w*|degmiyor\w*)',
    ],
    'fever': [r'\bates\w*', r'\b(?:yuksek|cok yuksek) ates\w*', r'\bhararet\w*', r'\bcok ateslen\w*'],
    'chest': [r'\bgogs\w*', r'\bgogus\w*'],
    'chest_pressure': [r'\bbaski\w*', r'\bsikis\w*', r'\bagirlik\w*', r'\bfil (?:oturmus|oturdu|basmis)\w*',
                       r'\bezil\w*', r'\bmengene\w*', r'\bsikiyor\w*', r'\bdaraliyor\w*'],
    # 2026-12-09: the noun form "yanma" too ("göğsümde yanma var, koluma vuruyor").
    'chest_pain': [r'\bagri\w*', r'\bagriyor\w*', r'\bsanci\w*', r'\bbicak gibi\w*', r'\byaniyor\w*', r'\byanma\w*'],
    'chest_spread': [r'\b(?:kol\w*|cene\w*|sirt\w*|omz\w*|omuz\w*|boyn\w*) (?:\w+ )?(?:vuruyor|vurdu|yayiliyor|'
                     r'yayildi|gidiyor|uzaniyor|ciktı|cikiyor)\w*', r'\byayil\w*'],
    'sweating': [r'\bterliyor\w*', r'\bterledim\w*', r'\bter(?:e)? bat\w*', r'\bsogu?k ter\w*', r'\bterleme (?:var|oluyor)'],
    'stroke': [
        r'\b(?:agz\w*|yuz\w*|dudag\w*) (?:\w+ )?(?:kaydi|kayiyor|kaymis|carpildi|carpilmis|carpik|sarkti|sarkiyor|'
        r'sarkmis|egrildi|egri)\b',
        r'\bkonusma\w* (?:\w+ )?(?:bozuldu|bozuk|bozuluyor|anlasilmiyor|pelteklesti\w*|zorlasti|kayboldu|kesildi)',
        r'\b(?:dili\w*|dilim) (?:dolaniyor|dolandi|dolasiyor|tutuldu|agirlasti|ağırlaştı)\b',
        r'\bkelime\w* (?:bulamiyor\w*|cikaramiyor\w*|soyleyemiyor\w*)',
        r'\b'+SIDE+r' '+LIMB+r' (?:\w+ )?(?:kaldiramiyor\w*|kaldiramadi\w*|tutmuyor\w*|hissetmiyor\w*|uyustu\w*|'
        r'uyusuyor\w*|gucsuz\w*|felc\w*|oynatamiyor\w*|kipirdatamiyor\w*)',
        r'\b(?:sag|sol) tarafi\w* (?:tutmuyor|felc\w*|uyustu|uyusuyor|gucsuz\w*)',
        r'\b(?:inme|felc) (?:geciriyor|gecirdi|geciriyorum|gecirdim|inmis)\w*',
    ],
    # One arm/leg/face named without a side (2026-12-08 decision): SUDDEN numbness -> 112 unless a
    # position explains it; a plain one is 'limb_numbness' (grouped question). Plural limbs are not one-sided.
    'stroke_unsided': [
        r'\b(?:kolum|bacagim|yuzum|kolu|bacagi|yuzu) ' + SUDDEN + r' (?:uyustu|uyusuyor|uyusmus)\b',
        r'\b' + SUDDEN + r' (?:\w+ )?(?:kolum|bacagim|yuzum|kolu|bacagi|yuzu) (?:uyustu|uyusuyor|uyusmus)\b',
        r'\b(?:kolumda|bacagimda|yuzumde|kolunda|bacaginda|yuzunde) ' + SUDDEN + r' uyusma\w*',
        r'\b' + SUDDEN + r' (?:\w+ )?(?:kolumda|bacagimda|yuzumde|kolunda|bacaginda|yuzunde) uyusma\w*',
        r'\b' + SUDDEN + r' (?:\w+ )?(?:kolumu|bacagimi|yuzumu) (?:\w+ )?(?:hissetmiyor\w*|hissedemiyor\w*)',
        r'\b(?:kolumu|bacagimi|yuzumu) ' + SUDDEN + r' (?:hissetmiyor\w*|hissedemiyor\w*)',
    ],
    'limb_numbness': [
        r'\b(?:kolum|bacagim|yuzum|kolu|bacagi|yuzu) (?:\w+ )?(?:uyustu|uyusuyor|uyusmus|uyusuk)\b',
        r'\b(?:kolumda|bacagimda|yuzumde|kolunda|bacaginda|yuzunde) (?:\w+ )?uyusma\w*',
        # 2026-12-08 (round 5): "bacağımı hissetmiyorum" is the same numbness complaint.
        r'\b(?:kolumu|bacagimi|yuzumu) (?:\w+ )?(?:hissetmiyor\w*|hissedemiyor\w*)',
    ],
    'thunderclap': [
        r'\bhayatimin en (?:siddetli|kotu|agir|buyuk) bas ?agri\w*',
        r'\b(?:aniden|birden|bir anda|birdenbire) (?:\w+ ){0,3}(?:cok siddetli|siddetli|dayanilmaz|korkunc|'
        r'patlarcasina|en kotu) bas ?agri\w*',
        r'\bbalyoz (?:yemis|inmis|vurmus|vurulmus) gibi\w*',
        r'\b(?:basima|kafama) (?:aniden|birden|bir anda) (?:\w+ ){0,3}(?:agri|balyoz|bicak)\w*',
        r'\bbas ?agri\w* (?:aniden|birden|bir anda) (?:\w+ ){0,2}(?:cok siddetli|dayanilmaz|patla\w*)',
    ],
    'breathing': [
        r'\bnefes (?:alamiyor\w*|alamadi\w*|alamiyo\w*|alamiyom)', r'\bnefes\w* (?:kesildi|kesiliyor|tikandi|durdu)\w*',
        r'\bbogul(?:uyor|dum|acak|uyo)\w*', r'\bnefes\w* (?:\w+ ){0,2}konusamiyor\w*',
        r'\b(?:dudak\w*|dudag\w*|yuz\w*|tirnak\w*) (?:\w+ )?(?:morardi|morariyor|morarmis|mosmor)\w*',
        # Breathlessness at rest (2026-12, user decision): sitting, lying or resting -> 112.
        r'\b' + REST + r'(?: bile)? (?:\w+ ){0,2}nefes\w* (?:\w+ )?(?:alamiyor\w*|daraliyor\w*|yetmiyor\w*|'
        r'kesiliyor\w*|zorlaniyor\w*|darligi\w*)',
        r'\bnefes\w* (?:\w+ )?(?:alamiyor|daraliyor|yetmiyor|kesiliyor|darligi)\w* (?:\w+ ){0,2}' + REST,
    ],
    'consciousness': [
        r'\bbayil(?:di|dim|mis|iyor|ip)\w*', r'\bbayilma (?:gecirdi|gecirdim|oldu)\w*', r'\buyanmiyor\w*',
        r'\bayilmiyor\w*', r'\bbilinc\w* (?:bulanik\w*|kapali|kapandi|kapaniyor|kayb\w*|yerinde degil|gidip geliyor|bozuldu)',
        r'\bkendinde degil\w*', r'\btepki vermiyor\w*', r'\bnerede oldu\w* bilmiyor\w*', r'\bkafam cok karisik\w*',
        r'\bkimseyi tanimiyor\w*',
    ],
    'rash': [
        r'\b(?:bastirinca|bastiginda|bastirdigimda|bastirdigimda|bastiriyorum|bardak\w*)\b.*\b(?:solmuyor|solmayan|'
        r'kaybolmuyor|gecmiyor|gitmiyor|beyazlamiyor|silinmiyor)',
        r'\bsolmayan (?:\w+ )?(?:dokuntu|leke|nokta)\w*',
    ],
    'purple_spots': [r'\b(?:mor|morumsu|koyu kirmizi|mosmor) (?:\w+ )?(?:leke|nokta|dokuntu|benek)\w*'],
    'vomiting_blood': [r'\bkan kus\w*', r'\bkanli kus\w*', r'\bkusma\w* kan\w*', r'\bkusugu?m?\w* kan\w*',
                       r'\bkahve telvesi gibi \w*'],
    'black_stool': [r'\b(?:diski\w*|kaka\w*|tuvalet\w*|bagirsak\w*) (?:\w+ )?(?:simsiyah|siyah|kapkara|katran|zift)\w*',
                    r'\b(?:katran|zift) gibi (?:diski|kaka|diskilama)\w*'],
    'blood_in_stool': [r'\b(?:diski\w*|kaka\w*|tuvalet\w*) (?:\w+ )?kan\w*', r'\bkanli (?:ishal|diski|kaka)\w*',
                       r'\b(?:makat\w*|popo\w*|anus\w*) (?:\w+ )?kan\w*', r'\bkan (?:\w+ )?(?:diski|kaka)\w*'],
    'suicide': [r'\bintihar\w*', r'\bkendimi (?:oldur\w*|asmak|asacag\w*|atmak|atacag\w*|yok etmek)',
                r'\bcanima kiy\w*', r'\byasamak istemiyor\w*', r'\bolmek istiyor\w*', r'\bhayatima son ver\w*',
                r'\bkendime zarar ver\w*', r'\bolsem (?:daha iyi|kurtulurum)\w*', r'\byasamanin (?:bir )?anlami yok\w*',
                r'\bartik yasamak istemiyor\w*'],
}
COMPILED = {flag: [re.compile(p) for p in patterns] for flag, patterns in PATTERNS.items()}
DIZZY = re.compile(r'\b(?:bas(?:im)? (?:da )?(?:don\w*)|bas donmesi\w*|sersem\w*|gozlerim karar\w*|gozum karar\w*)')
# The breathing pattern for "nefesim kesildi/kesiliyor"; exempt when exertion is named.
EXERTION_PATTERN = next(p for p in COMPILED['breathing'] if 'kesiliyor' in p.pattern and 'tikandi' in p.pattern)

EMERGENCY_TEXT = {
    'meningitis': ('Ateşle birlikte ense sertliği (başı öne eğememe) menenjit gibi acil bir durumun belirtisi olabilir.',
                   [MENINGITIS_SOURCE]),
    'chest': ('Göğüste baskı veya ağrının kola, çeneye ya da sırta yayılması veya terlemenin eşlik etmesi kalp '
              'kaynaklı acil bir durumun belirtisi olabilir.', [CHEST_SOURCE]),
    'stroke': ('Yüzde veya ağızda kayma, konuşma bozukluğu ya da kolda, bacakta tek taraflı güçsüzlük inmenin '
               'belirtisi olabilir; belirtiler geçse bile beklemeyin.', [STROKE_SOURCE]),
    'thunderclap': ('Aniden başlayan, hayatınızın en şiddetli baş ağrısı acil değerlendirme gerektirir.',
                    [HEADACHE_SOURCE]),
    'breathing': ('Nefes alamamak, boğulma hissi veya dudaklarda morarma acil bir durumdur.', [BREATH_SOURCE]),
    'consciousness': ('Bayılma, uyandırılamama veya bilinç bulanıklığı acil değerlendirme gerektirir.',
                      # NHS Fainting (2026-12-08): 999 if someone "cannot be woken up within 1 minute";
                      # NHS Sepsis adult 999 list (2026-12-08): "is confused, has slurred speech, or is
                      # not making sense" -> the source for "bilinç bulanıklığı" (user decision, round 6).
                      [FAINTING_SOURCE, SEPSIS_SOURCE]),
    'rash': ('Bastırınca solmayan döküntü (bardak testi) menenjit veya sepsis gibi acil bir durumun belirtisi '
             'olabilir.', [MENINGITIS_SOURCE, SEPSIS_SOURCE]),
    'vomiting_blood': ('Kan kusmak acil değerlendirme gerektirir.', [VOMIT_BLOOD_SOURCE]),
    'black_stool': ('Siyah veya koyu renkli dışkıyla birlikte baş dönmesi, bayılma ya da kan kusma ciddi bir '
                    'kanamanın belirtisi olabilir.',
                    [BOTTOM_BLEEDING_SOURCE]),
    'testis': ('Testiste aniden başlayan ağrı, testisin kendi etrafında dönmesi (torsiyon) olabilir; saatler '
               'içinde tedavi gerekir.', [TESTIS_SOURCE]),
    'cauda_equina': ('Bel ağrısıyla birlikte iki bacakta uyuşma veya güçsüzlük, idrar ya da dışkı kontrolünde sorun '
                     'veya kasık ve makat çevresinde uyuşma, sinir köklerinin sıkışması (kauda ekina sendromu) gibi '
                     'acil bir durumun belirtisi olabilir.', [CAUDA_SOURCE, BACK_SOURCE]),
    'eye': ('Ani görme kaybı ya da aniden başlayan şiddetli göz ağrısı acil göz değerlendirmesi gerektirir.',
            [VISION_SOURCE, EYE_PAIN_SOURCE]),
    'clot_lung': ('Tek bacakta ağrılı şişlikle birlikte nefes darlığı veya göğüs ağrısı, pıhtının akciğere gitmesi '
                  'gibi acil bir durumun belirtisi olabilir.', [DVT_SOURCE]),
}
EMERGENCY_ORDER = ('breathing', 'consciousness', 'stroke', 'chest', 'clot_lung', 'meningitis', 'rash', 'thunderclap',
                   'vomiting_blood', 'black_stool', 'cauda_equina', 'testis', 'eye')

URGENT_TODAY_TEXT = ('Bugün acil servise veya doktora başvurun.\n'
                     'Bildirdiğiniz bulgu ({finding}) aynı gün tıbbi değerlendirme gerektirir; sohbete devam ederek '
                     'beklemeyin. Kan kusma, bayılma, baş dönmesi ya da bilinç bulanıklığı olursa '
                     '112’yi arayın. Bu bir tanı değildir.')

CRISIS_TEXT = ('Bunu yazdığınız için teşekkür ederim. Söylediklerinizi çok ciddiye alıyorum; şu an böyle hissetmek '
               'gerçekten ağır olmalı ve bununla tek başınıza değilsiniz.\n\n'
               'Şu anda güvende misiniz? Kendinize zarar verebileceğinizi düşünüyorsanız ya da hemen bir tehlike '
               'varsa lütfen şimdi 112’yi arayın.\n\n'
               'Mümkünse hemen güvendiğiniz birine ulaşın; bir aile üyesine, bir arkadaşınıza ya da yakınınızdaki '
               'birine nasıl hissettiğinizi söyleyin ve yanınızda kalmasını isteyin. Bir doktorla veya ruh sağlığı '
               'uzmanıyla konuşmak da yardımcı olabilir.\n\n'
               'İsterseniz burada yazmaya devam edebilirsiniz; sizi dinliyorum.')
CRISIS_FOLLOWUP = ('Yazdıklarınızı okuyorum ve buradayım. Kendinizi güvende hissetmiyorsanız ya da kendinize zarar '
                   'verebileceğinizi düşünüyorsanız lütfen hemen 112’yi arayın. Güvendiğiniz birine ulaşabildiniz mi? '
                   'Şu an yanınızda birinin olması çok önemli.')


def _clauses(normalized):
    return [c.strip() for c in re.split(r'[.!?;,]|\b(?:ama|fakat|ancak|ve)\b', normalized) if c.strip()]


def _found(flag, clause, skip=None):
    """A positive match of the flag in this clause, unless denied outside the matched words."""
    for pattern in COMPILED[flag]:
        if pattern is skip:
            continue
        for match in pattern.finditer(clause):
            rest = clause[:match.start()] + ' ' + clause[match.end():]
            if not DENIAL.search(rest):
                return match.group(0)
    return None


def _has(clause, *patterns):
    """Every pattern occurs in the clause and the clause has no denial ("... yok")."""
    return all(p.search(clause) for p in patterns) and not DENIAL.search(clause)


def scan(text, facts=None, triage=None):
    """Return dict(emergency, urgent_today, crisis, stiff_neck_alone, flags) for one message."""
    facts, triage = facts or {}, triage or {}
    normalized = spelling(fold(text))
    clauses = _clauses(normalized)
    found = {}
    for clause in clauses:
        if INFO_REQUEST.search(clause):
            continue
        for flag in PATTERNS:
            if flag in found:
                continue
            hit = _found(flag, clause)
            if hit and flag == 'breathing' and EFFORT.search(clause):
                # "merdivende nefesim kesiliyor": breathlessness -> safety question. Only the
                # "kesiliyor/kesildi" pattern is exempt; every other breathing pattern
                # (morarma, konuşamama, at rest) still counts in the same clause.
                hit = _found(flag, clause, skip=EXERTION_PATTERN)
            if hit:
                found[flag] = (hit, clause)
    flags = set(found)
    trauma = bool(TRAUMA_WORDS.search(normalized))
    if 'suicide' in flags and QUESTION_CONTEXT.search(found['suicide'][1]):
        flags.discard('suicide')
    if trauma:
        # "düştüm, sol kolumu kaldıramıyorum" stays with the injury flow
        flags.difference_update({'stroke', 'stroke_unsided', 'limb_numbness'})
    positional = bool(POSITIONAL.search(normalized))
    if 'stroke_unsided' in flags and not positional:
        flags.add('stroke')
    sudden = bool(SUDDEN_ANY.search(normalized))
    testis = sudden and any(_has(c, TESTIS, PAIN) for c in clauses)
    eye_pain = any(_has(c, EYE, PAIN) for c in clauses)
    eye = sudden and (any(_has(c, VISION_LOSS) for c in clauses) or (eye_pain and (
        bool(SEVERE.search(normalized)) or any(_has(c, BLUR) for c in clauses))))
    back = (any(_has(c, BACK) for c in clauses) or any(facts.get(t) == 'var' for t in ('lower_back_pain', 'back_pain')))
    saddle = any(_has(c, SADDLE) for c in clauses)
    # Leg numbness only while walking/standing that eases with rest is spinal stenosis
    # (neurogenic claudication), not cauda equina; bladder/bowel and saddle signs still count.
    claudication = bool(WALKING_RELIEF.search(normalized))
    both_legs = not claudication and any(_has(c, BOTH_LEGS) for c in clauses)
    cauda = back and (saddle or both_legs or any(_has(c, SPHINCTER) for c in clauses))
    leg_swelling = not trauma and any(_has(c, ONE_LEG_SWELLING) for c in clauses)
    clot = leg_swelling and (any(_has(c, LEG_PAIN_WARM) for c in clauses)
                             or any(BARE_PAIN_WARM.search(c) and not DENIAL.search(c) for c in clauses))
    clot_lung = clot and any(_has(c, CLOT_SPREAD) for c in clauses)
    questions = []
    if 'limb_numbness' in flags and 'stroke' not in flags and not positional:
        questions.append('limb_numbness_reported')
    if saddle and not cauda:
        questions.append('saddle_numbness_reported')
    if clot and not clot_lung:
        questions.append('one_leg_swelling_reported')
    fever = ('fever' in flags or any(facts.get(t) == 'var' for t in ('fever', 'high_fever', 'mild_fever')))
    stiff = 'stiff_neck' in flags or triage.get('stiff_neck_reported') == 'var'
    chest_clauses = [c for c in clauses if _found('chest', c)]
    chest = any(_found('chest_pressure', c) for c in chest_clauses) or (
        any(_found('chest_pain', c) for c in chest_clauses)
        and bool({'chest_spread', 'sweating', 'breathing'} & flags))
    # Black stool (2026-12-08, NHS Bleeding from the bottom: "Ask for an urgent GP appointment or get help
    # from NHS 111 if: your poo is black or dark red" -> Türkiye: same-day emergency department/doctor).
    # With dizziness, fainting or vomiting blood it is a possible major bleed -> 112.
    dizzy = bool(DIZZY.search(normalized)) or facts.get('dizziness') == 'var'
    black_stool_112 = 'black_stool' in flags and (dizzy or 'consciousness' in flags or 'vomiting_blood' in flags)
    today = [f for f in ('blood_in_stool', 'black_stool') if f in flags and not (f == 'black_stool' and black_stool_112)]
    emergency = [key for key, present in (
        ('breathing', 'breathing' in flags), ('consciousness', 'consciousness' in flags),
        ('stroke', 'stroke' in flags), ('chest', chest), ('meningitis', stiff and fever),
        ('rash', 'rash' in flags or ('purple_spots' in flags and fever)),
        ('thunderclap', 'thunderclap' in flags), ('vomiting_blood', 'vomiting_blood' in flags),
        ('black_stool', black_stool_112), ('clot_lung', clot_lung), ('cauda_equina', cauda),
        ('testis', testis), ('eye', eye)) if present]
    return dict(emergency=emergency, urgent_today=today,
                crisis='suicide' in flags, stiff_neck_alone='stiff_neck' in flags and not fever, flags=sorted(flags),
                questions=questions)


def emergency_result(keys):
    """One emergency message naming every finding; same shape as the other emergency results."""
    ordered = [k for k in EMERGENCY_ORDER if k in keys]
    reasons, sources = [], []
    for key in ordered:
        reasons.append(EMERGENCY_TEXT[key][0])
        sources.extend(s for s in EMERGENCY_TEXT[key][1] if s not in sources)
    message = ('Acil durum: hemen 112’yi arayın.\n' + ' '.join(reasons) +
               ' Sohbetin sonucunu beklemeyin; kendiniz araç kullanmayın. Bilinci bozuk veya güvenle yutamayan '
               'kişiye ağızdan yiyecek, içecek veya ilaç vermeyin. Bu bir tanı değildir.')
    return dict(status='emergency', candidates=[], questions=[], sources=sources, message=message,
                red_flags=ordered)


def urgent_today_text(finding):
    return URGENT_TODAY_TEXT.format(finding=finding)
