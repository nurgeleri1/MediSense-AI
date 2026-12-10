"""Real HTTP and installed Chromium browser checks of followup/session state."""
from contextlib import contextmanager
import hashlib
import html
import http.cookiejar
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import unittest
import urllib.request
from flask import request, session, render_template, Response
from werkzeug.serving import make_server, WSGIRequestHandler
try:
    from .app import create_app
    from .turkish_nlp import extract
    from .health_scope import route
    from .conversation import new_conversation
except ImportError:
    from app import create_app
    from turkish_nlp import extract
    from health_scope import route
    from conversation import new_conversation

HERE=Path(__file__).resolve().parent
FIRST='Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.'
TARGET='evet kaslarımda ağrı var'
BROWSERS=[Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe',
          Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe']
BROWSER=next((str(p) for p in BROWSERS if p.is_file()),None)

class Quiet(WSGIRequestHandler):
    def log_request(self,*args,**kwargs):pass

@contextmanager
def server(browser=False):
    app=create_app();events=[]
    @app.after_request
    def capture(response):
        if request.path=='/api/chat':
            sid=session.get('sid','')
            events.append(dict(status=response.status_code,session_hash=hashlib.sha256(sid.encode()).hexdigest(),
                               csrf_present=bool(request.headers.get('X-CSRF-Token'))))
        return response
    if browser:
        @app.get('/_followup_probe')
        def probe_page():
            page=render_template('index.html')
            return page.replace('</body>','<script defer src="/_followup_probe.js"></script></body>')
        @app.get('/_followup_probe.js')
        def probe_script():
            script='''
(async()=>{
 const pause=()=>new Promise(r=>setTimeout(r,50));
 async function until(check){for(let i=0;i<500;i++){if(check())return;await pause()}throw Error('UI timeout')}
 const check=(value,label)=>{if(!value)throw Error(label)};
 try {
  await until(()=>state.ready&&!state.busy);
  const turns=[];
  for(const text of INPUTS){
   const before=document.querySelectorAll('.message.user').length;
   const input=document.querySelector('#message-input');input.value=text;
   input.dispatchEvent(new Event('input',{bubbles:true}));
   document.querySelector('#chat-form').requestSubmit();
   await until(()=>!state.busy&&document.querySelectorAll('.message.user').length===before+1);
   const data=await api('/api/bootstrap');turns.push(data.state.chat);
  }
  const facts=Object.fromEntries(turns[1].observations.map(o=>[o.id,o.value]));
  check(facts.muscle_pain==='var','muscle pain not stored');
  check(['sore_throat','fever','fatigue'].every(k=>facts[k]==='var'),'old symptoms lost');
  check(turns[1].active_question!=='muscle_pain','question not advanced');
  check(turns[1].messages.at(-1).status==='possible_conditions','wrong routing');
  check(turns[1].messages.at(-1).recommendations.care.length>0,'advice absent');
  const factText=document.querySelector('#facts').textContent;
  check(factText.includes('Kas ağrısı'),'sidebar not updated');
  const answer=turns[1].messages.at(-1).text;
  check(!answer.includes('Bu bir sağlık konusu.'),'general health fallback');
  const proof=document.createElement('pre');proof.id='followup-proof';
  proof.textContent=JSON.stringify({passed:true,turns:turns.map(c=>({observations:c.observations,active_question:c.active_question,status:c.status}))});
  document.body.append(proof);
 } catch(error){const proof=document.createElement('pre');proof.id='followup-proof';proof.textContent=JSON.stringify({passed:false,error:String(error)});document.body.append(proof)}
})();
'''.replace('INPUTS',json.dumps([FIRST,TARGET,'Hayır'],ensure_ascii=True))
            return Response(script,mimetype='application/javascript')
    web=make_server('127.0.0.1',0,app,threaded=True,request_handler=Quiet)
    thread=threading.Thread(target=web.serve_forever,daemon=True);thread.start()
    try:yield f'http://127.0.0.1:{web.server_port}',events
    finally:web.shutdown();thread.join(timeout=5);web.server_close()


class FollowupTransportTests(unittest.TestCase):
    def test_explicit_locative_forms_and_combined_answer(self):
        for text,expected in [
          (TARGET,{'muscle_pain':'var'}),
          ('Hayır kaslarımda ağrı yok',{'muscle_pain':'yok'}),
          ('Kaslarımda ağrı var mı emin değilim',{'muscle_pain':'bilmiyorum'}),
          ('Kaslarım ağrıyor ve başım da dönüyor',{'muscle_pain':'var','dizziness':'var'}),
          ('Boğazımda da ağrı var',{'sore_throat':'var'}),
          ('Kulağımda ağrı hissetmiyorum',{'ear_pain':'yok'})]:
            with self.subTest(text=text):self.assertEqual(extract(text,'muscle_pain')['facts'],expected)

    def test_unparsed_followup_is_clarified_without_inventing_fact(self):
        chat=new_conversation();chat['pending']='muscle_pain'
        parsed=extract('Evet tarif edemiyorum','muscle_pain')
        self.assertEqual(parsed['facts'],{})
        self.assertEqual(route('Evet tarif edemiyorum',parsed,chat)[0],'followup_clarification')
        question='Evet, migren nedir?'
        self.assertEqual(route(question,extract(question,'muscle_pain'),chat)[0],'information')

    def test_real_http_three_turns_same_cookie_for_all_answer_types(self):
        cases=[('Evet','var'),('Hayır','yok'),('Emin değilim','bilmiyorum'),
               ('Evet, kaslarım ağrıyor','var'),('Hayır, kas ağrım yok','yok'),
               ('Kaslarım ağrıyor ve başım da dönüyor','var'),(TARGET,'var')]
        proofs=[]
        with server() as (base,events):
            for answer,value in cases:
                start=len(events)
                jar=http.cookiejar.CookieJar();client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
                with client.open(base+'/api/bootstrap') as response:csrf=json.load(response)['csrf_token']
                def send(text):
                    req=urllib.request.Request(base+'/api/chat',data=json.dumps({'message':text}).encode(),
                        headers={'Content-Type':'application/json','X-CSRF-Token':csrf})
                    with client.open(req) as response:return json.load(response)
                send(FIRST)
                first=send('Hayır')  # grouped fever red-flag question first (step C)
                second=send(answer);third=send('Hayır')
                self.assertEqual(first['chat']['active_question'],'muscle_pain')
                for result in (second,third):
                    facts={f['id']:f['value'] for f in result['chat']['observations']}
                    self.assertEqual(facts['muscle_pain'],value)
                    self.assertTrue(all(facts[k]=='var' for k in ('sore_throat','fever','fatigue')))
                    self.assertEqual(result['message']['status'],'possible_conditions')
                # Care advice belongs to the evaluated answer. A "Hayır" after the assessment
                # completed (no open question) is a closing reply, never a clarification request.
                self.assertTrue(second['message']['recommendations']['care'])
                self.assertNotIn('ilişkilendireceğimi anlayamadım',third['message']['text'])
                if second['chat']['active_question'] is None:
                    self.assertIn('Değerlendirme tamamlandı',third['message']['text'])
                else:
                    self.assertTrue(third['message']['recommendations']['care'])
                self.assertNotEqual(second['chat']['active_question'],'muscle_pain')
                self.assertEqual(len({e['session_hash'] for e in events[start:]}),1)
                self.assertEqual(len(events[start:]),4)  # + the fever red-flag answer (step C)
                self.assertTrue(all(e['csrf_present'] and e['status']==200 for e in events[start:]))
                proofs.append(dict(answer=answer,events=events[start:],observations=second['chat']['observations']))
        # Proof is written to the system temp folder; the tracked report in the repo is not changed.
        (Path(tempfile.gettempdir())/'medisense_followup_real_http.json').write_text(
            json.dumps(proofs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    @unittest.skipUnless(BROWSER,'No installed Chromium browser')
    def test_real_browser_form_fetch_render_and_cookie_session(self):
        with server(browser=True) as (base,events):
            with tempfile.TemporaryDirectory(prefix='medisense-browser-',ignore_cleanup_errors=True) as profile:
                self.assertTrue(Path(profile).resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()))
                result=subprocess.run([BROWSER,'--headless=new','--disable-gpu','--no-first-run',
                    '--no-default-browser-check','--disable-extensions','--disable-background-networking',
                    '--user-data-dir='+profile,'--dump-dom','--virtual-time-budget=30000',base+'/_followup_probe'],
                    capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=55,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            match=re.search(r'<pre id="followup-proof">(.*?)</pre>',result.stdout,re.S)
            self.assertIsNotNone(match,'Browser probe missing: '+result.stderr[-1200:])
            proof=json.loads(html.unescape(match.group(1)))
            self.assertTrue(proof['passed'],proof)
            self.assertEqual(len(events),3)
            self.assertEqual(len({e['session_hash'] for e in events}),1)
            self.assertTrue(all(e['csrf_present'] and e['status']==200 for e in events))
            proof['events']=events;proof['browser']=Path(BROWSER).name
            (HERE/'migration_reports/followup_browser.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':unittest.main()
