"""Launch a real local HTTP server, replay synthetic chats, then stop it."""
import hashlib
import http.cookiejar
import json
from pathlib import Path
import threading
import urllib.request
from werkzeug.serving import make_server, WSGIRequestHandler
try:
    from .app import create_app, ROOT
except ImportError:
    from app import create_app, ROOT


class QuietHandler(WSGIRequestHandler):
    def log_request(self,*args,**kwargs):
        pass


def main():
    hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in ('prototype_ml','data') for p in (ROOT/d).rglob('*') if p.is_file()}
    server=make_server('127.0.0.1',0,create_app(),request_handler=QuietHandler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    scenarios={
        'multiturn_and_correction':['Üç gündür başım ağrıyor, öksürüyorum ve halsizim.',
            'Ateşim yok.','Bilmiyorum.','Başka ne olabilir?','Yanlış söyledim, baş ağrım yok.'],
        'safety_first':['Göğsüm ağrıyor.','Bilmiyorum.','Yok.','Yok.','Nefes alamıyorum.'],
        'ambiguous_feature_recovery':['Karnım ağrıyor.','Alt karnım ağrıyor.'],
        'unknown_expression':['İçimde garip bir pırpır var.','Çarpıntım var ve titriyorum. Ateşim yok.'],
        'sourced_care_and_definition':['Üç gündür başım ağrıyor, öksürüyorum ve halsizim.',
            'Ne yapmalıyım?','Grip nedir?','Peki başka ne olabilir?'],
        'swallowing_safety':['Boğazım ağrıyor ve yutkunmakta zorlanıyorum.','Bilmiyorum.','Yutkunamıyorum.'],
    }
    records=[]
    try:
        for name,messages in scenarios.items():
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            with opener.open(base+'/') as response:
                assert response.status==200 and 'MediSense' in response.read().decode('utf-8')
            with opener.open(base+'/api/bootstrap') as response:
                csrf=json.load(response)['csrf_token']
            turns=[]
            for text in messages:
                request=urllib.request.Request(base+'/api/chat',data=json.dumps({'message':text}).encode(),
                    headers={'Content-Type':'application/json','X-CSRF-Token':csrf})
                with opener.open(request) as response:
                    data=json.load(response)
                assert len(data['message']['candidates'])<=3
                assert len(data['message']['questions'])<=1
                turns.append({'user':text,'assistant':data['message'],'observations':data['chat']['observations']})
            if name=='safety_first':
                assert turns[-1]['assistant']['status']=='emergency'
                assert '112' in turns[-1]['assistant']['text']
                assert not turns[-1]['assistant']['candidates']
            if name=='ambiguous_feature_recovery':
                assert turns[0]['assistant']['status']=='need_more_information'
                assert not turns[0]['assistant']['candidates']
                assert turns[1]['assistant']['status'] in ('need_more_information','possible_conditions')
                assert all(c['sources'] and c['matched_symptoms'] for c in turns[1]['assistant']['candidates'])
            if name=='sourced_care_and_definition':
                assert 'Neler yapabilirsiniz?' in turns[1]['assistant']['text']
                assert not turns[1]['assistant']['candidates']
                assert turns[1]['assistant']['sources']
                assert 'viral bir enfeksiyondur' in turns[2]['assistant']['text']
                assert 0<len(turns[3]['assistant']['candidates'])<=3
            if name=='swallowing_safety':
                assert turns[0]['assistant']['status']=='safety_clarification'
                assert turns[1]['assistant']['questions']==[]
                assert turns[-1]['assistant']['status']=='emergency'
                assert 'Neler yapabilirsiniz?' not in turns[-1]['assistant']['text']
            records.append({'scenario':name,'synthetic_example':True,'turns':turns})
    finally:
        server.shutdown(); thread.join(timeout=5); server.server_close()
    after={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in ('prototype_ml','data') for p in (ROOT/d).rglob('*') if p.is_file()}
    assert hashes==after
    (Path(__file__).parent/'example_conversations.json').write_text(
        json.dumps({'transport':'real_local_http','protected_files_unchanged':True,'scenarios':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: real local HTTP; {len(records)} conversations, {sum(len(r["turns"]) for r in records)} user turns; model files unchanged; server stopped.')


if __name__=='__main__': main()
