"""Check explicitly reviewed presentation changes without replacing old baselines."""
import json
from pathlib import Path

def reviewed_assets():
    root=Path(__file__).resolve().parent/'migration_reports'
    original=json.loads((root/'eye_ui_changes.json').read_text(encoding='utf-8'))
    update=json.loads((root/'recommendation_ui_changes.json').read_text(encoding='utf-8'))
    assert set(original)=={'health_web/static/app.js','health_web/static/style.css'}
    assert set(update)=={'health_web/static/app.js'}
    for name,entry in update.items():
        assert entry['previous_sha256']==original[name]['sha256']
        original[name]=dict(entry,before_sha256=original[name]['before_sha256'])
    followup=json.loads((root/'followup_ui_changes.json').read_text(encoding='utf-8'))
    assert set(followup)=={'health_web/static/app.js'}
    for name,entry in followup.items():
        assert entry['previous_sha256']==original[name]['sha256']
        original[name]=dict(entry,before_sha256=original[name]['before_sha256'])
    final=json.loads((root/'final_ui_changes.json').read_text(encoding='utf-8'))
    assert set(final)=={'health_web/static/app.js'}
    for name,entry in final.items():
        assert entry['previous_sha256']==original[name]['sha256']
        original[name]=dict(entry,before_sha256=original[name]['before_sha256'])
    return original
