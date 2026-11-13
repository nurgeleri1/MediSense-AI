"""Reviewed expansion metadata; no network, models or training at runtime."""
from functools import lru_cache
import json
from pathlib import Path

@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('conditions_102.json').read_text(encoding='utf-8'))

def entries():return {r['disease']:r for r in catalog()['conditions']}

def description(disease):
    item=entries().get(disease,{})
    if item.get('verification_status')!='verified':return None,[]
    return item.get('description'),item.get('references',[])
