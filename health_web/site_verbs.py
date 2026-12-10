"""Body site x verb table for everyday complaints ("kulağım zonkluyor", "dizimde şişlik var").

Hand-checked mapping approved by the user on 2026-12-07; it is NOT an automatic cross product.
Every (site, verb group) pair is written out below:
- a token: the phrase is recorded as that symptom;
- None: deliberately unmapped (no model/catalog token fits); listed in the scenario report
  as "eşlenmedi", never guessed.
Pairs that are absent are simply not recognised by this table.

Sites with their own logic are intentionally not in the table: chest (red flags), head (dizziness is
not headache), abdomen/stomach (abdominal flow; abdominal swelling is never joint swelling) and
throat (acute airway swelling). Arm/leg/face numbness is recorded as plain "numbness"; the stroke
rule (turkish_nlp / red_flags / the grouped numbness question) runs independently of the table.
Patterns accept only positive forms; "...ağrımıyor" matches nothing and "... yok" is negated
by the usual clause polarity.

2026-12-08 (user decision, "kolay kazanımlar"): the same table is also read
- with time/frequency words between site and verb ("belim yıllardır ağrıyor", "kulağım arada akıyor");
- with a genitive site and a sub-part ("dirseğimin ucu şişti", "bileğimin üstünde şişlik");
- with an accusative site and a movement ("omzumu kaldırınca ağrıyor") -- pain only;
- with two verbs in a row ("ellerim kızardı kaşınıyor");
- with coordinated sites ("boynum ve belim ağrıyor" -> both);
- in a following clause that only has a verb ("dişim kırıldı, ağrıyor"): the last named site is
  carried over, never across a clause naming another body part of the speaker ("karnım ...").
New verb groups: ear blockage / ringing / humming, eye dryness / grittiness.
"""
import re

# Possessive (verb form) and locative (noun form) spellings of each site, folded (ı->i, ü->u ...).
# Third-person forms are included for complaints about a child or relative ("kulağı ağrıyor").
SITES = {
    'kulak': (r'kulag(?:im|i)|kulaklar(?:im|i)', r'kulag(?:imda|inda)|kulaklar(?:imda|inda)'),
    'goz': (r'goz(?:um|u|lerim|leri)', r'goz(?:umde|unde|lerimde|lerinde)'),
    'goz_kapagi': (r'goz kapag(?:im|i)|goz kapaklar(?:im|i)', r'goz kapag(?:imda|inda)|goz kapaklar(?:imda|inda)'),
    'dis': (r'dis(?:im|lerim)', r'dis(?:imde|lerimde)'),
    'dis_eti': (r'dis ?et(?:im|i|lerim|leri)', r'dis ?et(?:imde|inde|lerimde|lerinde)'),
    'boyun': (r'boyn(?:um|u)|ensem', r'boyn(?:umda|unda)|ensemde'),
    'omuz': (r'om(?:u)?z(?:um|u)|omuzlar(?:im|i)', r'om(?:u)?z(?:umda|unda)|omuzlar(?:imda|inda)'),
    'sirt': (r'sirt(?:im|i)', r'sirt(?:imda|inda)'),
    'bel': (r'belim', r'belimde'),
    'bogur': (r'bogr(?:um|u)|bogurlerim', r'bogr(?:umde|unde)|bogurlerimde'),
    'kasik': (r'kasig(?:im|i)|kasiklar(?:im|i)', r'kasig(?:imda|inda)|kasiklar(?:imda|inda)|(?:sag |sol )?kasikta'),
    'diz': (r'diz(?:im|i|lerim|leri)', r'diz(?:imde|inde|lerimde|lerinde)'),
    'dirsek': (r'dirseg(?:im|i)|dirsekler(?:im|i)', r'dirseg(?:imde|inde)|dirsekler(?:imde|inde)'),
    'bilek': (r'(?:el )?bileg(?:im|i)|(?:el )?bilekler(?:im|i)', r'(?:el )?bileg(?:imde|inde)|(?:el )?bilekler(?:imde|inde)'),
    'ayak_bilegi': (r'ayak bileg(?:im|i)|ayak bilekler(?:im|i)', r'ayak bileg(?:imde|inde)|ayak bilekler(?:imde|inde)'),
    'el': (r'el(?:im|i|lerim|leri)|parmag(?:im|i)|parmaklar(?:im|i)',
           r'el(?:imde|inde|lerimde|lerinde)|parmag(?:imda|inda)|parmaklar(?:imda|inda)'),
    'ayak': (r'ayag(?:im|i)|ayaklar(?:im|i)|ayak (?:bas)?parmag(?:im|i)|ayak parmaklar(?:im|i)',
             r'ayag(?:imda|inda)|ayaklar(?:imda|inda)|ayak (?:bas)?parmag(?:imda|inda)|ayak parmaklar(?:imda|inda)'),
    # "baldır" (calf) is a sub-region of the leg (2026-12-08).
    'bacak': (r'bacag(?:im|i)|bacaklar(?:im|i)|baldir(?:im|i|larim)', r'bacag(?:imda|inda)|bacaklar(?:imda|inda)|baldir(?:imda|inda|larimda)'),
    'kol': (r'kol(?:um|u|larim|lari)', r'kol(?:umda|unda|larimda|larinda)'),
    'kalca': (r'kalca(?:m|si|larim|lari)', r'kalca(?:mda|sinda|larimda|larinda)'),
    'eklem': (r'eklem(?:im|i|lerim|leri)', r'eklem(?:imde|inde|lerimde|lerinde)'),
    # Plural only: "kasım" is also the month (Kasım).
    'kas': (r'kaslar(?:im|i)', r'kaslar(?:imda|inda)'),
    'yuz': (r'yuz(?:um|u)|yanag(?:im|i)|yanaklar(?:im|i)', r'yuz(?:umde|unde)|yanag(?:imda|inda)|yanaklar(?:imda|inda)'),
    'cene': (r'cene(?:m|si)', r'cene(?:mde|sinde)'),
    'cilt': (r'cild(?:im|i)|derim|her yer(?:im|i)|vucud(?:um|u)', r'cild(?:imde|inde)|derimde|vucud(?:umda|unda)'),
    # "kafam/başım" only for itching (scalp); head pain keeps its own rules.
    # 2026-12-09: third person ("kafasında", child) and the hair itself ("saçımda kel bir yer").
    'sacli_deri': (r'sacli deri(?:m|si)|kafa deri(?:m|si)|kafa(?:m|si)|basim|sac(?:im|i|larim|lari)',
                   r'sacli deri(?:mde|sinde)|kafa deri(?:mde|sinde)|kafa(?:mda|sinda)|basimda|'
                   r'sac(?:imda|inda|larimda|larinda)|sac(?:imin|larimin|inin) (?:arasinda|dibinde|icinde)'),
    'makat': (r'makat(?:im|i)|popom|anusum', r'makat(?:imda|inda|ta)|popomda|anusumda'),
    'testis': (r'testis(?:im|i|lerim|leri)|yumurtalar(?:im|i)', r'testis(?:imde|inde|lerimde|lerinde)|yumurtalar(?:imda|inda)'),
    'agiz': (r'agz(?:im|i)', r'agz(?:imda|inda)|agzimin icinde'),
    'burun': (r'burn(?:um|u)', r'burn(?:umda|unda)'),
}
# One plain possessive per site, used when a bare verb clause inherits the last named site.
CANON = {
    'kulak': 'kulagim', 'goz': 'gozum', 'goz_kapagi': 'goz kapagim', 'dis': 'disim', 'dis_eti': 'dis etim',
    'boyun': 'boynum', 'omuz': 'omzum', 'sirt': 'sirtim', 'bel': 'belim', 'bogur': 'bogrum', 'kasik': 'kasigim',
    'diz': 'dizim', 'dirsek': 'dirsegim', 'bilek': 'bilegim', 'ayak_bilegi': 'ayak bilegim', 'el': 'elim',
    'ayak': 'ayagim', 'bacak': 'bacagim', 'kol': 'kolum', 'kalca': 'kalcam', 'eklem': 'eklemim',
    'kas': 'kaslarim', 'yuz': 'yuzum', 'cene': 'cenem', 'cilt': 'cildim', 'sacli_deri': 'kafam',
    'makat': 'makatim', 'testis': 'testisim', 'agiz': 'agzim', 'burun': 'burnum',
}
# Dative forms, only for "...a kramp giriyor" ("baldırıma kramp giriyor").
DATIVE = {
    'bacak': r'bacag(?:ima|ina)|bacaklar(?:ima|ina)|baldir(?:ima|ina|larima)',
    'kas': r'kaslar(?:ima|ina)',
    'sirt': r'sirt(?:ima|ina)',
}

# Verb groups: (verb forms after the possessive site, noun forms after the locative site).
VERBS = {
    'agri': (r'agriyor|agridi|agrimaya basladi|sizliyor|sizladi|zonkluyor|zonkladi|aciyor|acidi',
             r'agri(?:si|m|lar|lari)?|sizi|sizlama|zonklama'),
    'kasinti': (r'kasiniyor|kasindi', r'kasinti(?:si|m)?'),
    'sislik': (r'sisti|sisiyor|sismis|sis|sislendi', r'sislik|sisme'),
    'yanma': (r'yaniyor', r'yanma(?: hissi)?'),
    'kizariklik': (r'kizardi|kizariyor|kizarik|kipkirmizi(?: oldu)?', r'kizariklik'),
    'uyusma': (r'uyusuyor|uyustu|uyusmus|uyusmustu|uyusuk', r'uyusma'),
    'karincalanma': (r'karincalaniyor|karincalandi', r'karincalanma'),
    'kanama': (r'kaniyor|kanadi', r'kanama'),
    'akinti': (r'akiyor', r'akinti'),
    'tutulma': (r'tutuluyor|tutuldu|tutuk|kaskati(?: oluyor)?', r'sertlik|tutukluk|tutulma'),
    'kramp': (r'kramp (?:giriyor|girdi|oluyor)', r'kramp(?:lar)?'),
    # 2026-12-08: ear and eye sensations named by the user.
    'tikanma': (r'tikandi|tikaniyor|tikali|tikanik|tikanmis', r'tikaniklik|tikanma(?: hissi)?'),
    'cinlama': (r'cinliyor|cinladi', r'cinlama'),
    'ugultu': (r'ugulduyor|ugulduyorum|ugulduyordu', r'ugultu'),
    'kuruluk': (r'kuru|kupkuru|kuruyor|kurudu', r'kuruluk'),
    'batma': (r'batiyor|batti', r'batma(?: hissi)?|kumlanma'),
    # 2026-12-09: flaking/dandruff and bald patches (scalp and skin).
    'pullanma': (r'pul pul (?:dokuluyor|oluyor|kalkiyor|soyuluyor|oldu)|pullaniyor|pullandi|pullanmis|'
                 r'kepekleniyor|kepeklendi|kepek (?:yapiyor|yapti|doluyor|oldu)',
                 r'pul(?:lar|lanma)?|pul pul (?:\w+ )?(?:dokulme|kepek|leke)\w*|kepek(?:lenme|ler)?'),
    'kel': (r'kellesti|kellesiyor|sacsiz kaldi|(?:bir |bi )?yeri (?:kel|sacsiz) (?:kaldi|oldu)',
            r'(?:kel|sacsiz|cascavlak) (?:bir |bi )?(?:yer|bolge|alan|leke|kisim|nokta)\w*|kellik'),
}

# The approved table. None = "eşlenmedi" (reported, not guessed).
TABLE = {
    'kulak': dict(agri='ear_pain', kasinti='ear_itching', sislik=None, yanma=None,
                  kizariklik='redness_in_ear', kanama='bleeding_from_ear', akinti='ear_discharge',
                  tikanma='plugged_ear', cinlama='ringing_in_ear', ugultu='ringing_in_ear'),
    'goz': dict(agri='pain_in_eye', kasinti='itchy_eyes', sislik='swollen_eye', yanma='eye_burning',
                kizariklik='redness_of_eyes', kanama='bleeding_from_eye', kuruluk='dry_eyes', batma='gritty_eyes'),
    'goz_kapagi': dict(agri='eyelid_pain', kasinti='itchy_eyelid', sislik='eyelid_swelling'),
    'dis': dict(agri='toothache', kasinti=None, sislik=None, kanama=None),
    'dis_eti': dict(agri='gum_pain', kasinti=None, sislik='swollen_gums', kanama='bleeding_gums'),
    'boyun': dict(agri='neck_pain', kasinti=None, sislik='neck_swelling'),
    'omuz': dict(agri='shoulder_pain', kasinti=None, sislik=None, tutulma='shoulder_stiffness'),
    'sirt': dict(agri='back_pain', kasinti=None, sislik=None, tutulma='back_stiffness', kramp='back_cramps'),
    'bel': dict(agri='lower_back_pain', kasinti=None, sislik=None, tutulma=None),
    'bogur': dict(agri='flank_pain', kasinti=None, sislik=None),
    'kasik': dict(agri='groin_pain', kasinti=None, sislik='groin_mass'),
    'diz': dict(agri='knee_pain', kasinti=None, sislik='knee_swelling', tutulma='joint_stiffness'),
    'dirsek': dict(agri='elbow_pain', kasinti=None, sislik='elbow_swelling'),
    'bilek': dict(agri='wrist_pain', kasinti=None, sislik='wrist_swelling'),
    'ayak_bilegi': dict(agri='ankle_pain', kasinti=None, sislik='ankle_swelling'),
    'el': dict(agri='hand_or_finger_pain', kasinti='itching', sislik='hand_or_finger_swelling',
               uyusma='hand_numbness', karincalanma='tingling', tutulma='hand_stiffness'),
    'ayak': dict(agri='foot_or_toe_pain', kasinti=None, sislik='foot_or_toe_swelling',
                 karincalanma='tingling', uyusma=None),
    'bacak': dict(agri='leg_pain', kasinti=None, sislik='swollen_legs', kramp='leg_cramps',
                  karincalanma='tingling', tutulma='leg_stiffness', uyusma='numbness'),
    'kol': dict(agri='arm_pain', kasinti=None, sislik='arm_swelling', tutulma='arm_stiffness',
                karincalanma='tingling', uyusma='numbness'),
    'kalca': dict(agri='hip_pain', kasinti=None, sislik=None, tutulma='hip_stiffness'),
    'eklem': dict(agri='joint_pain', kasinti=None, sislik='swelling_joints'),
    'kas': dict(agri='muscle_pain', kasinti=None, sislik=None, kramp='cramps'),
    'yuz': dict(agri='facial_pain', kasinti=None, sislik='facial_swelling', kizariklik='skin_redness',
                uyusma='numbness'),
    'cene': dict(agri=None, kasinti=None, sislik='jaw_swelling'),
    'cilt': dict(agri=None, kasinti='itching', sislik=None, kizariklik='skin_redness', yanma=None,
                 pullanma='skin_dryness_peeling'),
    'sacli_deri': dict(kasinti='itchy_scalp', pullanma='flaky_scalp', kel='scalp_bald_patch'),
    'makat': dict(agri='pain_in_anal_region', kasinti='itching_of_anus', sislik=None, kanama='rectal_bleeding'),
    'testis': dict(agri='testicular_pain', kasinti=None, sislik='scrotal_swelling'),
    'agiz': dict(agri='mouth_pain', kasinti=None, sislik=None, yanma=None),
    'burun': dict(agri=None, kasinti=None, sislik=None, kanama='nosebleed'),
}

# Words allowed between the site and the verb, in addition to turkish_nlp.FILL: intensifiers and
# time/frequency words ("yıllardır", "arada", "geceleri"). Closed list.
EXTRA_WORDS = (r'birden|aniden|hafif|asiri|siddetli|cok siddetli|deli gibi|tas gibi|bicak gibi|igne gibi|yillardir|aylardir|'
               r'haftalardir|gunlerdir|uzun suredir|son gunlerde|arada(?: bir| sirada)?|geceleri|gece|sabahlari|'
               r'aksamlari|sik sik|devamli|her gun|zaman zaman|bugun|dunden beri|tekrar')
# Sub-parts after a genitive site ("dirseğimin ucu", "bileğimin üstünde").
PART_POSS = r'(?:ucu|ustu|alti|arkasi|ici|kenari|cevresi|yani|disi|on tarafi|arka tarafi)'
PART_LOC = r'(?:ucunda|ustunde|altinda|arkasinda|icinde|kenarinda|cevresinde|yaninda|disinda)'
# A movement that brings the pain on ("kaldırınca", "bükünce", "hareket ettirince", "basınca").
MOVE = r'(?:\w+ )?\w+(?:inca|ince|unca|unce|dikca|dikce|dukca|dukce)'


def _gen(poss):
    """Genitive of every possessive spelling: "dirseğim" -> "dirseğimin", "kulağı" -> "kulağının"."""
    return r'(?:' + poss + r')n?[iu]n'


def _acc(poss):
    """Accusative of every possessive spelling: "omzum" -> "omzumu", "elim" -> "elimi"."""
    return r'(?:' + poss + r')y?[iu]'


ALL_VERBS = '|'.join(verb for verb, _ in VERBS.values())
# Round 5: the optional word before the movement word must not be another table verb, otherwise
# "kulağım kaşınıyor, dokununca acıyor" became one pain span and the itching was lost.
MOVE = r'(?:(?!(?:' + ALL_VERBS + r')(?!\w))\w+ )?\w+(?:inca|ince|unca|unce|dikca|dikce|dukca|dukce)'


def patterns(fill):
    """(token, regex source) pairs for every mapped pair; positive forms only."""
    words = fill[len('(?:(?:'):-len(') )*')]
    between = r'(?:(?:' + words + r'|' + EXTRA_WORDS + r') )*'
    chained = r'(?:(?:' + ALL_VERBS + r') )?'
    result = []
    for site, groups in TABLE.items():
        poss, loc = SITES[site]
        gen = _gen(poss)
        for group, token in groups.items():
            if token is None:
                continue
            verb, noun = VERBS[group]
            result.append((token, r'(?:' + poss + r') ' + between + chained + r'(?:' + verb + r')'))
            result.append((token, r'(?:' + loc + r') ' + between + r'(?:\w+ ){0,4}(?:' + noun + r')'))
            result.append((token, gen + r' ' + PART_POSS + r' ' + between + r'(?:' + verb + r')'))
            result.append((token, gen + r' ' + PART_LOC + r' ' + r'(?:\w+ ){0,3}(?:' + noun + r')'))
            if group == 'agri':
                result.append((token, r'(?:(?:' + poss + r')|' + _acc(poss) + r') ' + between + MOVE + r' '
                               + between + r'(?:' + verb + r')'))
            if group == 'kramp' and site in DATIVE:
                result.append((token, r'(?:' + DATIVE[site] + r') ' + between + r'kramp (?:giriyor|girdi|geliyor|oluyor)'))
    return result


_ANY_POSS = '|'.join(poss for poss, _ in SITES.values())
_DISTRIBUTE = None


def distribute(normalized, fill):
    """ "boynum ve belim ağrıyor" -> "boynum ağrıyor ve belim ağrıyor" (both sites from the table)."""
    global _DISTRIBUTE
    if _DISTRIBUTE is None:
        words = fill[len('(?:(?:'):-len(') )*')]
        between = r'((?:(?:' + words + r'|' + EXTRA_WORDS + r') )*)'
        _DISTRIBUTE = re.compile(r'(?<!\w)((?:' + _ANY_POSS + r')) ve (?=(?:' + _ANY_POSS + r') ' + between
                                 + r'(' + ALL_VERBS + r')(?!\w))')
    return _DISTRIBUTE.sub(lambda m: m.group(1) + ' ' + m.group(3) + ' ve ', normalized)


_SITE_RES = None
# A first-person possessive word that is not a table site ("karnım", "midem", "başım"): no carry-over.
_OWN_WORD = re.compile(r'\b\w{2,}(?:im|um|imde|umda|imda|umde|ime|uma|ima|ume)\b')


def _site_res():
    global _SITE_RES
    if _SITE_RES is None:
        _SITE_RES = [(site, re.compile(r'(?<!\w)(?:' + poss + r'|' + loc + r'|' + _gen(poss) + r'|' + _acc(poss)
                                       + (r'|' + DATIVE[site] if site in DATIVE else '') + r')(?!\w)'))
                     for site, (poss, loc) in SITES.items()]
    return _SITE_RES


def _sites_in(clause):
    found = []
    for site, pattern in _site_res():
        for match in pattern.finditer(clause):
            found.append((match.start(), match.end(), site))
    # Longest span wins at a position ("ayak bileğim" over "bileğim").
    found.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    kept, end = [], -1
    for start, stop, site in found:
        if start >= end:
            kept.append((start, site))
            end = stop
    return kept


_VERB_RE = {group: re.compile(r'(?<!\w)(' + verb + r')(?!\w)') for group, (verb, _) in VERBS.items()}


def carried(clauses):
    """Synthetic "site verb ..." clauses for bare verb clauses that follow a named table site.

    "dişim kırıldı, rengi koyulaştı, ağrıyor" -> "disim agriyor". At most six words, no own site,
    no other first-person body word; only mapped (site, verb) pairs. The words after the verb are
    kept, so uncertainty ("... gibi") still counts.
    """
    extra, last = [], None
    for clause in clauses:
        sites = _sites_in(clause)
        if sites:
            last = sites[-1][1]
            continue
        own = [w for w in _OWN_WORD.findall(clause)]
        if own:
            last = None
            continue
        if last is None or len(clause.split()) > 6:
            continue
        for group, token in TABLE[last].items():
            if token is None:
                continue
            match = _VERB_RE[group].search(clause)
            if match:
                extra.append(CANON[last] + ' ' + clause[match.start():])
                break
    return extra


def unmapped():
    """[(site, verb group)] deliberately left unmapped, for the report."""
    return [(site, group) for site, groups in TABLE.items() for group, token in groups.items() if token is None]


def unmapped_mentions(folded):
    """Unmapped pairs that occur in a folded, normalised message (for the report)."""
    found = []
    for site, group in unmapped():
        poss, loc = SITES[site]
        verb, noun = VERBS[group]
        if (re.search(r'\b(?:' + poss + r') (?:\w+ ){0,2}(?:' + verb + r')\b', folded)
                or re.search(r'\b(?:' + loc + r') (?:\w+ ){0,3}(?:' + noun + r')\b', folded)):
            found.append((site, group))
    return found
