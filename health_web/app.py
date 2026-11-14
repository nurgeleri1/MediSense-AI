"""MediSense AI: Flask chat with cached 102-class Logistic Regression inference."""
from pathlib import Path
from functools import lru_cache
import importlib.util
import json
import secrets
import threading
import time
from copy import deepcopy
from flask import Flask, jsonify, render_template, request, session

try:
    from .assessment_policy import cautious_result
    from .model_102 import suggest as suggest_102
    from .mapping_102 import FEATURES
    from .labels import LABELS, AMBIGUOUS, category
    from .conversation import new_conversation, snapshot, respond
except ImportError:
    from assessment_policy import cautious_result
    from model_102 import suggest as suggest_102
    from mapping_102 import FEATURES
    from labels import LABELS, AMBIGUOUS, category
    from conversation import new_conversation, snapshot, respond

ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def existing_assistant():
    path = ROOT / 'prototype_ml/assistant.py'
    spec = importlib.util.spec_from_file_location('_medisense_existing_assistant', path)
    module = importlib.util.module_from_spec(spec)
    # Execute read-only source without writing __pycache__ inside prototype_ml/.
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


@lru_cache(maxsize=1)
def catalog():
    tokens = set(LABELS) | set(FEATURES) | existing_assistant().EMERGENCY
    missing = tokens - set(LABELS)
    if missing:
        raise RuntimeError('Türkçe sözlük eksik: '+', '.join(sorted(missing)))
    return [{'id':s, 'label':LABELS[s],
             'category': 'Acil bulgular' if s in existing_assistant().EMERGENCY else category(s)}
            for s in sorted(tokens) if s not in AMBIGUOUS]


def create_app(suggester=None, store=None):
    """store: optional db.ChatStore. None (default, used by tests) keeps chats in memory only."""
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=24*1024,
                      SESSION_COOKIE_NAME='medisense_session', SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Strict', SESSION_TTL=3600)
    app.json.ensure_ascii = False
    states, guard = {}, threading.RLock()
    app.extensions['medisense_states'] = states

    def state():
        now = time.monotonic()
        with guard:
            for key in [k for k,v in states.items() if now-v['updated'] > app.config['SESSION_TTL']]:
                del states[key]
            sid = session.get('sid')
            if sid not in states:
                sid = secrets.token_urlsafe(24)
                session['sid'] = sid
                states[sid] = {'csrf':secrets.token_urlsafe(24), 'selected':[], 'answers':{},
                               'asked':set(), 'updated':now, 'result':None,'chat':new_conversation()}
            states[sid]['updated'] = now
            return states[sid]

    def public_state(current):
        return {'selected':current['selected'], 'answers':current['answers'],
                'result':current['result'],'chat':snapshot(current['chat'])}

    @app.after_request
    def headers(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'self'"
        return response

    @app.before_request
    def protect():
        if request.path.startswith('/api/') and request.method in ('POST','DELETE'):
            origin = request.headers.get('Origin')
            if origin and origin.rstrip('/') != request.host_url.rstrip('/'):
                return jsonify(error='İstek kaynağı doğrulanamadı.'),403
            if not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),state()['csrf']):
                return jsonify(error='Oturum süresi dolmuş olabilir. Sayfayı yenileyin.'),403

    @app.get('/')
    def home():
        return render_template('index.html')

    @app.get('/api/bootstrap')
    def bootstrap():
        try:
            items = catalog()
        except (OSError, ValueError, RuntimeError):
            app.logger.exception('Catalog initialization failed')
            return jsonify(error='Belirti sözlüğü yüklenemedi. Model dosyalarının konumunu kontrol edin.'),503
        current = state()
        return jsonify(symptoms=items, csrf_token=current['csrf'], state=public_state(current),
                       model='logistic_regression', prototype=True, disease_profile_count=102,
                       model_backend='models_102',model_feature_count=263,max_followup_questions=5)

    @app.post('/api/chat')
    def chat():
        body=request.get_json(silent=True)
        if not isinstance(body,dict) or not isinstance(body.get('message'),str):
            return jsonify(error='Lütfen bir mesaj yazın.'),400
        text=body['message'].strip()
        if not text or len(text)>2000:
            return jsonify(error='Mesajınız 1–2000 karakter arasında olmalı.'),400
        try:
            with guard:
                current=state()
                updated=deepcopy(current['chat'])
                start=len(updated['messages'])
                message=respond(updated,text,suggester or suggest_102,existing_assistant().EMERGENCY)
                current['chat']=updated
                state_view=snapshot(updated)
                if store is not None:
                    # Chat history is optional; a database failure never breaks the chat.
                    try:
                        current.setdefault('db_id',store.new_session_id())
                        store.save_turn(current['db_id'],updated,state_view,start)
                    except Exception:
                        app.logger.exception('Chat history could not be saved')
                return jsonify(message=message,chat=state_view)
        except (OSError,ValueError,RuntimeError):
            app.logger.exception('Chat evaluation failed')
            return jsonify(error='Mesajınız değerlendirilemedi; önceki sohbet korunuyor. Tekrar deneyebilirsiniz. Acil durumda 112’yi arayın.'),503

    @app.post('/api/evaluate')
    def evaluate():
        body = request.get_json(silent=True)
        if not isinstance(body,dict):
            return jsonify(error='Geçerli bir JSON nesnesi gönderin.'),400
        selected, answers = body.get('selected',state()['selected']), body.get('answers',{})
        if not isinstance(selected,list) or len(selected)>240 or any(not isinstance(s,str) for s in selected):
            return jsonify(error='Belirtiler geçerli bir liste olmalı.'),400
        if not isinstance(answers,dict) or len(answers)>240 or any(
            not isinstance(k,str) or v not in ('var','yok','bilmiyorum') for k,v in answers.items()):
            return jsonify(error='Yanıtlar var, yok veya bilmiyorum olmalı.'),400
        try:
            allowed = {s['id'] for s in catalog()}
            if set(selected)-allowed:
                return jsonify(error='Sözlükte bulunmayan belirti seçildi.'),400
            with guard:
                current = state()
                if set(answers)-current['asked']:
                    return jsonify(error='Yalnızca size sorulan soruları yanıtlayabilirsiniz.'),400
                saved = dict(current['answers'])
                for removed in set(current['selected'])-set(selected)-set(answers):
                    saved.pop(removed,None)
                saved.update(answers)
                # An explicitly updated follow-up answer wins over an old selected chip.
                chosen = set(selected)
                for token,value in answers.items():
                    if value != 'var':
                        chosen.discard(token)
                for token in chosen:
                    if token in saved:
                        saved[token] = 'var'
                positive = chosen | {k for k,v in saved.items() if v=='var'}
                negative = {k for k,v in saved.items() if v=='yok'}
                uncertain = {k for k,v in saved.items() if v=='bilmiyorum'}
                function = suggester or suggest_102
                result = function(sorted(positive), negative=sorted(negative), uncertain=sorted(uncertain),
                                  model_name='logistic_regression')
                result = cautious_result(result,positive)
                status = result.get('status','error')
                pending, unresolved, guidance = [], [], []
                for question in result.get('questions',[]):
                    token = question.get('symptom')
                    if not token:
                        guidance.append('Başka yakınmalarınız varsa aramadan ekleyebilirsiniz. Başlangıç, süre ve şiddet bilgileri bu model tarafından değerlendirilmez.')
                        continue
                    if token in AMBIGUOUS or token not in LABELS:
                        guidance.append('Kaynakta anlamı net olmayan bir soru gösterilmedi. Ek belirtilerinizi aramadan seçebilirsiniz.')
                        continue
                    if token in saved or token in chosen:
                        if status=='safety_clarification' and saved.get(token)=='bilmiyorum':
                            unresolved.append(token)
                        continue
                    if result.get('backend')=='models_102' and status!='safety_clarification' and (
                            len(pending)>=1 or len(current['asked']-set(existing_assistant().EMERGENCY))>=5):
                        continue
                    current['asked'].add(token)
                    pending.append({'id':token, 'symptom':token,
                        'text':question['text'] if status=='safety_clarification' else LABELS[token]+' var mı?'+(' '+question['reason'] if question.get('reason') else ''),
                        'reason':question.get('reason'),
                        'related_conditions':question.get('related_conditions',[]),
                        'label':LABELS[token], 'answers':['var','yok','bilmiyorum']})
                candidates = []
                if status=='possible_conditions':
                    for candidate in result.get('candidates',[])[:3]:
                        matched = candidate.get('matched_symptoms',[])
                        name = candidate.get('display_name',candidate['disease'])
                        labels = [LABELS.get(s,'Kaynakta tanımlı belirti') for s in matched]
                        candidates.append({'disease':candidate['disease'], 'display_name':name,
                            'matched_symptoms':[{'id':s,'label':label} for s,label in zip(matched,labels)],
                            'explanation':f'Bildirilen {", ".join(labels).lower()} belirtileri model girdilerinde yer alıyor. Bu aday kesin tanı veya klinik olasılık değildir.',
                            'compatibility_status':candidate.get('compatibility') if isinstance(candidate.get('compatibility'),str) else None,
                            'sources':candidate.get('sources',[]),
                            'explicit_conflicts':[LABELS.get(s,s) for s in candidate.get('explicit_conflicts',[])]})
                public = {'status':status, 'candidates':candidates, 'questions':pending,
                    'clinical_probability':False,'unanswered_are_absent':False,
                    'message':result.get('message','Değerlendirme tamamlanamadı.'),
                    'guidance':list(dict.fromkeys(guidance)),
                    'safety_pending':status=='safety_clarification',
                    'safety_unresolved':[{'id':s,'label':LABELS[s]} for s in unresolved],
                    'complete':status=='possible_conditions' and not pending,
                    'answers':[{'id':k,'label':LABELS.get(k,k),'value':v} for k,v in saved.items()]}
                if unresolved:
                    public['guidance'].append('Bilmiyorum dediğiniz güvenlik bulguları netleşmediği için değerlendirme tamamlanmadı. Yanıt geçmişinden düzeltme yapabilir veya sağlık değerlendirmesi alabilirsiniz. Ciddi ya da ani bulgular varsa 112’yi arayın.')
                current.update(selected=sorted(chosen), answers=saved, result=public)
                return jsonify(**public,state=public_state(current))
        except (OSError,ValueError,RuntimeError):
            app.logger.exception('Evaluation failed')
            return jsonify(error='Değerlendirme şu anda kullanılamıyor. Lütfen tekrar deneyin. Acil bir durumda 112’yi arayın.'),503

    @app.delete('/api/session')
    def reset():
        with guard:
            previous=states.pop(session.get('sid'),None)
            session.clear()
        if store is not None and previous and previous.get('db_id'):
            try:
                store.end_session(previous['db_id'])
            except Exception:
                app.logger.exception('Chat history session could not be closed')
        return jsonify(message='Seçimleriniz ve yanıtlarınız temizlendi.')

    @app.errorhandler(413)
    def too_large(error):
        return jsonify(error='İstek boyutu çok büyük.'),413

    return app


if __name__=='__main__':
    # Only the directly started app uses PostgreSQL (DATABASE_URL from .env).
    try:
        from .db import store_from_env
    except ImportError:
        from db import store_from_env
    import logging
    logging.basicConfig(level=logging.INFO)
    create_app(store=store_from_env()).run(host='127.0.0.1',port=5000,debug=False)
