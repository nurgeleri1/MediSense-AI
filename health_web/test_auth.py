"""Accounts, login-protected pages/APIs, per-user history, deletion and resume (no real database)."""
import re
import time
import unittest
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from unittest.mock import patch
import psycopg2
from health_web.app import create_app
from health_web.auth import LoginThrottle, CONSENT_VERSION, REMEMBER_EMAIL_COOKIE
from health_web.db import ADMIN_LIST_LIMIT, DuplicateEmail, LastAdmin, NotOwner, _json_safe
from health_web.model_102 import suggest

SECRET = 'test-secret-key-0123456789-abcdefghijklmnop'
PASSWORD = 'GuvenliSifre42'


def stub_engine(*args, **kwargs):
    return {'status': 'insufficient_data', 'candidates': [], 'questions': [], 'message': 'test'}


class FakeStore:
    """In-memory stand-in mirroring the SQL rules of db.ChatStore."""

    def __init__(self):
        self.users, self.sessions, self.down = {}, {}, False

    def _check(self):
        if self.down:
            raise RuntimeError('database down')

    def create_user(self, name, email, password_hash, consent_version=None):
        self._check()
        if any(u['email'].lower() == email.lower() for u in self.users.values()):
            raise DuplicateEmail(email)
        user_id = str(uuid.uuid4())
        # Mirrors db.ChatStore: consent time is the server's now() when a version is given.
        # Mirrors the column defaults: role 'user', is_active TRUE; created_at = now().
        self.users[user_id] = dict(id=user_id, name=name, email=email, password_hash=password_hash,
                                   consent_version=consent_version, role='user', is_active=True,
                                   created_at=datetime.now(timezone.utc),
                                   consent_at=datetime.now(timezone.utc) if consent_version else None)
        return self._public(self.users[user_id])

    @staticmethod
    def _public(u):
        return dict(id=u['id'], name=u['name'], email=u['email'], role=u['role'], is_active=u['is_active'])

    def get_user_by_email(self, email):
        self._check()
        for u in self.users.values():
            if u['email'].lower() == email.lower():
                return self._public(u), u['password_hash']
        return None, None

    def get_user(self, user_id):
        self._check()
        u = self.users.get(user_id)
        return self._public(u) if u else None

    # ---------- administration: mirrors db.ChatStore (counts and account fields only) ----------
    def _guard_last_admin(self, user_id):
        admins = [u['id'] for u in self.users.values() if u['role'] == 'admin' and u['is_active']]
        if admins == [user_id]:
            raise LastAdmin(user_id)

    @staticmethod
    def _admin_row(u):
        return dict(id=u['id'], email=u['email'], role=u['role'], is_active=u['is_active'],
                    created_at=u['created_at'].isoformat())

    def admin_stats(self):
        self._check()
        return dict(total_users=len(self.users), active_users=sum(u['is_active'] for u in self.users.values()),
                    total_chats=len(self.sessions))

    def admin_list_users(self, limit=ADMIN_LIST_LIMIT):
        self._check()
        rows = sorted(self.users.values(), key=lambda u: (u['created_at'], u['id']), reverse=True)
        return [self._admin_row(u) for u in rows[:limit]]

    def set_user_active(self, user_id, active):
        self._check()
        if not active:
            self._guard_last_admin(user_id)
        u = self.users.get(user_id)
        if u is None:
            return None
        u['is_active'] = bool(active)
        return self._admin_row(u)

    def make_admin(self, email):
        self._check()
        u = next((u for u in self.users.values() if u['email'].lower() == email.lower()), None)
        if u is None:
            return 'missing'
        if not u['is_active']:
            return 'inactive'
        if u['role'] == 'admin':
            return 'already'
        u['role'] = 'admin'
        return 'ok'

    def record_login(self, user_id, new_hash=None):
        if new_hash:
            self.users[user_id]['password_hash'] = new_hash

    def new_session_id(self):
        return str(uuid.uuid4())

    def save_turn(self, session_id, chat, snapshot, start, owner=None, user_id=None):
        self._check()
        row = self.sessions.get(session_id)
        if row and row['user_id'] != user_id:
            raise NotOwner(session_id)
        if not row:
            row = self.sessions[session_id] = dict(user_id=user_id, owner_hash=owner, messages={})
        # Mirrors COALESCE(chat_sessions.title, EXCLUDED.title): an existing title is kept.
        row.update(state=_json_safe({k: v for k, v in chat.items() if k != 'messages'}),
                   title=row.get('title') or next((m['text'] for m in chat['messages'] if m['role'] == 'user'), None),
                   status=snapshot.get('status'), assessment_complete=bool(snapshot.get('assessment_complete')),
                   observations=snapshot.get('observations', []))
        for position in range(start, len(chat['messages'])):
            row['messages'].setdefault(position, _json_safe(chat['messages'][position]))

    def end_session(self, session_id):
        pass

    def list_user_sessions(self, user_id):
        self._check()
        return [dict(id=k, title=v['title'] or 'Adsız sohbet', status=v['status'],
                     assessment_complete=v['assessment_complete'], updated_at='2026-11-14T18:00:00+03:00')
                for k, v in self.sessions.items() if user_id and v['user_id'] == user_id]

    def get_user_session(self, user_id, session_id, with_state=False):
        self._check()
        row = self.sessions.get(session_id)
        if not row or not user_id or row['user_id'] != user_id:
            return None
        positions = sorted(row['messages'])
        result = dict(id=session_id, title=row['title'], status=row['status'],
                      assessment_complete=row['assessment_complete'], observations=row['observations'],
                      messages=[dict(row['messages'][p]) for p in positions])
        if with_state:
            result.update(state=row['state'], positions=positions)
        return result

    def delete_user_session(self, user_id, session_id):
        self._check()
        row = self.sessions.get(session_id)
        if not row or not user_id or row['user_id'] != user_id:
            return False
        del self.sessions[session_id]  # messages are part of the row: cascade
        return True

    def rename_user_session(self, user_id, session_id, title):
        self._check()
        row = self.sessions.get(session_id)
        if not row or not user_id or row['user_id'] != user_id:
            return None
        row['title'] = title
        return dict(id=session_id, title=title, status=row['status'],
                    assessment_complete=row['assessment_complete'], updated_at='2026-11-14T18:00:00+03:00')


def csrf_from_page(response):
    return re.search(r'name="csrf-token" content="([^"]+)"', response.text).group(1)


class Client:
    def __init__(self, app):
        self.http = app.test_client()
        self.csrf = None

    def page_csrf(self, path='/login'):
        self.csrf = csrf_from_page(self.http.get(path))
        return self.csrf

    def post(self, path, body=None):
        return self.http.post(path, json=body or {}, headers={'X-CSRF-Token': self.csrf or ''})

    def delete(self, path):
        return self.http.delete(path, headers={'X-CSRF-Token': self.csrf or ''})

    def patch(self, path, body=None):
        return self.http.patch(path, json=body, headers={'X-CSRF-Token': self.csrf or ''})

    def register(self, name='Ayşe Yılmaz', email='ayse@example.com', password=PASSWORD, confirm=None,
                 consent=True, consent_version=CONSENT_VERSION):
        self.page_csrf('/register')
        body = dict(name=name, email=email, password=password,
                    password_confirm=password if confirm is None else confirm)
        if consent is not None:
            body.update(consent=consent, consent_version=consent_version)
        response = self.post('/api/auth/register', body)
        if response.status_code == 201:
            self.csrf = response.get_json()['csrf_token']
        return response

    def login(self, email='ayse@example.com', password=PASSWORD, remember=None):
        self.page_csrf('/login')
        body = dict(email=email, password=password)
        if remember is not None:
            body['remember'] = remember
        response = self.post('/api/auth/login', body)
        if response.status_code == 200:
            self.csrf = response.get_json()['csrf_token']
        return response

    def bootstrap(self):
        response = self.http.get('/api/bootstrap')
        if response.status_code == 200:
            self.csrf = response.get_json()['csrf_token']
        return response

    def chat(self, text):
        return self.post('/api/chat', dict(message=text))


class AuthTestCase(unittest.TestCase):
    engine = staticmethod(stub_engine)

    def setUp(self):
        self.store = FakeStore()
        self.app = create_app(self.engine, store=self.store, auth=True, secret_key=SECRET)

    def client(self):
        return Client(self.app)


class LegacyConfigurationTests(unittest.TestCase):
    def test_explicit_test_configuration_keeps_old_behaviour(self):
        client = create_app(stub_engine).test_client()
        self.assertEqual(client.get('/').status_code, 200)
        self.assertEqual(client.get('/api/bootstrap').status_code, 200)
        self.assertEqual(client.get('/login').status_code, 404)


class LoginRequiredTests(AuthTestCase):
    def test_pages_and_apis_require_login(self):
        http = self.app.test_client()
        response = http.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/login'))
        for path in ('/api/bootstrap', '/api/history', '/api/auth/me'):
            response = http.get(path)
            self.assertEqual(response.status_code, 401, path)
            self.assertTrue(response.get_json()['login_required'])
        with http.get('/static/style.css') as asset:
            self.assertEqual(asset.status_code, 200)
        page = http.get('/login')
        self.assertEqual(page.status_code, 200)
        self.assertIn('name="csrf-token"', page.text)
        self.assertIn("script-src 'self'", page.headers['Content-Security-Policy'])

    def test_csrf_is_required_for_login_and_register(self):
        http = self.app.test_client()
        http.get('/login')
        self.assertEqual(http.post('/api/auth/login', json=dict(email='a@b.co', password='x')).status_code, 403)
        self.assertEqual(http.post('/api/auth/register', json={}).status_code, 403)

    def test_unauthenticated_post_and_delete_get_401_before_csrf(self):
        http = self.app.test_client()
        http.get('/login')  # a session exists, but no account and no CSRF header
        chat_id = str(uuid.uuid4())
        for response in (http.post('/api/chat', json={'message': 'Başım ağrıyor'}),
                         http.delete(f'/api/history/{chat_id}')):
            self.assertEqual(response.status_code, 401)
            self.assertTrue(response.is_json)
            self.assertIs(response.get_json()['login_required'], True)
            self.assertNotIn('code', response.get_json())
        self.assertEqual(self.store.sessions, {})

    def test_logged_in_wrong_csrf_gets_403_with_code(self):
        client = self.client()
        client.register()
        client.bootstrap()
        client.csrf = 'wrong-token'
        response = client.chat('Başım ağrıyor')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['code'], 'csrf')
        self.assertNotIn('login_required', response.get_json())
        self.assertEqual(self.store.sessions, {})  # the message was not processed or saved
        # The account is still logged in; a fresh token works again.
        client.bootstrap()
        self.assertEqual(client.chat('Başım ağrıyor').status_code, 200)

    def test_database_unavailable_never_disables_login(self):
        app = create_app(stub_engine, store=None, auth=True, secret_key=SECRET)
        http = app.test_client()
        self.assertEqual(http.get('/').status_code, 302)
        self.assertEqual(http.get('/api/bootstrap').status_code, 401)
        page = http.get('/login')
        self.assertIn('Veritabanına şu anda ulaşılamıyor', page.text)
        client = Client(app)
        self.assertEqual(client.login().status_code, 503)
        # A logged-in session whose database goes down gets 503, not access.
        client = self.client()
        client.register()
        self.store.down = True
        self.assertEqual(client.http.get('/api/bootstrap').status_code, 503)
        self.assertEqual(client.http.get('/').status_code, 503)


class LogoutWithoutDatabaseTests(AuthTestCase):
    def test_logout_works_while_database_is_down(self):
        client = self.client()
        client.register()
        client.bootstrap()
        self.store.down = True
        response = client.post('/api/auth/logout')
        self.assertEqual(response.status_code, 200)
        cookie = response.headers.get('Set-Cookie', '')
        self.assertIn('medisense_session=', cookie)
        self.assertIn('Expires=Thu, 01 Jan 1970', cookie)
        # The account is no longer in the session: login page, no database lookup.
        self.assertEqual(client.http.get('/').status_code, 302)
        self.assertEqual(client.http.get('/api/bootstrap').status_code, 401)

    def test_logout_still_requires_csrf(self):
        client = self.client()
        client.register()
        client.csrf = 'wrong'
        self.assertEqual(client.post('/api/auth/logout').status_code, 403)
        client.bootstrap()
        self.assertEqual(client.http.get('/api/auth/me').status_code, 200)


class ApiErrorFormatTests(AuthTestCase):
    def setUp(self):
        super().setUp()

        def boom():
            raise RuntimeError('test failure')

        self.app.add_url_rule('/api/test-boom', 'api_test_boom', boom)
        self.app.add_url_rule('/test-boom', 'page_test_boom', boom)
        self.user = self.client()
        self.user.register()
        self.user.bootstrap()

    def test_api_errors_are_json(self):
        missing = self.user.http.get('/api/does-not-exist')
        self.assertEqual(missing.status_code, 404)
        self.assertTrue(missing.is_json)
        self.assertTrue(missing.get_json()['error'])
        wrong_method = self.user.http.get('/api/chat')
        self.assertEqual(wrong_method.status_code, 405)
        self.assertTrue(wrong_method.is_json)
        self.assertIn('POST', wrong_method.headers['Allow'])
        failure = self.user.http.get('/api/test-boom')
        self.assertEqual(failure.status_code, 500)
        self.assertTrue(failure.is_json)
        self.assertNotIn('test failure', failure.get_data(as_text=True))

    def test_pages_keep_html_errors(self):
        for path, code in (('/does-not-exist', 404), ('/test-boom', 500)):
            with self.subTest(path=path):
                response = self.user.http.get(path)
                self.assertEqual(response.status_code, code)
                self.assertIn('text/html', response.headers['Content-Type'])

    def test_unauthenticated_api_error_is_still_login_required(self):
        response = self.app.test_client().get('/api/does-not-exist')
        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.get_json()['login_required'])


class RegistrationTests(AuthTestCase):
    def test_validation_errors_name_the_field(self):
        cases = [
            (dict(name=''), 'name'), (dict(email='gecersiz'), 'email'),
            (dict(password='kisa1', confirm='kisa1'), 'password'),
            (dict(password='sadeceharfler', confirm='sadeceharfler'), 'password'),
            (dict(confirm='FarkliSifre99'), 'password_confirm'),
        ]
        for kwargs, field in cases:
            with self.subTest(field=field, kwargs=kwargs):
                response = self.client().register(**kwargs)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['field'], field)
                self.assertTrue(response.get_json()['error'])
        self.assertEqual(self.store.users, {})

    def test_password_is_stored_only_as_argon2id_hash(self):
        client = self.client()
        response = client.register(email='  Ayse@Example.COM ')
        self.assertEqual(response.status_code, 201)
        stored = next(iter(self.store.users.values()))
        self.assertEqual(stored['email'], 'ayse@example.com')
        self.assertTrue(stored['password_hash'].startswith('$argon2id$'))
        self.assertNotIn(PASSWORD, stored['password_hash'])
        self.assertNotIn('password', response.get_json()['user'])
        self.assertEqual(client.http.get('/').status_code, 200)
        self.assertEqual(client.http.get('/api/auth/me').get_json()['user']['email'], 'ayse@example.com')

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.client().register()
        response = self.client().register(email='AYSE@example.com')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()['field'], 'email')
        self.assertEqual(len(self.store.users), 1)


class LoginTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.client().register()

    def test_wrong_password_and_unknown_email_look_the_same(self):
        wrong = self.client().login(password='YanlisSifre11')
        unknown = self.client().login(email='yok@example.com')
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(wrong.get_json(), unknown.get_json())

    def test_login_rotates_session_and_logout_ends_it(self):
        client = self.client()
        client.page_csrf('/login')
        before = client.csrf
        self.assertEqual(client.login().status_code, 200)
        self.assertNotEqual(client.csrf, before)
        self.assertEqual(client.http.get('/').status_code, 200)
        self.assertEqual(client.post('/api/auth/logout').status_code, 200)
        self.assertEqual(client.http.get('/').status_code, 302)
        self.assertEqual(client.http.get('/api/bootstrap').status_code, 401)

    def test_repeated_failures_are_throttled(self):
        client = self.client()
        for _ in range(5):
            self.assertEqual(client.login(password='YanlisSifre11').status_code, 401)
        self.assertEqual(client.login().status_code, 429)

    def test_new_chat_keeps_the_account_logged_in(self):
        client = self.client()
        client.login()
        client.bootstrap()
        self.assertEqual(client.delete('/api/session').status_code, 200)
        self.assertEqual(client.http.get('/api/auth/me').status_code, 200)

    def test_throttle_window_expires(self):
        now = [0]
        throttle = LoginThrottle(per_account=2, clock=lambda: now[0])
        throttle.failed('ip', 'a@b.co'); throttle.failed('ip', 'a@b.co')
        self.assertTrue(throttle.blocked('ip', 'a@b.co'))
        now[0] = 16 * 60
        self.assertFalse(throttle.blocked('ip', 'a@b.co'))


class HistoryIsolationTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.ayse = self.client()
        self.ayse.register()
        self.ayse.bootstrap()
        self.assertEqual(self.ayse.chat('Başım ağrıyor').status_code, 200)
        self.chat_id = self.ayse.http.get('/api/history').get_json()['current_id']
        self.mehmet = self.client()
        self.mehmet.register(name='Mehmet', email='mehmet@example.com')
        self.mehmet.bootstrap()
        # A pre-account conversation: no owner, never shown to anyone.
        self.legacy_id = str(uuid.uuid4())
        self.store.sessions[self.legacy_id] = dict(user_id=None, owner_hash='abc', state={}, title='Eski',
                                                   status='x', assessment_complete=False, observations=[],
                                                   messages={1: dict(role='user', text='eski mesaj')})

    def test_each_user_sees_only_own_chats(self):
        mine = self.ayse.http.get('/api/history').get_json()['sessions']
        self.assertEqual([s['id'] for s in mine], [self.chat_id])
        self.assertEqual(self.mehmet.http.get('/api/history').get_json()['sessions'], [])
        self.assertEqual(self.ayse.http.get(f'/api/history/{self.chat_id}').status_code, 200)
        self.assertEqual(self.mehmet.http.get(f'/api/history/{self.chat_id}').status_code, 404)
        for client in (self.ayse, self.mehmet):
            self.assertEqual(client.http.get(f'/api/history/{self.legacy_id}').status_code, 404)
            self.assertEqual(client.delete(f'/api/history/{self.legacy_id}').status_code, 404)
            self.assertEqual(client.post(f'/api/history/{self.legacy_id}/resume').status_code, 404)
        self.assertIn(self.legacy_id, self.store.sessions)
        self.assertIsNone(self.store.sessions[self.legacy_id]['user_id'])

    def test_other_users_chat_cannot_be_deleted_or_resumed(self):
        self.assertEqual(self.mehmet.delete(f'/api/history/{self.chat_id}').status_code, 404)
        self.assertEqual(self.mehmet.post(f'/api/history/{self.chat_id}/resume').status_code, 404)
        self.assertIn(self.chat_id, self.store.sessions)

    def test_deleting_own_active_chat_resets_the_interface_state(self):
        response = self.ayse.delete(f'/api/history/{self.chat_id}')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data['deleted'])
        self.assertTrue(data['active_reset'])
        self.assertFalse(any(m['role'] == 'user' for m in data['state']['chat']['messages']))
        self.assertNotIn(self.chat_id, self.store.sessions)
        self.assertEqual(self.ayse.http.get('/api/history').get_json()['sessions'], [])
        self.assertEqual(self.ayse.delete(f'/api/history/{self.chat_id}').status_code, 404)
        # The next message starts a new saved conversation.
        self.ayse.chat('Öksürüyorum')
        self.assertEqual(len(self.ayse.http.get('/api/history').get_json()['sessions']), 1)

    def test_invalid_ids_are_not_found(self):
        self.assertEqual(self.ayse.http.get('/api/history/xyz').status_code, 404)
        self.assertEqual(self.ayse.delete('/api/history/xyz').status_code, 404)


class RenameTests(AuthTestCase):
    """PATCH /api/history/<id>: rename an own chat (title only)."""

    def setUp(self):
        super().setUp()
        self.ayse = self.client()
        self.ayse.register()
        self.ayse.bootstrap()
        self.assertEqual(self.ayse.chat('Başım ağrıyor').status_code, 200)
        self.chat_id = self.ayse.http.get('/api/history').get_json()['current_id']
        self.path = f'/api/history/{self.chat_id}'
        self.mehmet = self.client()
        self.mehmet.register(name='Mehmet', email='mehmet@example.com')
        self.mehmet.bootstrap()

    def title(self):
        return self.store.sessions[self.chat_id]['title']

    def test_rename_returns_200_with_trimmed_title_and_is_stored(self):
        response = self.ayse.patch(self.path, {'title': '  Baş ağrısı takibi  '})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        session = response.get_json()['session']
        self.assertEqual((session['id'], session['title']), (self.chat_id, 'Baş ağrısı takibi'))
        self.assertEqual(self.title(), 'Baş ağrısı takibi')
        listed = self.ayse.http.get('/api/history').get_json()['sessions']
        self.assertEqual([s['title'] for s in listed], ['Baş ağrısı takibi'])
        self.assertEqual(self.ayse.http.get(self.path).get_json()['session']['title'], 'Baş ağrısı takibi')

    def test_title_of_exactly_100_characters_is_accepted(self):
        response = self.ayse.patch(self.path, {'title': 'a' * 100})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.title(), 'a' * 100)

    def test_renamed_title_is_kept_when_the_chat_continues(self):
        self.assertEqual(self.ayse.patch(self.path, {'title': 'Yeni ad'}).status_code, 200)
        self.assertEqual(self.ayse.chat('Öksürüyorum').status_code, 200)
        self.assertEqual(self.ayse.http.get('/api/history').get_json()['current_id'], self.chat_id)
        self.assertEqual(self.title(), 'Yeni ad')

    def test_without_login_gets_401(self):
        http = self.app.test_client()
        http.get('/login')  # a session exists, but no account and no CSRF header
        response = http.patch(self.path, json={'title': 'Ele geçirildi'})
        self.assertEqual(response.status_code, 401)
        self.assertIs(response.get_json()['login_required'], True)
        self.assertEqual(self.title(), 'Başım ağrıyor')

    def test_missing_or_wrong_csrf_token_gets_403(self):
        missing = self.ayse.http.patch(self.path, json={'title': 'Yeni ad'})
        wrong = self.ayse.http.patch(self.path, json={'title': 'Yeni ad'}, headers={'X-CSRF-Token': 'yanlis'})
        for response in (missing, wrong):
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.get_json()['code'], 'csrf')
        self.assertEqual(self.title(), 'Başım ağrıyor')

    def test_put_is_csrf_checked_too(self):
        # No PUT route exists: without a token the CSRF check answers first (403), with it 405.
        self.assertEqual(self.ayse.http.put(self.path, json={'title': 'x'}).status_code, 403)
        self.assertEqual(self.ayse.http.put(self.path, json={'title': 'x'},
                                            headers={'X-CSRF-Token': self.ayse.csrf}).status_code, 405)

    def test_invalid_bodies_get_400_and_change_nothing(self):
        cases = {'empty': {'title': ''}, 'only spaces': {'title': '   '}, '101 characters': {'title': 'a' * 101},
                 'no title field': {'name': 'Yeni ad'}, 'not a string': {'title': 123},
                 'JSON array': ['Yeni ad'], 'no body': None}
        for label, body in cases.items():
            with self.subTest(label):
                response = self.ayse.patch(self.path, body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['field'], 'title')
                self.assertTrue(response.get_json()['error'])
        not_json = self.ayse.http.patch(self.path, data='title=Yeni ad', content_type='text/plain',
                                        headers={'X-CSRF-Token': self.ayse.csrf})
        self.assertEqual(not_json.status_code, 400)
        self.assertEqual(not_json.get_json()['field'], 'title')
        self.assertEqual(self.title(), 'Başım ağrıyor')

    def test_length_error_is_in_turkish(self):
        response = self.ayse.patch(self.path, {'title': 'a' * 101})
        self.assertEqual(response.get_json()['error'], 'Sohbet başlığı 1–100 karakter arasında olmalı.')

    def test_other_users_chat_is_not_found(self):
        response = self.mehmet.patch(self.path, {'title': 'Ele geçirildi'})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Sohbet bulunamadı.')
        self.assertEqual(self.title(), 'Başım ağrıyor')

    def test_unknown_and_invalid_ids_are_not_found(self):
        self.assertEqual(self.ayse.patch(f'/api/history/{uuid.uuid4()}', {'title': 'Yeni ad'}).status_code, 404)
        self.assertEqual(self.ayse.patch('/api/history/xyz', {'title': 'Yeni ad'}).status_code, 404)
        self.assertEqual(self.title(), 'Başım ağrıyor')

    def test_database_error_during_rename_gets_503(self):
        with patch.object(self.store, 'rename_user_session', side_effect=RuntimeError('database down')):
            response = self.ayse.patch(self.path, {'title': 'Yeni ad'})
        self.assertEqual(response.status_code, 503)
        self.assertTrue(response.get_json()['error'])
        self.assertEqual(self.title(), 'Başım ağrıyor')


class FlakyStore(FakeStore):
    """FakeStore whose save_turn can fail before writing anything (like a rolled-back transaction)."""

    def __init__(self):
        super().__init__()
        self.save_failures, self.save_calls, self.fixed_id = [], 0, None

    def new_session_id(self):
        return self.fixed_id or super().new_session_id()

    def save_turn(self, *args, **kwargs):
        self.save_calls += 1
        if self.save_failures:
            raise self.save_failures.pop(0)
        return super().save_turn(*args, **kwargs)


class PersistenceTests(AuthTestCase):
    """Stage C: commit-only db_saved, retries, NotOwner and integrity checks (no real database)."""

    def setUp(self):
        self.store = FlakyStore()
        self.app = create_app(stub_engine, store=self.store, auth=True, secret_key=SECRET)
        self.ayse = self.client()
        self.ayse.register()
        self.ayse.bootstrap()

    def memory(self, client):
        with client.http.session_transaction() as cookie:
            sid = cookie['sid']
        return self.app.extensions['medisense_states'][sid]

    def row(self, chat_id):
        return self.store.sessions[chat_id]

    def texts(self, chat_id):
        messages = self.row(chat_id)['messages']
        return [(p, messages[p]['role'], messages[p]['text']) for p in sorted(messages)]

    def test_transient_error_reports_unsaved_and_next_turn_saves_missing_messages_in_order(self):
        self.store.save_failures = [psycopg2.OperationalError('simulated connection loss')]
        first = self.ayse.chat('Başım ağrıyor').get_json()
        self.assertFalse(first['saved'])
        state = self.memory(self.ayse)
        self.assertEqual(state.get('db_saved', 1), 1)  # nothing committed: start position unchanged
        self.assertEqual(self.store.sessions, {})
        second = self.ayse.chat('Öksürüyorum').get_json()
        self.assertTrue(second['saved'])
        chat_id = state['db_id']
        self.assertEqual([p for p, _, _ in self.texts(chat_id)], [1, 2, 3, 4])
        self.assertEqual([(r, t) for _, r, t in self.texts(chat_id) if r == 'user'],
                         [('user', 'Başım ağrıyor'), ('user', 'Öksürüyorum')])
        self.assertEqual(state['db_saved'], 5)
        self.assertTrue(self.ayse.http.get(f'/api/history/{chat_id}').get_json()['session']['resumable'])
        # A transient error is not counted towards the unexpected-failure limit.
        self.assertNotIn('db_failures', state)

    def test_not_owner_keeps_other_chat_and_retries_once_with_new_id(self):
        self.ayse.chat('Başım ağrıyor')
        ayse_id = self.memory(self.ayse)['db_id']
        before = deepcopy(self.row(ayse_id))
        mehmet = self.client()
        mehmet.register(name='Mehmet', email='mehmet@example.com')
        mehmet.bootstrap()
        state = self.memory(mehmet)
        state.update(db_id=ayse_id, db_saved=1)  # simulated id collision
        calls = self.store.save_calls
        reply = mehmet.chat('Öksürüyorum').get_json()
        self.assertTrue(reply['saved'])
        self.assertEqual(self.store.save_calls - calls, 2)  # NotOwner + one retry
        self.assertEqual(self.row(ayse_id), before)  # the other account's chat is untouched
        self.assertNotEqual(state['db_id'], ayse_id)
        new_row = self.row(state['db_id'])
        self.assertEqual(new_row['user_id'], self.store.get_user_by_email('mehmet@example.com')[0]['id'])
        self.assertEqual(sorted(new_row['messages']), [1, 2])
        # A second collision on the retry is not retried again.
        self.store.fixed_id = ayse_id
        state.update(db_id=ayse_id, db_saved=1)
        calls = self.store.save_calls
        reply = mehmet.chat('Ateşim var').get_json()
        self.assertFalse(reply['saved'])
        self.assertEqual(self.store.save_calls - calls, 2)
        self.assertEqual(self.row(ayse_id), before)

    def test_different_content_at_same_position_stops_saving_and_keeps_rows(self):
        self.ayse.chat('Başım ağrıyor')
        state = self.memory(self.ayse)
        chat_id = state['db_id']
        # Another tab wrote different messages at the next positions.
        row = self.row(chat_id)
        row['messages'][3] = dict(role='user', text='Başka sekmeden mesaj')
        row['messages'][4] = dict(role='assistant', text='Başka sekmeden yanıt', status='x')
        snapshot_rows = deepcopy(row['messages'])
        calls = self.store.save_calls
        reply = self.ayse.chat('Öksürüyorum').get_json()
        self.assertFalse(reply['saved'])
        self.assertEqual(state['db_blocked'], 'diverged')
        self.assertEqual(self.store.save_calls, calls)  # nothing was written
        self.assertEqual(self.row(chat_id)['messages'], snapshot_rows)
        self.assertFalse(self.ayse.chat('Ateşim var').get_json()['saved'])
        self.assertEqual(self.store.save_calls, calls)  # blocked: no further attempts

    def test_unexpected_errors_stop_after_three_and_transient_errors_do_not_count(self):
        transient = lambda: psycopg2.OperationalError('simulated')
        self.store.save_failures = [ValueError('bad data'), transient(), ValueError('bad data'),
                                    transient(), ValueError('bad data')]
        state = None
        for text in ('Başım ağrıyor', 'Öksürüyorum', 'Ateşim var', 'Halsizim'):
            self.assertFalse(self.ayse.chat(text).get_json()['saved'])
            state = self.memory(self.ayse)
            self.assertNotIn('db_blocked', state)
        self.assertEqual(state['db_failures'], 2)
        self.assertFalse(self.ayse.chat('Midem bulanıyor').get_json()['saved'])
        self.assertEqual(state['db_failures'], 3)
        self.assertEqual(state['db_blocked'], 'unexpected')
        calls = self.store.save_calls
        self.assertFalse(self.ayse.chat('Terliyorum').get_json()['saved'])
        self.assertEqual(self.store.save_calls, calls)
        self.assertEqual(self.store.sessions, {})

    def test_save_state_after_resume_new_chat_and_delete(self):
        self.ayse.chat('Başım ağrıyor')
        self.ayse.chat('Öksürüyorum')
        state = self.memory(self.ayse)
        chat_id = state['db_id']
        self.assertEqual(state['db_saved'], len(state['chat']['messages']))
        # New chat: fresh in-memory state without any save bookkeeping.
        self.assertEqual(self.ayse.delete('/api/session').status_code, 200)
        self.ayse.bootstrap()
        fresh = self.memory(self.ayse)
        self.assertFalse({'db_id', 'db_saved', 'db_blocked', 'db_failures'} & set(fresh))
        # Resume: everything restored is already saved; an old block is cleared.
        fresh['db_blocked'] = 'diverged'
        self.assertEqual(self.ayse.post(f'/api/history/{chat_id}/resume').status_code, 200)
        resumed = self.memory(self.ayse)
        self.assertEqual(resumed['db_id'], chat_id)
        self.assertEqual(resumed['db_saved'], len(resumed['chat']['messages']))
        self.assertNotIn('db_blocked', resumed)
        self.assertTrue(self.ayse.chat('Ateşim var').get_json()['saved'])
        self.assertEqual(sorted(self.row(chat_id)['messages']), [1, 2, 3, 4, 5, 6])
        # Delete the open chat: bookkeeping is cleared and the next turn starts a new chat.
        self.assertEqual(self.ayse.delete(f'/api/history/{chat_id}').status_code, 200)
        cleared = self.memory(self.ayse)
        self.assertFalse({'db_id', 'db_saved', 'db_blocked', 'db_failures'} & set(cleared))
        self.assertTrue(self.ayse.chat('Halsizim').get_json()['saved'])
        new_id = self.memory(self.ayse)['db_id']
        self.assertNotEqual(new_id, chat_id)
        self.assertEqual(sorted(self.row(new_id)['messages']), [1, 2])


class ResumeTests(AuthTestCase):
    engine = staticmethod(suggest)

    def start(self):
        client = self.client()
        client.register()
        client.bootstrap()
        client.chat('Düştüm ayak bileğim çok ağrıyor.')
        return client

    def test_old_chat_is_shown_completely_and_resumed_with_context(self):
        client = self.start()
        chat_id = client.http.get('/api/history').get_json()['current_id']
        # Log out and back in: the in-memory conversation is gone.
        client.post('/api/auth/logout')
        client.login()
        client.bootstrap()
        saved = client.http.get(f'/api/history/{chat_id}').get_json()['session']
        self.assertTrue(saved['resumable'])
        self.assertNotIn('state', saved)
        self.assertEqual([m['role'] for m in saved['messages']], ['user', 'assistant'])
        self.assertEqual(saved['messages'][1]['questions'][0]['context_key'], 'trauma_red_flags')
        resumed = client.post(f'/api/history/{chat_id}/resume').get_json()['state']['chat']
        self.assertEqual(len(resumed['messages']), 3)  # welcome + saved turn
        reply = client.chat('hayır yok').get_json()
        # The injury context was restored: the next injury question follows.
        self.assertEqual(reply['message']['questions'][0]['context_key'], 'trauma_pain_severity')
        row = self.store.sessions[chat_id]
        self.assertEqual(sorted(row['messages']), [1, 2, 3, 4])
        self.assertEqual(row['state']['context']['trauma_red_flags'], 'yok')

    def test_active_chat_is_restored_after_memory_expiry(self):
        client = self.start()
        self.app.extensions['medisense_states'].clear()  # same as the 1-hour expiry
        restored = client.bootstrap().get_json()['state']['chat']
        self.assertTrue(any(m['role'] == 'user' for m in restored['messages']))
        reply = client.chat('hayır yok').get_json()
        self.assertEqual(reply['message']['questions'][0]['context_key'], 'trauma_pain_severity')


def session_cookie_expiry(response):
    """Expires attribute of the session cookie set by this response (aware datetime)."""
    for header in response.headers.getlist('Set-Cookie'):
        if header.startswith('medisense_session='):
            match = re.search(r'Expires=([^;]+)', header)
            return parsedate_to_datetime(match.group(1)) if match else None
    return None


class RememberEmailTests(AuthTestCase):
    """"E-postamı hatırla" keeps only the e-mail address; every session lasts at most 12 hours."""

    def setUp(self):
        super().setUp()
        self.client().register()

    def assert_lifetime(self, response, expected):
        expires = session_cookie_expiry(response)
        self.assertIsNotNone(expires)
        remaining = expires - datetime.now(timezone.utc)
        self.assertLess(abs(remaining - expected), timedelta(minutes=5), remaining)

    def email_cookie(self, response):
        for header in response.headers.getlist('Set-Cookie'):
            if header.startswith(REMEMBER_EMAIL_COOKIE + '='):
                return header
        return None

    def test_session_lasts_twelve_hours_with_or_without_the_box(self):
        for remember in (None, False, True, 'true', 1):
            with self.subTest(remember=remember):
                response = self.client().login(remember=remember)
                self.assertEqual(response.status_code, 200)
                self.assert_lifetime(response, timedelta(hours=12))

    def test_box_keeps_only_the_email_in_its_own_cookie(self):
        client = self.client()
        header = self.email_cookie(client.login(email='AYSE@example.com', remember=True))
        self.assertIsNotNone(header)
        self.assertIn('ayse@example.com', header)
        self.assertIn('HttpOnly', header)
        self.assertIn('SameSite=Strict', header)
        self.assertNotIn(PASSWORD, header)
        client.post('/api/auth/logout')
        page = client.http.get('/login').text
        self.assertIn('value="ayse@example.com"', page)
        self.assertRegex(page, r'id="remember"[^>]*checked')
        self.assertIn('E-postamı hatırla', page)
        self.assertNotIn('Beni hatırla', page)

    def test_unticked_box_forgets_the_email(self):
        client = self.client()
        client.login(remember=True)
        client.post('/api/auth/logout')
        header = self.email_cookie(client.login(remember=False))
        self.assertIsNotNone(header)
        self.assertRegex(header, r'(Max-Age=0|Expires=Thu, 01 Jan 1970)')
        page = client.http.get('/login').text
        self.assertNotIn('value="ayse@example.com"', page)
        self.assertNotRegex(page, r'id="remember"[^>]*checked')

    def test_invalid_email_cookie_is_not_prefilled(self):
        http = self.app.test_client()
        http.set_cookie(REMEMBER_EMAIL_COOKIE, '"><script>x</script>')
        page = http.get('/login').text
        self.assertNotIn('<script>x', page)
        self.assertNotRegex(page, r'id="email"[^>]*value=')

    def test_server_ends_logins_older_than_twelve_hours(self):
        client = self.client()
        client.login(remember=True)
        start = time.time()
        later = start + timedelta(hours=13).total_seconds()
        with patch('health_web.auth.time.time', return_value=later):
            with client.http.session_transaction() as cookie:
                cookie['last_active'] = int(later)  # active, but the login itself is too old
            self.assertEqual(client.http.get('/api/auth/me').status_code, 401)

    def test_new_chat_keeps_the_login(self):
        client = self.client()
        client.login(remember=True)
        client.bootstrap()
        self.assertEqual(client.delete('/api/session').status_code, 200)
        self.assertEqual(client.http.get('/api/auth/me').status_code, 200)

    def test_session_without_login_time_must_log_in_again(self):
        client = self.client()
        client.login()
        with client.http.session_transaction() as cookie:
            cookie.pop('login_at')
        self.assertEqual(client.http.get('/api/auth/me').status_code, 401)


class ConsentTests(AuthTestCase):
    def test_registration_without_consent_is_rejected(self):
        for consent in (None, False, 'true'):
            with self.subTest(consent=consent):
                response = self.client().register(consent=consent)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['field'], 'consent')
        self.assertEqual(self.store.users, {})

    def test_outdated_or_missing_text_version_is_rejected(self):
        for version in (None, '', 'kvkk-v-old'):
            with self.subTest(version=version):
                response = self.client().register(consent_version=version)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['field'], 'consent')
        self.assertEqual(self.store.users, {})

    def test_consent_time_and_version_are_stored_with_the_user(self):
        before = datetime.now(timezone.utc)
        self.assertEqual(self.client().register().status_code, 201)
        stored = next(iter(self.store.users.values()))
        self.assertEqual(stored['consent_version'], CONSENT_VERSION)
        self.assertGreaterEqual(stored['consent_at'], before)

    def test_register_page_carries_the_consent_version(self):
        page = self.app.test_client().get('/register').text
        self.assertIn('data-version="%s"' % CONSENT_VERSION, page)


class UnfinishedFeatureFlagTests(AuthTestCase):
    def test_language_selector_is_hidden_and_reset_link_shown(self):
        # 2026-12-09: the reset API exists, so the "Şifremi unuttum" link is always shown;
        # the TR/EN selector stays behind SHOW_UNFINISHED_AUTH_FEATURES.
        page = self.app.test_client().get('/login').text
        self.assertIn('href="/forgot-password"', page)
        self.assertNotIn('lang-switch', page)
        self.assertIn('id="remember"', page)

    def test_placeholder_route_still_exists(self):
        self.assertEqual(self.app.test_client().get('/forgot-password').status_code, 200)


if __name__ == '__main__':
    unittest.main()
