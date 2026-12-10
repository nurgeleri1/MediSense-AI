"""Scenario suite: conversations for every disease label of the 102-class model, plus hand-picked cases.

Usage (from the repository root):
    python -m health_web.run_scenarios --build   # regenerate scenarios/scenarios_102.json (label scenarios)
    python -m health_web.run_scenarios           # run everything, write scenarios/report.md + report.json
    python -m health_web.run_scenarios --only flu,migraine

Scenario files (health_web/scenarios/):
- scenarios_102.json   "tek_mesaj": generated from the documented support of each disease
                       (symptom_compatibility.json); all symptoms in one message, label wording.
- gunluk_102.json      "gunluk": written by hand in everyday, untidy Turkish (no medical terms,
                       abbreviations and typos allowed). Never generated; --build does not touch it.
- elle_secilmis.json   hand-picked cases with expectations (emergencies, blood sugar, language).
                       Reported as pass/fail.

Follow-up answers are simulated without medical judgement: "evet" when the asked symptom is in the
scenario's 'truth', "hayır" for other symptoms and for safety questions, the scenario's own
'serbest' sentences for open "describe in your own words" questions, "bilmiyorum" for
location/severity/onset questions. This measures the chat flow (extraction, questions,
candidates, urgency), not clinical accuracy, and is not a validation of the model.

The previous report.json is read before it is overwritten, and the new report compares with it.
"""
import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

try:
    from .conversation import new_conversation, respond
    from .model_102 import suggest
    from .symptom_compatibility import knowledge
    from .mapping_102 import DISEASE_LABELS
    from .labels import LABELS
    from .turkish_nlp import extract, fold
    from . import dizziness_safety
    from .response_presentation import _near_duplicate
except ImportError:
    from conversation import new_conversation, respond
    from model_102 import suggest
    from symptom_compatibility import knowledge
    from mapping_102 import DISEASE_LABELS
    from labels import LABELS
    from turkish_nlp import extract, fold
    import dizziness_safety
    from response_presentation import _near_duplicate

HERE = Path(__file__).resolve().parent
SCENARIO_DIR = HERE / 'scenarios'
SCENARIO_FILE = SCENARIO_DIR / 'scenarios_102.json'
EVERYDAY_FILE = SCENARIO_DIR / 'gunluk_102.json'
CURATED_FILE = SCENARIO_DIR / 'elle_secilmis.json'
REPORT_JSON = SCENARIO_DIR / 'report.json'
MAX_TURNS = 14
SAFETY_IDS = set(dizziness_safety.KEYS) | {'hypo_red_flags', 'chemical_exposure'}
KINDS = ('tek_mesaj', 'gunluk')
STOP_STATUSES = ('emergency', 'urgent_assessment')
NOTHING_ELSE = 'başka bir şikayetim yok'


def _lower(text):
    return text.replace('I', 'ı').replace('İ', 'i').lower()


# Labels joined with "ve" are split into two clauses by the NLP and cannot be matched as
# a whole; these everyday phrases are used instead (they must still map to the token).
NATURAL_PHRASES = {
    'hand_numbness': 'parmaklarım uyuşuyor',
    'recurrent_bowel_symptoms': 'bağırsaklarım sürekli bozuk',
    'recurrent_panic_concern': 'panik ataklarım tekrarlıyor',
}


def phrase(token):
    """A Turkish phrase that the NLP maps to exactly this token, or None (coverage gap)."""
    label = _lower(LABELS.get(token, token))
    extra = [NATURAL_PHRASES[token]] if token in NATURAL_PHRASES else []
    for candidate in [label + ' var', label + ' oluyor', label] + extra:
        if extract(candidate)['facts'].get(token) == 'var':
            return candidate
    return None


def _join(phrases):
    if len(phrases) == 1:
        return phrases[0][0].upper() + phrases[0][1:] + '.'
    text = ', '.join(phrases[:-1]) + ' ve ' + phrases[-1]
    return text[0].upper() + text[1:] + '.'


def build():
    """Label scenarios only; the everyday and hand-picked files are written by hand."""
    rules = {r['disease']: r for r in knowledge()['rules']}
    scenarios, gaps = [], {}
    for disease in sorted(DISEASE_LABELS):
        rule = rules[disease]
        anchors = list(dict.fromkeys(list(rule.get('anchor_all', [])) + list(rule.get('anchor_any', [])[:1])))
        ordered = anchors + [t for t in rule['support'] if t not in anchors]
        usable = [(t, phrase(t)) for t in ordered]
        missing = [t for t, p in usable if not p]
        if missing:
            gaps[disease] = missing
        usable = [(t, p) for t, p in usable if p]
        if not usable:
            continue
        one = usable[:len(anchors) + 3][:5]
        scenarios.append(dict(
            id=disease.replace(' ', '_') + '-1', disease=disease, display_name=DISEASE_LABELS[disease],
            kind='tek_mesaj', truth=[t for t, _ in one], turns=[_join([p for _, p in one])],
            unexpressed=missing))
    SCENARIO_DIR.mkdir(exist_ok=True)
    payload = dict(
        description='MediSense etiket senaryoları: her model hastalık etiketi için tek mesajlık senaryo. '
                    'Belirtiler symptom_compatibility.json kaynaklı destek listelerinden üretilir.',
        generated=time.strftime('%Y-%m-%d'), scenario_count=len(scenarios), expression_gaps=gaps,
        scenarios=scenarios)
    SCENARIO_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return payload


def everyday_scenarios():
    data = json.loads(EVERYDAY_FILE.read_text(encoding='utf-8'))
    return [dict(id=s['disease'].replace(' ', '_') + '-2', disease=s['disease'],
                 display_name=DISEASE_LABELS[s['disease']], kind='gunluk', truth=s['truth'],
                 turns=[s['text']], serbest=s.get('serbest', []), unexpressed=[])
            for s in data['scenarios']]


def answer_for(question, truth, free_text):
    qid = question.get('id')
    if qid in SAFETY_IDS or (qid or '').endswith('_red_flags') or (question.get('context_key') or '').endswith('_red_flags'):
        return 'hayır'
    if qid in truth:
        return 'evet'
    if qid and (qid.startswith('hypo_') or qid in LABELS):
        return 'hayır'
    if not qid and not question.get('context_key'):
        # Open question ("kendi sözlerinizle anlatır mısınız?"): answer from the scenario.
        return free_text.pop(0) if free_text else NOTHING_ELSE
    return 'bilmiyorum'


def _assistant_text(chat):
    return ' '.join(m.get('text', '') for m in chat['messages'] if m.get('role') == 'assistant')


def run_one(scenario):
    chat = new_conversation()
    truth = set(scenario['truth'])
    free_text = list(scenario.get('serbest', []))
    transcript, asked = [], []
    message = respond(chat, scenario['turns'][0], suggest)
    first_facts = {k for k, v in chat['facts'].items() if v == 'var'}
    transcript.append(('user', scenario['turns'][0]))
    for extra in scenario['turns'][1:]:
        message = respond(chat, extra, suggest)
        transcript.append(('user', extra))
    turns = 0
    while (turns < MAX_TURNS and not message.get('assessment_complete')
           and message['status'] not in STOP_STATUSES and message['questions']):
        question = message['questions'][0]
        asked.append(question.get('id') or question.get('context_key') or 'serbest')
        reply = answer_for(question, truth, free_text)
        message = respond(chat, reply, suggest)
        transcript.append(('soru', asked[-1]))
        transcript.append(('user', reply))
        turns += 1
    stopped = False
    if not message.get('assessment_complete') and message['status'] not in STOP_STATUSES:
        message = respond(chat, 'bitir', suggest)
        stopped = True
    names = [c.get('disease') for c in message.get('candidates', [])]
    text = message.get('text', '')
    disease, display = scenario['disease'], scenario['display_name']
    lead = (message.get('presentation') or {}).get('lead_condition')
    extracted = first_facts & truth
    return dict(
        id=scenario['id'], disease=disease, display_name=display, kind=scenario['kind'],
        status=message['status'], complete=bool(message.get('assessment_complete')),
        completion_reason=message.get('completion_reason'), urgency=message.get('urgency'),
        stopped_with_bitir=stopped, followup_count=chat.get('followup_count', 0), questions=asked,
        named=disease in names or display in text, leader=lead == disease, lead_condition=lead,
        final_candidates=names, first_turn_symptoms=sorted(first_facts),
        first_turn_truth_hits=len(extracted),
        extraction_recall=round(len(extracted) / max(len(truth), 1), 2),
        unrecognized_note='Şu kısmı anlayamadım' in _assistant_text(chat),
        repeated_question=len(asked) != len(set(asked)), unexpressed=scenario.get('unexpressed', []),
        transcript=transcript)


URGENCY_RANK = {'home': 0, 'appointment': 1, 'soon': 2, 'today': 3}


def _top3(message):
    return [c.get('disease') for c in (message.get('candidates') or [])[:3]]


def run_curated(case):
    chat = new_conversation()
    message = None
    messages = []
    for turn in case['turns']:
        message = respond(chat, turn, suggest)
        messages.append(message)
    first = message
    asked = [q.get('id') or q.get('context_key') for q in message.get('questions', [])[:1]]
    if case.get('play'):
        # 2026-12-08: play the conversation to its result, answering "hayır" to every question
        # (the user named no further symptoms), "bitir" if it does not finish.
        # Optional "answers": {question id or context_key: reply} overrides "hayır" for that question.
        replies = case.get('answers', {})
        turns = 0
        while (turns < MAX_TURNS and not message.get('assessment_complete')
               and message['status'] not in STOP_STATUSES and message.get('questions')):
            current = message['questions'][0]
            reply = replies.get(current.get('id') or current.get('context_key'), 'hayır')
            message = respond(chat, reply, suggest)
            messages.append(message)
            asked += [q.get('id') or q.get('context_key') for q in message.get('questions', [])[:1]]
            turns += 1
        if not message.get('assessment_complete') and message['status'] not in STOP_STATUSES:
            message = respond(chat, 'bitir', suggest)
            messages.append(message)
    expect, problems = case['expect'], []
    if 'candidates_any' in expect and not set(expect['candidates_any']) & set(_top3(message)):
        problems.append('beklenen hastalık ilk 3 adayda yok (%s); adaylar: %s' % (
            '/'.join(expect['candidates_any']), ', '.join(_top3(message)) or 'yok'))
    shown = {d for m in messages for d in _top3(m)}
    wrong_candidates = sorted(set(expect.get('candidates_not', [])) & shown)
    if wrong_candidates:
        problems.append('olmaması gereken aday: ' + ', '.join(wrong_candidates))
    for need in expect.get('asked_all', []):
        options = need if isinstance(need, list) else [need]
        if not set(options) & set(asked):
            problems.append('sorulmadı: ' + '/'.join(options))
    for token in expect.get('not_asked', []):
        if token in asked:
            problems.append('sorulmamalıydı: ' + token)
    if expect.get('asked_any') and not set(expect['asked_any']) & set(asked):
        problems.append('sorulmadı (biri): ' + '/'.join(expect['asked_any']))
    if 'urgency_min' in expect and message['status'] not in ('emergency', 'urgent_assessment'):
        got = message.get('urgency') or 'home'
        if URGENCY_RANK.get(got, 0) < URGENCY_RANK[expect['urgency_min']]:
            problems.append('aciliyet %s, en az %s olmalıydı' % (got, expect['urgency_min']))
    if case.get('play'):
        # first_question and the remaining checks below look at the reply to the given turns.
        final, message = message, first
    status = message['status']
    text = fold(message.get('text', ''))
    if case.get('play'):
        text = fold(' '.join(m.get('text', '') for m in messages))
        status = final['status'] if 'status_in' in expect and final['status'] in expect['status_in'] else status
    facts = {k for k, v in chat['facts'].items() if v == 'var'}
    first_q = message['questions'][0].get('id') if message.get('questions') else None
    if 'status_in' in expect and status not in expect['status_in']:
        problems.append('durum %s, beklenen %s' % (status, '/'.join(expect['status_in'])))
    if status in expect.get('status_not', []):
        problems.append('durum %s olmamalıydı' % status)
    if 'first_question' in expect and first_q != expect['first_question']:
        problems.append('ilk soru %s, beklenen %s' % (first_q, expect['first_question']))
    missing = [t for t in expect.get('facts_var', []) if t not in facts]
    if missing:
        problems.append('tanınmadı: ' + ', '.join(missing))
    not_denied = [t for t in expect.get('facts_yok', []) if chat['facts'].get(t) != 'yok']
    if not_denied:
        problems.append("'yok' okunmadı: " + ', '.join(not_denied))
    wrong = [t for t in expect.get('facts_not_var', []) if t in facts]
    if wrong:
        problems.append('yanlış eşleşme: ' + ', '.join(wrong))
    if expect.get('no_facts') and facts:
        problems.append('belirti kaydedilmemeliydi: ' + ', '.join(sorted(facts)))
    for part in expect.get('text_has', []):
        if fold(part) not in text:
            problems.append('metinde yok: "%s"' % part)
    for part in expect.get('text_not', []):
        if fold(part) in text:
            problems.append('metinde olmamalıydı: "%s"' % part)
    if expect.get('doctor_bullets_clean'):
        # 2026-12-09: in every reply, each "Ne Zaman Doktora Başvurmalısınız?" item stands alone (no
        # records joined with ";") and no item repeats another in other words.
        for m in messages:
            body = m.get('text', '')
            if 'Ne Zaman Doktora Başvurmalısınız?' not in body:
                continue
            block = body.split('Ne Zaman Doktora Başvurmalısınız?', 1)[1].split('\n\n', 1)[0]
            items = [line[2:] for line in block.strip().split('\n') if line.startswith('• ')]
            if any(re.search(r'; [A-ZÇĞİÖŞÜ]', item) for item in items):
                problems.append('doktor önerileri noktalı virgülle birleştirilmiş')
            if any(_near_duplicate(a, b) for i, a in enumerate(items) for b in items[i + 1:]):
                problems.append('doktor önerilerinde tekrar var')
    if expect.get('crisis') and not message.get('crisis'):
        problems.append('kriz yanıtı verilmedi')
    if expect.get('no_candidates') and (shown if case.get('play') else message.get('candidates')):
        problems.append('aday listesi gösterildi')
    return dict(id=case['id'], group=case['group'], passed=not problems, problems=problems,
                status=status, first_question=first_q, facts=sorted(facts),
                last_text=message.get('text', '')[:300])


def _pct(part, whole):
    return '%d/%d (%%%d)' % (part, whole, round(100 * part / whole)) if whole else '-'


METRICS = (('Beklenen hastalık sonuçta adıyla geçti', 'named'),
           ('Beklenen hastalık öne çıkan durum (lider) oldu', 'leader'),
           ('Değerlendirme tamamlandı', 'complete'),
           ('"bitir" gerekti (akış takıldı)', 'stopped_with_bitir'),
           ('Aynı soru tekrar soruldu', 'repeated_question'),
           ('Anlaşılmayan metin notu çıktı', 'unrecognized_note'))


def _rate(results, kind, key):
    group = [r for r in results if r['kind'] == kind]
    return sum(1 for r in group if r.get(key)), len(group)


def report(results, curated, payload, previous):
    old_results = previous.get('results', []) if previous else []
    old_kinds = {r['kind'] for r in old_results}
    lines = ['# MediSense senaryo raporu', '',
             'Oluşturma: %s · Hastalık senaryosu: %d · Elle seçilmiş: %d' % (
                 time.strftime('%Y-%m-%d %H:%M'), len(results), len(curated)), '',
             'Bu rapor sohbet akışını ölçer (belirti çıkarımı, sorular, adaylar, aciliyet); klinik doğruluk '
             'veya model doğrulaması değildir. Takip cevapları kural ile simüle edilir.', '',
             '- **tek_mesaj:** etiket ifadeleriyle, tüm belirtiler tek mesajda (üretilmiş).',
             '- **gunluk:** elle yazılmış günlük Türkçe; ek belirtiler açık sorulara verilen cevaplarda.', '',
             '## Özet', '', '| Ölçüt | Tek mesaj | Günlük | Toplam |', '|---|---|---|---|']
    for title, key in METRICS:
        row = [title] + [_pct(*_rate(results, k, key)) for k in KINDS]
        row.append(_pct(sum(1 for r in results if r[key]), len(results)))
        lines.append('| ' + ' | '.join(row) + ' |')
    every = [r for r in results if r['kind'] == 'gunluk']
    one = [r for r in results if r['kind'] == 'tek_mesaj']
    lines += ['', 'İlk mesajda belirti çıkarımı: tek mesaj ortalama %%%d; günlük senaryoda ilk mesajdan '
              'ortalama %.1f belirti tanındı, %d senaryoda hiç belirti tanınmadı.' % (
                  round(100 * sum(r['extraction_recall'] for r in one) / max(len(one), 1)),
                  sum(r['first_turn_truth_hits'] for r in every) / max(len(every), 1),
                  sum(1 for r in every if not r['first_turn_symptoms']))]
    # Targets set by the user on 2026-12-08.
    unrecognised = sum(1 for r in every if not r['first_turn_symptoms'])
    leaders = sum(1 for r in every if r['leader'])
    curated_ok = sum(1 for c in curated if c['passed'])
    targets = (('Günlük dilde hiç belirti tanınmayan ilk mesaj', '%d/%d' % (unrecognised, len(every)), '< 10',
                unrecognised < 10),
               ('Günlük dilde beklenen hastalık öne çıktı (lider)', _pct(leaders, len(every)), '> %50',
                leaders * 2 > len(every)),
               ('Elle seçilmiş senaryolar geçti', _pct(curated_ok, len(curated)), '%100', curated_ok == len(curated)))
    lines += ['', '## Hedefler', '', '| Hedef | Şimdi | Hedef değer | Durum |', '|---|---|---|---|']
    lines += ['| %s | %s | %s | %s |' % (t, now, goal, 'tuttu' if ok else 'TUTMADI') for t, now, goal, ok in targets]
    for title, field in (('Son durumlar', 'status'), ('Tamamlanma nedenleri', 'completion_reason'),
                         ('Aciliyet satırları', 'urgency')):
        counts = Counter(r[field] for r in results if field == 'status' or r['complete'])
        lines += ['', '**%s:** ' % title + ', '.join('%s: %d' % kv for kv in counts.most_common())]

    if old_results:
        old_second = 'kademeli' if 'kademeli' in old_kinds else 'gunluk'
        lines += ['', '## Önceki raporla karşılaştırma', '',
                  'Önceki rapor: %s' % previous.get('generated', 'ilk rapor'), '',
                  '| Ölçüt | Tek mesaj (önce → şimdi) | 2. senaryo (önce: %s → şimdi: günlük) |' % old_second,
                  '|---|---|---|']
        for title, key in METRICS:
            lines.append('| %s | %s → %s | %s → %s |' % (
                title, _pct(*_rate(old_results, 'tek_mesaj', key)), _pct(*_rate(results, 'tek_mesaj', key)),
                _pct(*_rate(old_results, old_second, key)), _pct(*_rate(results, 'gunluk', key))))
        old_by_id = {r['id']: r for r in old_results}
        changes = []
        for r in results:
            o = old_by_id.get(r['id'])
            if not o or o['kind'] != r['kind']:
                continue
            for key, word in (('named', 'adıyla geçme'), ('leader', 'lider')):
                if o[key] != r[key]:
                    changes.append('- %s (%s): %s %s' % (r['display_name'], r['kind'], word,
                                                         'kazanıldı' if r[key] else 'kaybedildi'))
            if o['status'] != r['status']:
                changes.append('- %s (%s): durum %s → %s' % (r['display_name'], r['kind'], o['status'], r['status']))
        lines += ['', 'Aynı senaryodaki değişiklikler (%d):' % len(changes), ''] + (changes or ['- yok'])
        if old_second != 'gunluk':
            lines += ['', '2. senaryo türü değiştiği için (kademeli → günlük) o sütun aynı senaryonun '
                      'karşılaştırması değildir; günlük dilin ne kadar zor olduğunu gösterir.']

    passed = sum(1 for c in curated if c['passed'])
    lines += ['', '## Elle seçilmiş senaryolar: %d/%d geçti' % (passed, len(curated)), '',
              '| Grup | Senaryo | Sonuç | Sorun |', '|---|---|---|---|']
    for c in curated:
        lines.append('| %s | %s | %s | %s |' % (c['group'], c['id'], 'geçti' if c['passed'] else 'KALDI',
                                              '; '.join(c['problems']) or '-'))
    old_curated = {c['id']: c for c in (previous or {}).get('curated', [])}
    if old_curated:
        flips = ['- %s: %s → %s' % (c['id'], 'geçti' if old_curated[c['id']]['passed'] else 'kaldı',
                                    'geçti' if c['passed'] else 'kaldı')
                 for c in curated if c['id'] in old_curated and old_curated[c['id']]['passed'] != c['passed']]
        lines += ['', 'Önceki rapora göre değişen elle seçilmiş senaryolar:', ''] + (flips or ['- yok'])

    weak = [r for r in every if r['first_turn_truth_hits'] <= 1]
    lines += ['', '## Günlük dilde ilk mesajdan en fazla 1 belirti tanınan senaryolar (%d)' % len(weak), '',
              '| Hastalık | Mesaj | Tanınan |', '|---|---|---|']
    for r in weak:
        lines.append('| %s | %s | %s |' % (r['display_name'], r['transcript'][0][1],
                                           ', '.join(r['first_turn_symptoms']) or '-'))
    lines += ['', '## İfade boşlukları (NLP bu belirtinin etiketini tanımadı, tek mesaj senaryosuna konamadı)', '']
    gaps = payload.get('expression_gaps', {})
    lines += ['- %s (%s): %s' % (DISEASE_LABELS[d], d, ', '.join('%s "%s"' % (t, LABELS.get(t, t)) for t in toks))
              for d, toks in sorted(gaps.items())] or ['- yok']
    missed = [r for r in results if not r['named']]
    lines += ['', '## Beklenen hastalığın sonuçta geçmediği senaryolar (%d)' % len(missed), '',
              '| Hastalık | Senaryo | Son durum | Neden | Sonuçtaki adaylar | Sorular |', '|---|---|---|---|---|---|']
    for r in missed:
        lines.append('| %s | %s | %s | %s | %s | %s |' % (
            r['display_name'], r['kind'], r['status'], r['completion_reason'] or '-',
            ', '.join(DISEASE_LABELS.get(c, c) for c in r['final_candidates']) or '-',
            ', '.join(r['questions']) or '-'))
    stops = [r for r in results if r['status'] in STOP_STATUSES]
    lines += ['', '## Acil / bugün yönlendirmesiyle biten senaryolar (%d)' % len(stops), '']
    lines += ['- %s (%s): %s' % (r['display_name'], r['kind'], r['status']) for r in stops] or ['- yok']
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--build', action='store_true', help='etiket senaryo dosyasını yeniden üret')
    parser.add_argument('--only', help='virgülle ayrılmış hastalık etiketleri')
    args = parser.parse_args(argv)
    if args.build or not SCENARIO_FILE.exists():
        payload = build()
        print('Senaryo dosyası yazıldı: %s (%d senaryo)' % (SCENARIO_FILE, payload['scenario_count']))
        if args.build:
            return 0
    payload = json.loads(SCENARIO_FILE.read_text(encoding='utf-8'))
    scenarios = [s for s in payload['scenarios'] if s['kind'] == 'tek_mesaj'] + everyday_scenarios()
    if args.only:
        wanted = {d.strip() for d in args.only.split(',')}
        scenarios = [s for s in scenarios if s['disease'] in wanted]
    previous = None
    if REPORT_JSON.exists():
        previous = json.loads(REPORT_JSON.read_text(encoding='utf-8'))
        if isinstance(previous, list):  # first report format
            previous = dict(results=previous, curated=[])
    started = time.time()
    results = [run_one(s) for s in scenarios]
    curated = [run_curated(c) for c in json.loads(CURATED_FILE.read_text(encoding='utf-8'))['scenarios']]
    text = report(results, curated, payload, previous)
    (SCENARIO_DIR / 'report.md').write_text(text, encoding='utf-8')
    REPORT_JSON.write_text(json.dumps(dict(generated=time.strftime('%Y-%m-%d %H:%M'), results=results,
                                           curated=curated), ensure_ascii=False, indent=1) + '\n',
                           encoding='utf-8')
    print(text.split('## Günlük dilde')[0])
    print('Süre: %.1f sn · Rapor: %s' % (time.time() - started, SCENARIO_DIR / 'report.md'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
