"""Read-only production evaluation; writes new audit artifacts only."""
from collections import Counter
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from .nlp_audit_scenarios import SCENARIOS
from .turkish_nlp import extract
from .conversation import new_conversation, respond
from .model_102 import suggest
from .app import existing_assistant

HERE = Path(__file__).resolve().parent


def run():
    # Hash production source and principal model/metadata before/after evaluation.
    protected = [p for p in HERE.glob('*.py') if not p.name.startswith(('test_', 'evaluate_', 'nlp_audit_'))]
    protected += list((HERE / 'models_102').glob('*'))
    def hashes():
        result = {}
        for p in protected:
            if p.is_file():
                with p.open('rb') as stream:
                    result[str(p.relative_to(HERE))] = hashlib.file_digest(stream, 'sha256').hexdigest()
        return result
    before = hashes()
    results = []
    with ExitStack() as guards:
        for target in ('socket.create_connection', 'socket.getaddrinfo',
                       'socket.socket.connect', 'socket.socket.connect_ex'):
            guards.enter_context(patch(target, side_effect=AssertionError('Offline audit: network forbidden')))
        for scenario in SCENARIOS:
            parsed = extract(scenario['text'], scenario['pending'])
            actual = dict(facts=parsed['facts'], triage=parsed['triage'],
                          duration=parsed['durations'], context=parsed['context'], status=None)
            if scenario['initial_facts'] is not None or scenario['expected_status'] is not None:
                chat = new_conversation()
                chat['facts'].update(scenario['initial_facts'] or {})
                chat['pending'] = scenario['pending']
                chat['pending_safety'] = scenario['pending'] == 'persistent_sudden_chest_pain'
                message = respond(chat, scenario['text'], suggest, existing_assistant().EMERGENCY)
                actual.update(facts=chat['facts'], triage=chat['triage'],
                              duration=chat['durations'], context=chat['context'], status=message['status'])
            checks = dict(facts=actual['facts'] == scenario['expected_facts'],
                          triage=actual['triage'] == scenario['expected_triage'])
            for key in ('duration', 'severity', 'trend'):
                expected = scenario['expected_' + key]
                if expected is not None:
                    observed = actual['duration'] if key == 'duration' else actual['context'].get(key)
                    # A dedicated existing feature can already encode severity;
                    # do not require a duplicate new context field for that case.
                    if key == 'severity' and observed is None:
                        encoded = {'mild_fever': 'hafif', 'high_fever': 'yuksek',
                                   'severe_difficulty_breathing': 'siddetli'}
                        observed = {token: value for token, value in encoded.items()
                                    if actual['facts'].get(token) == 'var'} or None
                    checks[key] = observed == expected
            expected_status = scenario['expected_status']
            if expected_status is not None:
                checks['status'] = (actual['status'] != 'emergency' if expected_status == 'not_emergency'
                                    else actual['status'] == expected_status)
            results.append(dict(scenario=scenario, actual=actual, checks=checks, passed=all(checks.values())))
    after = hashes()
    if before != after:
        raise RuntimeError('Protected source/model hashes changed during evaluation')
    summary = dict(total=len(results), passed=sum(r['passed'] for r in results),
                   fact_and_triage_passed=sum(r['checks']['facts'] and r['checks']['triage'] for r in results),
                   failed_checks=dict(Counter(k for r in results for k, ok in r['checks'].items() if not ok)),
                   protected_hashes_unchanged=True, protected_hashes=before)
    output = HERE / 'nlp_audit_results.json'
    output.write_text(json.dumps(dict(summary=summary, results=results), ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Türkçe anlama: sentetik senaryo sonuçları', '',
             'Üretim kodu değiştirilmeden değerlendirilmiştir. Bu sonuçlar klinik doğrulama değildir.', '',
             f"Toplam: {summary['total']}; tüm beklentileri karşılayan: {summary['passed']}; "
             f"belirti ve triyajı doğru: {summary['fact_and_triage_passed']}.", '',
             'Süre ifadeleri metin olarak karşılaştırılır. Şiddet/seyir için beklenen context alanları önerilen kabul sözleşmesidir; mevcut sistemde bu alanların bulunmaması eksik kapsam sayılır.', '',
             '| ID | Kategori | Girdi | Beklenen belirti / durum | Süre / şiddet / seyir | Sonuç |',
             '| --- | --- | --- | --- | --- | --- |']
    for r in results:
        s = r['scenario']
        expectation = dict(facts=s['expected_facts'], triage=s['expected_triage'], pending=s['pending'],
                           initial=s['initial_facts'], status=s['expected_status'])
        metadata = {k: s['expected_' + k] for k in ('duration', 'severity', 'trend')}
        outcome = 'Başarılı' if r['passed'] else 'Eksik: ' + ', '.join(k for k, ok in r['checks'].items() if not ok)
        cells = [s['id'], s['category'], s['text'], json.dumps(expectation, ensure_ascii=False),
                 json.dumps(metadata, ensure_ascii=False), outcome]
        lines.append('| ' + ' | '.join(c.replace('|', '\\|').replace('\n', ' ') for c in cells) + ' |')
    (HERE / 'NLP_AUDIT_SCENARIOS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'protected_hashes'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    run()
