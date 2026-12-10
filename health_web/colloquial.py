"""Everyday-Turkish normalisation, run on folded text before any symptom or red-flag rule.

Called from turkish_nlp.spelling(), which extract(), red_flags.scan() and
unrecognized.leftover() all use, so the same rewrite reaches symptom extraction and the
independent red-flag layer.

Rules are closed and word-level (one input word -> one or more output words, never a
rewrite that depends on the neighbouring words), so they cannot change which body site
or which complaint a sentence names:

1. Spoken present-continuous endings: -(ı/i/u/ü)yo -> -yor, -yom -> -yorum,
   -yon/-yosun -> -yorsun, -yoz/-yoruz -> -yoruz, -yodu -> -yordu, -yomuş -> -yormuş.
   Only after a vowel i/u of the folded text (ı->i, ü->u), which every present-continuous
   form has ("ağrıyo", "kaşınıyo", "sıkışıyo", "alamıyom", "geliyo"), so nouns such as
   "radyo" or "stüdyo" are untouched.
2. Common written shortenings: "bi" -> "bir", "bişey" -> "bir şey", "bsm" -> "başım" ...
3. Everyday words for body functions: "çiş/işemek" -> "idrar/idrar yapmak",
   "kaka" -> "dışkı".

Anything not listed is left as it is; there is no fuzzy matching.
"""
import re

# 1. Verb endings (applied to folded words).
_ENDINGS = [
    (re.compile(r'\b(\w{2,}[iu])yo(?=$|[^\w])'), r'\1yor'),
    (re.compile(r'\b(\w{2,}[iu])yom(?=$|[^\w])'), r'\1yorum'),
    (re.compile(r'\b(\w{2,}[iu])yo(?:n|sun)(?=$|[^\w])'), r'\1yorsun'),
    (re.compile(r'\b(\w{2,}[iu])yo(?:z|ruz)(?=$|[^\w])'), r'\1yoruz'),
    (re.compile(r'\b(\w{2,}[iu])yodu(?=$|[^\w])'), r'\1yordu'),
    (re.compile(r'\b(\w{2,}[iu])yomus(?=$|[^\w])'), r'\1yormus'),
]

# 2 + 3. Whole-word replacements (folded keys; values are folded too).
WORDS = {
    # shortenings
    'bi': 'bir', 'bisey': 'bir sey', 'bisi': 'bir sey', 'biseyler': 'bir seyler', 'bisiler': 'bir seyler',
    'bsm': 'basim', 'bnm': 'benim', 'tmm': 'tamam', 'dimi': 'degil mi', 'yada': 'ya da',
    'olcak': 'olacak', 'gelcek': 'gelecek', 'olcam': 'olacagim', 'napcam': 'ne yapacagim',
    # urine (çiş, işemek)
    'cis': 'idrar', 'cisim': 'idrarim', 'cisimi': 'idrar', 'cisimde': 'idrarimda', 'cisimin': 'idrarimin',
    'cise': 'idrara', 'cisten': 'idrardan',
    'isiyorum': 'idrar yapiyorum', 'isiyor': 'idrar yapiyor', 'iserken': 'idrar yaparken',
    'iseyemiyorum': 'idrar yapamiyorum', 'iseyemiyor': 'idrar yapamiyor', 'isemek': 'idrar yapmak',
    'isemekte': 'idrar yapmakta', 'isedim': 'idrar yaptim', 'iseyince': 'idrar yapinca',
    'isemiyorum': 'idrar yapmiyorum',
    # stool (kaka)
    'kaka': 'diski', 'kakam': 'diskim', 'kakamda': 'diskimda', 'kakami': 'diskimi', 'kakasi': 'diskisi',
}
_WORD = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, WORDS), key=len, reverse=True)) + r')\b')


def normalize(folded):
    """Rewrite everyday forms in already folded text (see module docstring)."""
    for pattern, replacement in _ENDINGS:
        folded = pattern.sub(replacement, folded)
    return _WORD.sub(lambda m: WORDS[m.group(1)], folded)
