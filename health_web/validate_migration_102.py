"""Reproducible tests, real HTTP checks and read-only artifact integrity audit."""
import hashlib
import http.cookiejar
import io
import json
from pathlib import Path
import threading
import unittest
import urllib.request
from werkzeug.serving import make_server, WSGIRequestHandler
try:
    from .app import create_app
    from .model_102 import load_bundle
except ImportError:
    from app import create_app
    from model_102 import load_bundle

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
REPORTS=HERE/'migration_reports'


class QuietHandler(WSGIRequestHandler):
    def log_request(self,*args,**kwargs):pass


def http_checks():
    server=make_server('127.0.0.1',0,create_app(),request_handler=QuietHandler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    records=[]
    try:
        scenarios={
            'symptoms_and_tri_state':['Başım ağrıyor ve midem bulanıyor.','Evet','Hayır','Emin değilim'],
            'stop_and_emergency':['Başım ağrıyor.','Bitir','Göğsümde keskin bir ağrı var ve nefesim daralıyor.'],
            'medicine_context':['Midem bulanıyor başım dönüyor.','Arveles içsem işe yarar mı?','Panik atak için?'],
            'sources':['Migren nedir?'],
            'question_limit':['Başım ağrıyor ve midem bulanıyor.']+['Emin değilim']*7,
            'ambiguous_feature':['Karnım ağrıyor.','Alt karnım ağrıyor.'],
        }
        for scenario,inputs in scenarios.items():
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            with opener.open(base+'/') as response:
                assert response.status==200 and 'MediSense' in response.read().decode('utf-8')
            with opener.open(base+'/api/bootstrap') as response:bootstrap=json.load(response)
            assert bootstrap['disease_profile_count']==102
            turns=[]
            for text in inputs:
                request=urllib.request.Request(base+'/api/chat',data=json.dumps({'message':text}).encode(),
                    headers={'Content-Type':'application/json','X-CSRF-Token':bootstrap['csrf_token']})
                with opener.open(request) as response:data=json.load(response)
                assert len(data['message']['candidates'])<=3
                assert len(data['message']['questions'])<=1
                turns.append({'input':text,'message':data['message'],'chat':{
                    key:data['chat'][key] for key in ('observations','followup_count','assessment_finished')}})
            if scenario=='symptoms_and_tri_state':
                assert len(turns[0]['message']['candidates'])==3
                facts=turns[-1]['chat']['observations']
                assert {'var','yok','bilmiyorum'}<={i['value'] for i in facts}
            elif scenario=='stop_and_emergency':
                assert turns[-1]['message']['status']=='emergency'
                assert not turns[-1]['message']['candidates']
                assert '112' in turns[-1]['message']['text']
            elif scenario=='medicine_context':
                assert turns[-1]['message']['status']=='drug_for_condition'
                assert 'Arveles' in turns[-1]['message']['text']
                assert not turns[-1]['message']['candidates']
            elif scenario=='sources':assert turns[-1]['message']['sources']
            elif scenario=='question_limit':
                assert turns[-1]['chat']['followup_count']==5
                assert not turns[-1]['message']['questions']
            elif scenario=='ambiguous_feature':
                assert not turns[0]['message']['candidates']
                # Newly reviewed digestive/urinary records can support localized pain.
                assert turns[1]['message']['status'] in ('need_more_information','possible_conditions')
                assert all(c['sources'] and c['matched_symptoms'] for c in turns[1]['message']['candidates'])
            records.append({'scenario':scenario,'turns':turns})
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close()
    (REPORTS/'http_checks_102.json').write_text(json.dumps(
        {'transport':'real_local_http','synthetic_examples':True,'scenarios':records},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'scenarios':len(records),'user_turns':sum(len(r['turns']) for r in records)}


def integrity_checks():
    before=json.loads((REPORTS/'before_manifest.json').read_text(encoding='utf-8-sig'))
    try:
        from .asset_integrity import reviewed_assets
    except ImportError:
        from asset_integrity import reviewed_assets
    reviewed=reviewed_assets()
    assert set(reviewed)=={'health_web/static/app.js','health_web/static/style.css'}
    # Explicitly authorized medicine-data expansion; old model/NHS baselines stay
    # unchanged. Tests separately compare all original 28 medicine records.
    medicine_changes=json.loads((REPORTS/'medicine_data_changes.json').read_text(encoding='utf-8'))
    assert set(medicine_changes)=={'health_web/data/medicines.csv','health_web/drug_knowledge.json'}
    reviewed.update(medicine_changes)
    archived=json.loads((REPORTS/'archive_200_manifest.json').read_text(encoding='utf-8-sig'))
    moved={entry['original']:entry['archived'] for entry in archived}
    checked={}
    def check(original,destination,expected):
        update=reviewed.get(original.replace('\\','/'))
        if update:
            assert expected['sha256']==update['before_sha256'],original
            expected=update
        path=(ROOT/destination).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Integrity path outside workspace')
        with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        assert digest==expected['sha256'] and path.stat().st_size==expected['bytes'],original
        if original!=destination:assert not (ROOT/original).exists(),original
        checked[original]={'current_path':destination,'sha256':digest,'bytes':path.stat().st_size}
    for original,entry in before.items():check(original,moved.get(original,original),entry)
    for entry in archived:
        if entry['original'] not in checked:check(entry['original'],entry['archived'],entry)
    (REPORTS/'after_manifest.json').write_text(json.dumps(checked,indent=2),encoding='utf-8')
    return {'protected_files':len(before),'archived_files':len(archived),'total_verified_files':len(checked),
            'all_hashes_match':True,'reviewed_ui_changes':[p for p in reviewed if p not in medicine_changes],
            'reviewed_medicine_changes':list(medicine_changes),
            'unchanged_from_original':len(checked)-len(reviewed)}


def main():
    REPORTS.mkdir(exist_ok=True)
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_*.py')
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    (REPORTS/'test_results_102.txt').write_text(stream.getvalue(),encoding='utf-8')
    print(f'Unit tests: {result.testsRun}; failures: {len(result.failures)}; errors: {len(result.errors)}',flush=True)
    if not result.wasSuccessful():raise SystemExit(1)
    http=http_checks()
    print('Real HTTP:',http,flush=True)
    integrity=integrity_checks()
    print('Artifact integrity:',integrity,flush=True)
    model,meta,_=load_bundle()
    summary={'unit_tests':result.testsRun,'failures':0,'errors':0,'http':http,'integrity':integrity,
        'model':type(model).__name__,'classes':len(model.classes_),'features':len(meta['feature_names']),
        'cache':load_bundle.cache_info()._asdict(),'training_performed':False}
    (REPORTS/'validation_102.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
