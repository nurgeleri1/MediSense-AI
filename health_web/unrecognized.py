"""The part of a complaint message that no rule understood, so it is not dropped silently.

Only for a new complaint message (not an answer to an active question) in which at least one
symptom was recognised and nothing else (triage/context) was read: the recognised phrases,
duration phrases and filler words are removed; a remaining run with at least two content
words is quoted back ("Şu kısmı anlayamadım: '…' Biraz açar mısınız?"). Single words and
filler-only remainders are not shown, so the line does not become noise. The conversation
is never stopped by it.
"""
import re
try:
    from .turkish_nlp import fold, spelling
except ImportError:
    from turkish_nlp import fold, spelling

FILLER = set('''var yok ve ile cok biraz de da ama fakat ancak bir su an simdi bugun dun dunden beri sabah sabahtan
aksam aksamdan gece geceden oldu oluyor gibi hem bende benim ben sanki epey hafif siddetli yuksek en daha ayrica
sonra once icin galiba herhalde iyi kotu mi mu bu o fazla hep surekli ara sira bazen hala yine gene artik gun gundur
gunden gunluk hafta haftadir haftadan ay aydir aydan saat saattir saatten iki uc dort bes alti yedi kac birkac tane
kere defa merhaba selam doktor hocam lutfen yardim acaba ki ne neden nasil cunku diye kadar beri basladi basliyor
baslayan devam ediyor ediyorum oldum olarak gercekten cidden tam asiri epeyce oldukca'''.split())
# Drug timing ("yeni başladığım ilaçtan sonra", "ilacı içtikten sonra"): the drug module answers it,
# so it is not quoted back as not understood.
FILLER |= set('''ilac ilaci ilactan ilaclari ilaclardan ilacimi ilacimdan hap hapi haptan yeni basladigim
kullandigim kullanmaya aldigim aldiktan ictikten ictigim ictim aldim kullaniyorum'''.split())
MIN_CONTENT_WORDS = 2


def _words(text):
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text)


def leftover(text, parsed):
    """The original-cased run of unrecognised words, or None."""
    if not parsed.get('mentions') or parsed.get('triage') or parsed.get('context'):
        return None
    words = _words(text)
    # The everyday-Turkish layer may turn one word into two ("işerken" -> "idrar yaparken");
    # each normalised word keeps the index of the original word it came from.
    folded, owner = [], []
    for index, word in enumerate(words):
        for part in spelling(fold(word)).split():
            folded.append(part)
            owner.append(index)
    covered = [False] * len(folded)
    phrases = [m.get('evidence', '') for m in parsed['mentions']] + list(parsed.get('durations', []))
    # 2026-12-09: when/where words ("merdiven çıkınca", "sabahları") are context, not unknown text.
    phrases += list(parsed.get('situations', []))
    for phrase in phrases:
        target = _words(phrase)
        # A phrase rebuilt by the site table ("dişim ... ağrıyor" -> "disim agriyor", "boynum ve belim
        # ağrıyor") is not contiguous in the message: its trailing words (the verb part) still count.
        while target:
            found = False
            for start in range(len(folded) - len(target) + 1):
                if folded[start:start + len(target)] == target:
                    found = True
                    for i in range(start, start + len(target)):
                        covered[i] = True
            if found:
                break
            target = target[1:]
    best = []
    run = []
    for i, word in enumerate(folded):
        if covered[i]:
            if run:
                best = max(best, _trim(run, folded), key=lambda r: _content(r, folded))
            run = []
        else:
            run.append(i)
    if run:
        best = max(best, _trim(run, folded), key=lambda r: _content(r, folded))
    best = _trim(best, folded)
    if _content(best, folded) < MIN_CONTENT_WORDS:
        return None
    return ' '.join(words[i] for i in dict.fromkeys(owner[j] for j in best))


def _content(run, folded):
    return sum(1 for i in run if folded[i] not in FILLER and len(folded[i]) >= 3)


def _trim(run, folded):
    while run and folded[run[0]] in FILLER:
        run = run[1:]
    while run and folded[run[-1]] in FILLER:
        run = run[:-1]
    return run


def note(text, parsed):
    part = leftover(text, parsed)
    return 'Şu kısmı anlayamadım: “' + part + '”. Biraz açar mısınız?' if part else None
