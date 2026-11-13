"""Compare unchanged regression tests against the saved and edited modules."""
import importlib
import json
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
BACKUP = ROOT / 'backups' / 'followup_20261031_004640'
NAMES = ('response_presentation', 'final_assessment', 'conversation')
modules = {name: importlib.import_module('health_web.' + name) for name in NAMES}
current = {name: (ROOT / 'health_web' / (name + '.py')).read_text(encoding='utf-8') for name in NAMES}


def run(label, sources):
    for name in NAMES:
        exec(compile(sources[name], str(ROOT / 'health_web' / (name + '.py')), 'exec'), modules[name].__dict__)
    if 'health_web.app' in sys.modules:
        importlib.reload(sys.modules['health_web.app'])
    for name in list(sys.modules):
        if name.startswith('test_') or name.startswith('health_web.test_'):
            del sys.modules[name]
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'health_web'), pattern='test_*.py')
    with (ROOT / (label + '_regressions.txt')).open('w', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    return dict(count=result.testsRun, failures={t.id(): detail for t, detail in result.failures},
                errors={t.id(): detail for t, detail in result.errors})


before = run('before', {n: (BACKUP / (n + '.py')).read_text(encoding='utf-8') for n in NAMES})
after = run('after', current)
summary = dict(before=before, after=after,
               new_failures=sorted((after['failures'].keys() | after['errors'].keys()) -
                                   (before['failures'].keys() | before['errors'].keys())),
               resolved=sorted((before['failures'].keys() | before['errors'].keys()) -
                               (after['failures'].keys() | after['errors'].keys())))
(ROOT / 'regression_comparison.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in summary.items() if k not in ('before', 'after')}, ensure_ascii=False))
for label, result in [('before', before), ('after', after)]:
    print(label, result['count'], 'failures', len(result['failures']), 'errors', len(result['errors']))
