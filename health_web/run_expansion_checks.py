"""Persist a full regression run after each approved research batch."""
import io
import json
from pathlib import Path
import sys
import unittest
from datetime import datetime,timezone
try:
    from .condition_catalog import catalog
except ImportError:
    from condition_catalog import catalog

HERE=Path(__file__).resolve().parent
def main():
    stage=sys.argv[1] if len(sys.argv)>1 else 'latest'
    if not stage.replace('_','').isalnum():raise ValueError('Invalid stage name')
    target=HERE/'migration_reports/expansion_102';target.mkdir(exist_ok=True)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.discover(str(HERE),pattern='test_*.py'))
    (target/(stage+'_tests.txt')).write_text(stream.getvalue(),encoding='utf-8')
    records=catalog()['conditions']
    verified=[r['disease'] for r in records if r.get('verification_status')=='verified']
    data=dict(stage=stage,at=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,
              failures=len(result.failures),errors=len(result.errors),verified=len(verified),
              incomplete=102-len(verified),verified_conditions=verified)
    (target/(stage+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in data.items() if k!='verified_conditions'}))
    if not result.wasSuccessful():
        for _,failure in result.failures+result.errors:print(failure)
        raise SystemExit(1)

if __name__=='__main__':main()
