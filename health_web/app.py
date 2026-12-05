"""MediSense AI: Flask chat with cached 102-class Logistic Regression inference."""
from pathlib import Path
from functools import lru_cache
import hashlib
import importlib.util
import json
import re
import secrets
import threading
import time
import os
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from flask import Flask, g, jsonify, redirect, render_template, request, session
from flask.sessions import SecureCookieSessionInterface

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

DB_UNAVAILABLE = 'Veritabanına şu anda ulaşılamıyor. Lütfen biraz sonra tekrar deneyin.'
# Connection-level PostgreSQL errors are retried on the next chat turn; other
# save errors stop being retried after this many consecutive failures.
MAX_UNEXPECTED_SAVE_FAILURES = 3
try:
    import psycopg2 as _psycopg2
    TRANSIENT_DB_ERRORS = (_psycopg2.OperationalError, _psycopg2.InterfaceError)
except ImportError:  # psycopg2 is only needed when a real database is used
    TRANSIENT_DB_ERRORS = ()
LOGIN_REQUIRED = 'Bu işlem için giriş yapmanız gerekiyor.'
TITLE_MAX = 100  # user-chosen chat title length (PATCH /api/history/<id>)
# Logout is public so it never needs the database: CSRF is still required, and it
# only clears the in-memory state and the session cookie.
PUBLIC_PATHS = {'/login', '/register', '/forgot-password',
                '/api/auth/login', '/api/auth/register', '/api/auth/logout'}


class DatabaseUnavailable(Exception):
    """The account database could not be reached; never a reason to skip login."""


def _tuplify(value):
    return tuple(_tuplify(v) for v in value) if isinstance(value, list) else value


def _secret_key():
    try:
        from .db import load_env
    except ImportError:
        from db import load_env
    load_env()
    key = os.environ.get('SECRET_KEY', '')
    if len(key) < 32:
        raise RuntimeError('SECRET_KEY .env içinde tanımlı değil veya çok kısa; giriş sistemi başlatılamaz.')
    return key

ROOT = Path(__file__).resolve().parent.parent
# Long-lived random browser id for chat history (PostgreSQL). Only its SHA-256 is stored.
OWNER_COOKIE = 'medisense_owner'
OWNER_COOKIE_AGE = 30*24*3600
OWNER_TOKEN = re.compile(r'^[A-Za-z0-9_-]{43}$')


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


def create_app(suggester=None, store=None, auth=False, secret_key=None):
    """Create the Flask app.

    auth=True (the real application, see __main__): every page and API needs a
    logged-in account; a missing or failing database returns a safe error and
    never disables login. auth=False is the explicit in-memory test/embedded
    configuration: no accounts, no login, chats kept in memory (store optional).
    """
    app = Flask(__name__)
    if auth:
        secret_key = secret_key or _secret_key()
    app.config.update(SECRET_KEY=secret_key or secrets.token_hex(32), MAX_CONTENT_LENGTH=24*1024,
                      SESSION_COOKIE_NAME='medisense_session', SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Strict', SESSION_TTL=3600,
                      SESSION_COOKIE_SECURE=os.environ.get('MEDISENSE_SECURE_COOKIES')=='1',
                      # Upper bound for the signed cookie; each login's own lifetime (12 hours,
                      # or 30 days with "Beni hatırla") is enforced by the session interface
                      # below and by current_user().
                      PERMANENT_SESSION_LIFETIME=timedelta(days=30), MEDISENSE_AUTH=bool(auth),
                      # Send the session cookie only when it changes. Refreshing it on every
                      # response (static files, favicon) races with /api/bootstrap and can
                      # overwrite the new session id/CSRF binding with an older cookie.
                      SESSION_REFRESH_EACH_REQUEST=False)
    app.json.ensure_ascii = False
    states, guard = {}, threading.RLock()
    app.extensions['medisense_states'] = states
    try:
        from .auth import (LoginThrottle, LOGIN_FAILED, TOO_MANY, hash_password, verify_password,
                           validate_login, validate_registration, session_lifetime, session_expired,
                           SHOW_UNFINISHED_AUTH_FEATURES, CONSENT_VERSION)
        from .db import DuplicateEmail, NotOwner
    except ImportError:
        from auth import (LoginThrottle, LOGIN_FAILED, TOO_MANY, hash_password, verify_password,
                          validate_login, validate_registration, session_lifetime, session_expired,
                          SHOW_UNFINISHED_AUTH_FEATURES, CONSENT_VERSION)
        from db import DuplicateEmail, NotOwner

    class LoginLifetimeSessions(SecureCookieSessionInterface):
        """Cookie expiry follows the login's own lifetime instead of one app-wide value."""
        def get_expiration_time(self, app, session):
            if not session.permanent:
                return None
            return datetime.now(timezone.utc) + session_lifetime(session.get('remember'))

    app.session_interface = LoginLifetimeSessions()
    throttle = LoginThrottle()
    app.extensions['medisense_throttle'] = throttle

    def state():
        now = time.monotonic()
        with guard:
            for key in [k for k,v in states.items() if now-v['updated'] > app.config['SESSION_TTL']]:
                del states[key]
            sid = session.get('sid')
            # In-memory chat state is bound to the logged-in account (None without auth).
            if sid in states and states[sid].get('uid') != session.get('uid'):
                del states[sid]
            if sid not in states:
                sid = secrets.token_urlsafe(24)
                session['sid'] = sid
                states[sid] = {'csrf':secrets.token_urlsafe(24), 'selected':[], 'answers':{},
                               'asked':set(), 'updated':now, 'result':None,'chat':new_conversation(),
                               'uid':session.get('uid')}
            states[sid]['updated'] = now
            return states[sid]

    def current_user():
        """Logged-in account or None. Raises DatabaseUnavailable instead of guessing."""
        if not auth:
            return None
        if 'user' in g:
            return g.user
        uid = session.get('uid')
        if not uid:
            g.user = None
            return None
        # A login older than its lifetime (12 hours, 30 days with "Beni hatırla") ends here,
        # even if the browser still sends the cookie.
        if session_expired(session.get('login_at'), session.get('remember')):
            session.clear()
            g.user = None
            return None
        if store is None:
            raise DatabaseUnavailable()
        try:
            user = store.get_user(uid)
        except Exception:
            app.logger.exception('User lookup failed')
            raise DatabaseUnavailable() from None
        if user is None:
            session.clear()
        g.user = user
        return user

    def start_login(user, remember=False):
        """New session for this account (no fixation); old in-memory state is dropped.
        remember=True ("Beni hatırla") keeps the login for 30 days instead of 12 hours."""
        with guard:
            states.pop(session.get('sid'), None)
            session.clear()
            session.permanent = True
            session['uid'] = user['id']
            session['login_at'] = int(time.time())
            session['remember'] = bool(remember)
            g.user = user
            return state()

    def restore_chat(user_id, session_id):
        """Rebuild a resumable conversation of this account from PostgreSQL, or None."""
        saved = store.get_user_session(user_id, session_id, with_state=True)
        if not saved or not isinstance(saved.get('state'), dict):
            return None
        if saved['positions'] != list(range(1, len(saved['messages'])+1)):
            return None  # incomplete history: view only, never resume with a gap
        chat = new_conversation()
        welcome = chat['messages'][0]
        chat.update({k:v for k,v in saved['state'].items() if k != 'messages'})
        for key in ('last_signature','definition_prompt_for'):
            chat[key] = _tuplify(chat.get(key))
        chat['messages'] = [welcome]+saved['messages']
        return chat

    def ensure_restored(current):
        """After the 1-hour in-memory expiry, continue the account's active chat from the database."""
        if not auth or store is None or current.get('db_id'):
            return
        active = session.get('active_chat')
        if not active or any(m.get('role')=='user' for m in current['chat']['messages']):
            return
        try:
            chat = restore_chat(g.user['id'], active)
        except Exception:
            app.logger.exception('Active chat could not be restored')
            return
        if chat is None:
            session.pop('active_chat', None)
            return
        current.update(chat=chat, db_id=active, selected=[], answers={}, asked=set(), result=None)
        mark_saved(current, active, chat)

    # ---------- Chat persistence (auth mode) ----------
    # current['db_saved']: first message position NOT yet committed to PostgreSQL
    # (position 0, the welcome message, is never stored). It only moves forward
    # after save_turn() returned, i.e. after its transaction committed.
    def mark_saved(current, db_id, chat):
        """The whole conversation up to now is known to be in the database."""
        current['db_id'] = db_id
        current['db_saved'] = len(chat['messages'])
        current.pop('db_blocked', None)
        current.pop('db_failures', None)

    def forget_saved(current):
        for key in ('db_id', 'db_saved', 'db_blocked', 'db_failures'):
            current.pop(key, None)

    def stored_conflict(user_id, db_id, chat, start):
        """Reason string if rows at positions >= start differ from this conversation, else None.

        save_turn() skips existing positions (ON CONFLICT DO NOTHING); this check makes
        sure such a skipped row is the same message and not a silently lost one."""
        saved = store.get_user_session(user_id, db_id, with_state=True)
        if saved is None:
            # No row for this account. Before the first commit that is normal; after
            # it, the chat was deleted (e.g. in another tab) and must not be revived.
            return 'deleted' if start > 1 else None
        local = chat['messages']
        for position, stored in zip(saved['positions'], saved['messages']):
            if position < start:
                continue
            mine = local[position] if position < len(local) else None
            if mine is None or any(stored.get(k) != mine.get(k) for k in ('role', 'text', 'status')):
                return 'diverged'
        return None

    def persist_chat(current, chat, state_view):
        """Save unsaved messages for the logged-in account. Returns True only after a commit.

        - Transient connection errors: saved=False, retried on the next turn.
        - NotOwner: the other account's row is never touched; one retry with a new id.
        - Deleted/diverged rows or repeated unexpected errors: saving stops for this chat.
        """
        if current.get('db_blocked'):
            return False
        user_id = g.user['id']
        for attempt in range(2):
            db_id = current.setdefault('db_id', store.new_session_id())
            start = current.get('db_saved', 1)
            try:
                problem = stored_conflict(user_id, db_id, chat, start)
                if problem:
                    current['db_blocked'] = problem
                    app.logger.error('Chat %s not saved: stored history %s; saving stopped for this chat',
                                     db_id, problem)
                    return False
                store.save_turn(db_id, chat, state_view, start, user_id=user_id)
            except NotOwner:
                # save_turn rolled back without changing the other account's row.
                app.logger.warning('Chat id %s belongs to another account; %s', db_id,
                                   'retrying once with a new id' if not attempt else 'not saved')
                if attempt:
                    return False
                forget_saved(current)
                current['db_id'] = store.new_session_id()
                current['db_saved'] = 1
                continue
            except TRANSIENT_DB_ERRORS:
                app.logger.warning('Chat history temporarily not saved (database unavailable); will retry',
                                   exc_info=True)
                return False
            except Exception:
                failures = current.get('db_failures', 0)+1
                current['db_failures'] = failures
                app.logger.exception('Unexpected error while saving chat %s (attempt %s of %s)',
                                     db_id, failures, MAX_UNEXPECTED_SAVE_FAILURES)
                if failures >= MAX_UNEXPECTED_SAVE_FAILURES:
                    current['db_blocked'] = 'unexpected'
                    app.logger.error('Saving stopped for chat %s after repeated unexpected errors', db_id)
                return False
            mark_saved(current, db_id, chat)
            session['active_chat'] = db_id
            return True
        return False

    def public_state(current):
        return {'selected':current['selected'], 'answers':current['answers'],
                'result':current['result'],'chat':snapshot(current['chat'])}

    def history_owner():
        """SHA-256 of this browser's history cookie; a new cookie is issued if missing or malformed."""
        if 'history_owner' not in g:
            token = request.cookies.get(OWNER_COOKIE,'')
            if not OWNER_TOKEN.match(token):
                token = secrets.token_urlsafe(32)
                g.new_owner_token = token
            g.history_owner = hashlib.sha256(token.encode('ascii')).hexdigest()
        return g.history_owner

    @app.after_request
    def headers(response):
        if store is not None and not auth:
            if request.path == '/api/bootstrap':
                history_owner()
            token = g.get('new_owner_token') or (request.cookies.get(OWNER_COOKIE) if request.path == '/api/bootstrap' else None)
            if token and OWNER_TOKEN.match(token):
                # Sliding 30-day lifetime, same as the database retention period.
                response.set_cookie(OWNER_COOKIE, token, max_age=OWNER_COOKIE_AGE, httponly=True,
                                    samesite='Strict', path='/')
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'self'"
        return response

    # Order matters: Flask runs before_request functions in registration order.
    # require_login() runs first, so a logged-out user gets 401 (the frontend then
    # opens the login page) instead of a CSRF error; protect() then checks CSRF for
    # every POST/PUT/PATCH/DELETE, including the public login, register and logout endpoints.
    @app.before_request
    def require_login():
        """Every page and API except login/register needs an account (auth mode only)."""
        if not auth or request.path.startswith('/static/') or request.path in PUBLIC_PATHS:
            return None
        api = request.path.startswith('/api/')
        try:
            user = current_user()
        except DatabaseUnavailable:
            if api:
                return jsonify(error=DB_UNAVAILABLE),503
            return render_template('auth.html', mode='login', csrf_token=state()['csrf'],
                                   notice=DB_UNAVAILABLE),503
        if user is None:
            if api:
                return jsonify(error=LOGIN_REQUIRED, login_required=True),401
            return redirect('/login')
        return None

    @app.before_request
    def protect():
        if request.path.startswith('/api/') and request.method in ('POST','PUT','PATCH','DELETE'):
            origin = request.headers.get('Origin')
            if origin and origin.rstrip('/') != request.host_url.rstrip('/'):
                return jsonify(error='İstek kaynağı doğrulanamadı.'),403
            if not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),state()['csrf']):
                # code lets the frontend fetch a fresh token instead of guessing from the text.
                return jsonify(error='Oturum süresi dolmuş olabilir. Sayfayı yenileyin.', code='csrf'),403

    @app.get('/')
    def home():
        return render_template('index.html')

    if auth:
        def auth_page(mode):
            try:
                if current_user():
                    return redirect('/')
            except DatabaseUnavailable:
                return render_template('auth.html', mode=mode, csrf_token=state()['csrf'],
                                       notice=DB_UNAVAILABLE, show_unfinished=SHOW_UNFINISHED_AUTH_FEATURES,
                                       consent_version=CONSENT_VERSION),503
            return render_template('auth.html', mode=mode, csrf_token=state()['csrf'],
                                   notice=None if store is not None else DB_UNAVAILABLE,
                                   show_unfinished=SHOW_UNFINISHED_AUTH_FEATURES,
                                   consent_version=CONSENT_VERSION)

        @app.get('/login')
        def login_page():
            return auth_page('login')

        @app.get('/register')
        def register_page():
            return auth_page('register')

        # Placeholder page only: no reset API exists yet (see TODO in static/auth.js).
        @app.get('/forgot-password')
        def forgot_password_page():
            return auth_page('forgot')

        @app.post('/api/auth/register')
        def register():
            clean, problem = validate_registration(request.get_json(silent=True))
            if problem:
                return jsonify(**problem),400
            if store is None:
                return jsonify(error=DB_UNAVAILABLE),503
            try:
                user = store.create_user(clean['name'], clean['email'], hash_password(clean['password']),
                                         consent_version=clean['consent_version'])
            except DuplicateEmail:
                return jsonify(field='email', error='Bu e-posta adresiyle kayıtlı bir hesap var. Giriş yapabilirsiniz.'),409
            except Exception:
                app.logger.exception('Registration failed')
                return jsonify(error=DB_UNAVAILABLE),503
            current = start_login(user)
            return jsonify(user=user, csrf_token=current['csrf']),201

        @app.post('/api/auth/login')
        def login():
            clean, problem = validate_login(request.get_json(silent=True))
            if problem:
                return jsonify(**problem),400
            ip = request.remote_addr or 'unknown'
            if throttle.blocked(ip, clean['email']):
                return jsonify(error=TOO_MANY),429
            if store is None:
                return jsonify(error=DB_UNAVAILABLE),503
            try:
                user, stored_hash = store.get_user_by_email(clean['email'])
            except Exception:
                app.logger.exception('Login lookup failed')
                return jsonify(error=DB_UNAVAILABLE),503
            ok, new_hash = verify_password(stored_hash, clean['password'])
            if not ok or user is None:
                throttle.failed(ip, clean['email'])
                return jsonify(error=LOGIN_FAILED),401
            throttle.succeeded(ip, clean['email'])
            try:
                store.record_login(user['id'], new_hash)
            except Exception:
                app.logger.exception('Login time could not be recorded')
            current = start_login(user, remember=clean['remember'])
            return jsonify(user=user, csrf_token=current['csrf'])

        @app.post('/api/auth/logout')
        def logout():
            with guard:
                previous = states.pop(session.get('sid'), None)
                session.clear()
            if store is not None and previous and previous.get('db_id'):
                try:
                    store.end_session(previous['db_id'])
                except Exception:
                    app.logger.exception('Chat session could not be closed at logout')
            return jsonify(message='Çıkış yapıldı.')

        @app.get('/api/auth/me')
        def me():
            return jsonify(user=g.user)

    @app.get('/api/bootstrap')
    def bootstrap():
        try:
            items = catalog()
        except (OSError, ValueError, RuntimeError):
            app.logger.exception('Catalog initialization failed')
            return jsonify(error='Belirti sözlüğü yüklenemedi. Model dosyalarının konumunu kontrol edin.'),503
        with guard:
            current = state()
            ensure_restored(current)
            extra = {'user':g.user} if auth else {}
            return jsonify(symptoms=items, csrf_token=current['csrf'], state=public_state(current),
                           model='logistic_regression', prototype=True, disease_profile_count=102,
                           model_backend='models_102',model_feature_count=263,max_followup_questions=5,
                           **extra)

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
                ensure_restored(current)
                updated=deepcopy(current['chat'])
                start=len(updated['messages'])
                message=respond(updated,text,suggester or suggest_102,existing_assistant().EMERGENCY)
                current['chat']=updated
                state_view=snapshot(updated)
                if store is not None and auth:
                    # Saved only under the logged-in account; a failed save never breaks the chat.
                    saved=persist_chat(current,updated,state_view)
                    return jsonify(message=message,chat=state_view,saved=saved)
                if store is not None:
                    # Legacy browser-owned history (test/embedded configuration only).
                    try:
                        current.setdefault('db_id',store.new_session_id())
                        current.setdefault('db_owner',history_owner())
                        store.save_turn(current['db_id'],updated,state_view,start,owner=current['db_owner'])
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
            uid=session.get('uid')
            login_at,remember=session.get('login_at'),session.get('remember')
            session.clear()
            if auth and uid:
                # New chat only: the account stays logged in with its original lifetime.
                session.permanent=True
                session['uid']=uid
                session['login_at']=login_at
                session['remember']=bool(remember)
        if store is not None and previous and previous.get('db_id'):
            try:
                store.end_session(previous['db_id'])
            except Exception:
                app.logger.exception('Chat history session could not be closed')
        return jsonify(message='Seçimleriniz ve yanıtlarınız temizlendi.')

    def current_db_id():
        with guard:
            current = states.get(session.get('sid'))
            return current.get('db_id') if current else None

    def history_id(value):
        try:
            return str(uuid.UUID(value))
        except ValueError:
            return None

    @app.get('/api/history')
    def history_list():
        """Saved conversations of this account (auth) or this browser (legacy) only."""
        if store is None and auth:
            return jsonify(error=DB_UNAVAILABLE),503
        if store is None:
            return jsonify(enabled=False, sessions=[], current_id=None)
        try:
            sessions = (store.list_user_sessions(g.user['id']) if auth else
                        store.list_sessions(history_owner()))
        except Exception:
            app.logger.exception('Chat history could not be listed')
            return jsonify(error='Geçmiş sohbetler şu anda yüklenemedi.'),503
        return jsonify(enabled=True, sessions=sessions, current_id=current_db_id())

    @app.get('/api/history/<session_id>')
    def history_detail(session_id):
        if store is None:
            return (jsonify(error=DB_UNAVAILABLE),503) if auth else (jsonify(error='Sohbet geçmişi etkin değil.'),404)
        session_id = history_id(session_id)
        if not session_id:
            return jsonify(error='Sohbet bulunamadı.'),404
        try:
            saved = (store.get_user_session(g.user['id'], session_id, with_state=True) if auth else
                     store.get_session(history_owner(), session_id))
        except Exception:
            app.logger.exception('Chat history could not be read')
            return jsonify(error='Sohbet şu anda yüklenemedi.'),503
        if saved is None:
            # Missing and not-owned look the same: another account's chat is never revealed.
            return jsonify(error='Sohbet bulunamadı.'),404
        if auth:
            # Conversation state stays on the server; only whether it can be resumed is exposed.
            saved['resumable'] = (isinstance(saved.pop('state', None), dict) and
                                  saved.pop('positions', None) == list(range(1, len(saved['messages'])+1)))
            saved.pop('positions', None)
        return jsonify(session=saved)

    if auth:
        @app.delete('/api/history/<session_id>')
        def history_delete(session_id):
            """Delete one of the account's chats and its messages (one transaction, cascade)."""
            if store is None:
                return jsonify(error=DB_UNAVAILABLE),503
            session_id = history_id(session_id)
            if not session_id:
                return jsonify(error='Sohbet bulunamadı.'),404
            try:
                deleted = store.delete_user_session(g.user['id'], session_id)
            except Exception:
                app.logger.exception('Chat history could not be deleted')
                return jsonify(error='Sohbet şu anda silinemedi. Lütfen tekrar deneyin.'),503
            if not deleted:
                return jsonify(error='Sohbet bulunamadı.'),404
            with guard:
                current = state()
                active_reset = current.get('db_id') == session_id
                if active_reset:
                    # The open chat was deleted: continue with an empty conversation.
                    current.update(chat=new_conversation(), selected=[], answers={}, asked=set(), result=None)
                    forget_saved(current)
                if session.get('active_chat') == session_id:
                    session.pop('active_chat', None)
                return jsonify(deleted=True, active_reset=active_reset, state=public_state(current))

        @app.patch('/api/history/<session_id>')
        def history_rename(session_id):
            """Rename one of the account's chats; only the title changes."""
            body = request.get_json(silent=True)
            if not isinstance(body, dict) or 'title' not in body:
                return jsonify(field='title', error='Geçerli bir JSON nesnesi ve "title" alanı gönderin.'),400
            if not isinstance(body['title'], str):
                return jsonify(field='title', error='Sohbet başlığı metin olmalı.'),400
            title = body['title'].strip()
            if not 1 <= len(title) <= TITLE_MAX:
                return jsonify(field='title', error=f'Sohbet başlığı 1–{TITLE_MAX} karakter arasında olmalı.'),400
            if store is None:
                return jsonify(error=DB_UNAVAILABLE),503
            session_id = history_id(session_id)
            if not session_id:
                return jsonify(error='Sohbet bulunamadı.'),404
            try:
                renamed = store.rename_user_session(g.user['id'], session_id, title)
            except Exception:
                app.logger.exception('Chat history could not be renamed')
                return jsonify(error='Sohbet adı şu anda değiştirilemedi. Lütfen tekrar deneyin.'),503
            if renamed is None:
                # Missing and not-owned look the same, as for GET and DELETE.
                return jsonify(error='Sohbet bulunamadı.'),404
            return jsonify(session=renamed)

        @app.post('/api/history/<session_id>/resume')
        def history_resume(session_id):
            """Continue an own saved chat with its restored conversation context."""
            if store is None:
                return jsonify(error=DB_UNAVAILABLE),503
            session_id = history_id(session_id)
            if not session_id:
                return jsonify(error='Sohbet bulunamadı.'),404
            try:
                chat = restore_chat(g.user['id'], session_id)
                exists = chat is not None or store.get_user_session(g.user['id'], session_id) is not None
            except Exception:
                app.logger.exception('Chat could not be resumed')
                return jsonify(error='Sohbet şu anda yüklenemedi.'),503
            if not exists:
                return jsonify(error='Sohbet bulunamadı.'),404
            if chat is None:
                return jsonify(error='Bu sohbet devam ettirilemiyor; yalnızca görüntülenebilir.'),409
            with guard:
                current = state()
                current.update(chat=chat, selected=[], answers={}, asked=set(), result=None)
                # Everything restored came from the database: nothing is pending.
                mark_saved(current, session_id, chat)
                session['active_chat'] = session_id
                return jsonify(state=public_state(current))

    @app.errorhandler(413)
    def too_large(error):
        return jsonify(error='İstek boyutu çok büyük.'),413

    # /api/* always answers JSON; pages keep Flask's default HTML error pages.
    def api_request():
        return request.path.startswith('/api/')

    @app.errorhandler(404)
    def not_found(error):
        if not api_request():
            return error.get_response()
        return jsonify(error='İstenen işlem bulunamadı.'),404

    @app.errorhandler(405)
    def method_not_allowed(error):
        if not api_request():
            return error.get_response()
        response = jsonify(error='Bu işlem bu adreste desteklenmiyor.')
        response.status_code = 405
        if getattr(error, 'valid_methods', None):
            response.headers['Allow'] = ', '.join(error.valid_methods)
        return response

    @app.errorhandler(500)
    def server_error(error):
        # Flask has already logged the original exception; no details are returned.
        if not api_request():
            return error.get_response()
        return jsonify(error='Beklenmeyen bir sunucu hatası oluştu. Lütfen tekrar deneyin. '
                             'Acil durumda 112’yi arayın.'),500

    return app


if __name__=='__main__':
    # The real application always requires login. If PostgreSQL is unavailable,
    # store is None and pages/APIs return a safe 503 instead of skipping login.
    try:
        from .db import store_from_env
    except ImportError:
        from db import store_from_env
    import logging
    logging.basicConfig(level=logging.INFO)
    create_app(store=store_from_env(), auth=True).run(host='127.0.0.1',port=5000,debug=False)
