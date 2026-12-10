"""Administrator role and screen (2026-12-10).

The web tests use the in-memory store (no real database). The SQL tests at the end run
db.ChatStore against a recording cursor, so the real queries are checked without PostgreSQL.
"""
import re
import unittest
import uuid
from datetime import datetime, timedelta, timezone

from health_web.auth import (ACCOUNT_DISABLED, ADMIN_ONLY, CONSENT_VERSION, LAST_ADMIN, LOGIN_FAILED,
                             SELF_STATUS, mask_email)
from health_web.db import ADMIN_LIST_LIMIT, SCHEMA, ChatStore, LastAdmin
from health_web.test_account_recovery import NEW_PASSWORD, RecoveryTestCase
from health_web.test_auth import Client, PASSWORD

ADMIN_EMAIL = 'yonetici@example.com'
USER_EMAIL = 'ayse@example.com'
USER_NAME = 'Ayşe Yılmaz'
# Appears only in the user's chat; it must never reach an administrator.
SECRET_SYMPTOM = 'Gizli belirti metni: dün akşamdan beri başım ağrıyor'
ADMIN_FIELDS = {'id', 'email', 'role', 'is_active', 'created_at'}
ADMIN_PAGES = ('/admin', '/admin/', '/admin/olmayan-sayfa')
ADMIN_APIS = ('/api/admin', '/api/admin/stats', '/api/admin/users', '/api/admin/olmayan')


class AdminTestCase(RecoveryTestCase):
    def setUp(self):
        super().setUp()
        self.admin = self.client()
        self.assertEqual(self.admin.register(name='Yönetici', email=ADMIN_EMAIL).status_code, 201)
        self.assertEqual(self.store.make_admin(ADMIN_EMAIL), 'ok')
        self.user = self.client()
        self.assertEqual(self.user.register(name=USER_NAME, email=USER_EMAIL).status_code, 201)
        self.admin_id = self.id_of(ADMIN_EMAIL)
        self.user_id = self.id_of(USER_EMAIL)

    def id_of(self, email):
        return next(u['id'] for u in self.store.users.values() if u['email'] == email)

    def set_active(self, client, user_id, active):
        return client.patch(f'/api/admin/users/{user_id}', {'is_active': active})


class AccessTests(AdminTestCase):
    def test_logged_out_gets_401_on_every_admin_api_and_login_redirect_on_pages(self):
        http = self.app.test_client()
        for path in ADMIN_APIS:
            response = http.get(path)
            self.assertEqual(response.status_code, 401, path)
            self.assertTrue(response.get_json()['login_required'], path)
        # Before CSRF: a logged-out PATCH is 401, not 403.
        self.assertEqual(http.patch(f'/api/admin/users/{self.user_id}', json={'is_active': False}).status_code, 401)
        for path in ADMIN_PAGES:
            response = http.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertTrue(response.headers['Location'].endswith('/login'), path)
        self.assertTrue(self.store.users[self.user_id]['is_active'])

    def test_regular_user_gets_403_on_every_admin_address(self):
        for path in ADMIN_APIS:
            response = self.user.http.get(path)
            self.assertEqual(response.status_code, 403, path)
            self.assertEqual(response.get_json()['error'], ADMIN_ONLY, path)
        response = self.set_active(self.user, self.admin_id, False)  # valid CSRF, still no role
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], ADMIN_ONLY)
        self.assertTrue(self.store.users[self.admin_id]['is_active'])
        for path in ADMIN_PAGES:
            response = self.user.http.get(path)
            self.assertEqual(response.status_code, 403, path)
            self.assertIn('erişim yetkiniz yok', response.text, path)
            self.assertNotIn('users-table', response.text, path)

    def test_role_is_read_from_the_database_on_every_request(self):
        self.assertEqual(self.admin.http.get('/api/admin/stats').status_code, 200)
        self.store.users[self.admin_id]['role'] = 'user'
        self.assertEqual(self.admin.http.get('/api/admin/stats').status_code, 403)

    def test_menu_link_is_drawn_only_for_admins(self):
        self.assertIn('href="/admin"', self.admin.http.get('/').text)
        page = self.user.http.get('/').text
        self.assertNotIn('href="/admin"', page)
        self.assertNotIn('admin.css', page)

    def test_admin_page_and_unknown_admin_addresses(self):
        page = self.admin.http.get('/admin')
        self.assertEqual(page.status_code, 200)
        self.assertIn('name="csrf-token"', page.text)
        self.assertIn('id="status-dialog"', page.text)
        self.assertEqual(self.admin.http.get('/admin/olmayan-sayfa').status_code, 404)
        response = self.admin.http.get('/api/admin/olmayan')
        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.get_json())


class ListingTests(AdminTestCase):
    def test_stats_count_users_active_users_and_chats(self):
        self.user.chat('Başım ağrıyor')
        self.store.users[self.user_id]['is_active'] = False
        stats = self.admin.http.get('/api/admin/stats').get_json()['stats']
        self.assertEqual(stats, {'total_users': 2, 'active_users': 1, 'total_chats': 1})

    def test_users_are_listed_with_masked_email_and_allowed_fields_only(self):
        response = self.admin.http.get('/api/admin/users')
        self.assertEqual(response.status_code, 200)
        users = response.get_json()['users']
        self.assertEqual({u['email'] for u in users}, {'a***@example.com', 'y***@example.com'})
        for user in users:
            self.assertEqual(set(user), ADMIN_FIELDS)
        roles = {u['email']: (u['role'], u['is_active']) for u in users}
        self.assertEqual(roles['y***@example.com'], ('admin', True))
        self.assertEqual(roles['a***@example.com'], ('user', True))
        self.assertNotIn(USER_EMAIL, response.text)
        self.assertNotIn(USER_NAME, response.text)

    def test_only_the_newest_50_accounts_are_listed(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for i in range(60):
            user_id = str(uuid.uuid4())
            self.store.users[user_id] = dict(id=user_id, name='x', email=f'k{i}@example.com', password_hash='h',
                                             role='user', is_active=True, created_at=start + timedelta(days=i))
        users = self.admin.http.get('/api/admin/users').get_json()['users']
        self.assertEqual(len(users), ADMIN_LIST_LIMIT)
        self.assertEqual(ADMIN_LIST_LIMIT, 50)
        dates = [u['created_at'] for u in users]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertNotIn(start.isoformat(), dates)  # the oldest accounts fall outside

    def test_mask_email(self):
        self.assertEqual(mask_email('nur@example.com'), 'n***@example.com')
        self.assertEqual(mask_email('a@b.co'), 'a***@b.co')
        self.assertEqual(mask_email('bozuk'), '***')


class StatusTests(AdminTestCase):
    def test_disable_ends_the_open_session_and_blocks_login_until_reenabled(self):
        self.assertEqual(self.user.http.get('/api/auth/me').status_code, 200)
        response = self.set_active(self.admin, self.user_id, False)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['user']['is_active'], False)
        self.assertEqual(response.get_json()['user']['email'], 'a***@example.com')
        # The open session drops at its next request.
        response = self.user.http.get('/api/auth/me')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()['reason'], 'disabled')
        self.assertIn(ACCOUNT_DISABLED, self.user.http.get('/login').text)  # one-time note
        self.assertEqual(self.user.http.get('/').status_code, 302)
        # Correct password: 403 with the reason; wrong password: the usual 401.
        response = self.user.login(USER_EMAIL, PASSWORD)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], ACCOUNT_DISABLED)
        response = self.user.login(USER_EMAIL, 'YanlisSifre99')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()['error'], LOGIN_FAILED)
        # Re-enable: login works again.
        self.assertEqual(self.set_active(self.admin, self.user_id, True).status_code, 200)
        self.assertEqual(self.user.login(USER_EMAIL, PASSWORD).status_code, 200)

    def test_disabling_keeps_the_users_chats(self):
        self.user.chat('Başım ağrıyor')
        self.set_active(self.admin, self.user_id, False)
        self.assertEqual(len(self.store.sessions), 1)
        self.assertIn(self.user_id, self.store.users)

    def test_password_reset_does_not_reopen_a_disabled_account(self):
        self.set_active(self.admin, self.user_id, False)
        self.forgot(self.client(), USER_EMAIL)
        token = re.search(r'token=([A-Za-z0-9_-]{43})', self.sent[-1][1]).group(1)
        client = self.client()
        client.page_csrf('/reset-password?token=' + token)
        response = client.post('/api/auth/reset-password', {
            'token': token, 'password': NEW_PASSWORD, 'password_confirm': NEW_PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.store.users[self.user_id]['is_active'])
        response = self.client().login(USER_EMAIL, NEW_PASSWORD)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], ACCOUNT_DISABLED)

    def test_admin_cannot_change_own_status(self):
        for active in (False, True):
            response = self.set_active(self.admin, self.admin_id, active)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.get_json()['error'], SELF_STATUS)
        self.assertTrue(self.store.users[self.admin_id]['is_active'])

    def test_last_active_admin_conflict_is_409(self):
        # Through the web only a race reaches this (the actor is an active admin too), so the
        # store's LastAdmin answer is forced here; the rule itself is tested in the store tests.
        def last_admin(user_id, active):
            raise LastAdmin(user_id)
        self.store.set_user_active = last_admin
        response = self.set_active(self.admin, self.user_id, False)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()['error'], LAST_ADMIN)

    def test_store_refuses_to_disable_the_last_active_admin(self):
        with self.assertRaises(LastAdmin):
            self.store.set_user_active(self.admin_id, False)
        self.assertTrue(self.store.users[self.admin_id]['is_active'])
        self.assertEqual(self.store.make_admin(USER_EMAIL), 'ok')  # a second active admin
        self.assertEqual(self.store.set_user_active(self.admin_id, False)['is_active'], False)

    def test_bad_requests_change_nothing(self):
        for body in (None, {}, {'is_active': 'false'}, {'is_active': 0}, {'is_active': False, 'role': 'admin'},
                     {'role': 'admin'}):
            response = self.admin.patch(f'/api/admin/users/{self.user_id}', body)
            self.assertEqual(response.status_code, 400, body)
        for target in ('bozuk-kimlik', str(uuid.uuid4())):
            self.assertEqual(self.set_active(self.admin, target, False).status_code, 404, target)
        user = self.store.users[self.user_id]
        self.assertEqual((user['role'], user['is_active']), ('user', True))

    def test_status_change_needs_csrf(self):
        self.admin.csrf = 'yanlis'
        response = self.set_active(self.admin, self.user_id, False)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['code'], 'csrf')
        self.assertTrue(self.store.users[self.user_id]['is_active'])
        # PUT is not a method of this address: CSRF is checked first (403), with a valid token 405.
        self.assertEqual(self.admin.http.put(f'/api/admin/users/{self.user_id}').status_code, 403)
        self.admin.bootstrap()
        response = self.admin.http.put(f'/api/admin/users/{self.user_id}', json={'is_active': False},
                                       headers={'X-CSRF-Token': self.admin.csrf})
        self.assertEqual(response.status_code, 405)
        self.assertTrue(self.store.users[self.user_id]['is_active'])


class LastAdminDeletionTests(AdminTestCase):
    def test_last_active_admin_cannot_delete_own_account(self):
        self.admin.bootstrap()
        response = self.admin.http.delete('/api/auth/me', json={'password': PASSWORD},
                                          headers={'X-CSRF-Token': self.admin.csrf})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()['error'], LAST_ADMIN)
        self.assertIn(self.admin_id, self.store.users)
        self.assertEqual(self.admin.http.get('/api/admin/stats').status_code, 200)  # still logged in

    def test_admin_can_delete_own_account_when_another_admin_is_active(self):
        self.assertEqual(self.store.make_admin(USER_EMAIL), 'ok')
        self.admin.bootstrap()
        response = self.admin.http.delete('/api/auth/me', json={'password': PASSWORD},
                                          headers={'X-CSRF-Token': self.admin.csrf})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.admin_id, self.store.users)


class NoSelfPromotionTests(AdminTestCase):
    def test_registration_ignores_role_and_status_fields(self):
        client = self.client()
        client.page_csrf('/register')
        response = client.post('/api/auth/register', dict(
            name='Saldırgan', email='kotu@example.com', password=PASSWORD, password_confirm=PASSWORD,
            consent=True, consent_version=CONSENT_VERSION, role='admin', is_active=True))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.store.users[self.id_of('kotu@example.com')]['role'], 'user')
        client.csrf = response.get_json()['csrf_token']
        self.assertEqual(client.http.get('/api/admin/stats').status_code, 403)

    def test_no_api_changes_a_role(self):
        response = self.admin.patch(f'/api/admin/users/{self.user_id}', {'role': 'admin'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.user.patch('/api/auth/me', {'role': 'admin'}).status_code, 405)
        self.assertEqual(self.store.users[self.user_id]['role'], 'user')

    def test_make_admin_refuses_missing_and_disabled_accounts(self):
        self.assertEqual(self.store.make_admin('yok@example.com'), 'missing')
        self.store.users[self.user_id]['is_active'] = False
        self.assertEqual(self.store.make_admin(USER_EMAIL), 'inactive')
        self.assertEqual(self.store.users[self.user_id]['role'], 'user')
        self.assertEqual(self.store.make_admin(ADMIN_EMAIL), 'already')


class NoHealthDataTests(AdminTestCase):
    def test_admin_answers_contain_no_chat_content_names_or_full_emails(self):
        self.user.chat(SECRET_SYMPTOM)
        chat_id = next(iter(self.store.sessions))
        bodies = [self.admin.http.get(path).text for path in ('/admin', '/api/admin/stats', '/api/admin/users')]
        bodies.append(self.set_active(self.admin, self.user_id, False).text)
        bodies.append(self.set_active(self.admin, self.user_id, True).text)
        for body in bodies:
            for secret in (SECRET_SYMPTOM, 'başım ağrıyor', USER_NAME, USER_EMAIL, chat_id):
                self.assertNotIn(secret, body)
        # The ordinary history endpoints stay owner-only for an administrator too.
        self.assertEqual(self.admin.http.get(f'/api/history/{chat_id}').status_code, 404)
        self.assertEqual(self.admin.http.get('/api/history').get_json()['sessions'], [])


# ---------- the real SQL of db.ChatStore, run against a recording cursor ----------
class Recorder:
    def __init__(self, fetchall=(), fetchone=None, rowcount=1):
        self.calls, self._all, self._one, self.rowcount = [], list(fetchall), fetchone, rowcount
        self.committed = False

    def store(self):
        recorder = self

        class Cursor:
            rowcount = recorder.rowcount

            def execute(self, sql, params=None):
                recorder.calls.append((sql, params))

            def fetchall(self):
                return recorder._all

            def fetchone(self):
                return recorder._one

        class Connection:
            def __enter__(self):
                return self

            def __exit__(self, kind, *rest):
                recorder.committed = kind is None
                return False

            def cursor(self):
                class Manager:
                    def __enter__(self_inner):
                        return Cursor()

                    def __exit__(self_inner, *exc):
                        return False
                return Manager()

            def close(self):
                pass

        store = ChatStore.__new__(ChatStore)
        store.connect = lambda: Connection()
        return store


class AdminSqlTests(unittest.TestCase):
    def test_schema_adds_role_and_status_with_not_null_check_and_defaults(self):
        self.assertIn("ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'user'", SCHEMA)
        self.assertIn("CHECK (role IN ('user', 'admin'))", SCHEMA)
        self.assertIn('ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE', SCHEMA)
        self.assertNotIn('DROP ', SCHEMA.upper())
        self.assertNotIn('DELETE FROM', SCHEMA.upper())
        self.assertNotIn('TRUNCATE', SCHEMA.upper())

    def test_disabling_the_last_admin_locks_and_changes_nothing(self):
        recorder = Recorder(fetchall=[('admin-1',)])
        with self.assertRaises(LastAdmin):
            recorder.store().set_user_active('admin-1', False)
        self.assertEqual(len(recorder.calls), 1)
        self.assertIn("role = 'admin' AND is_active ORDER BY id FOR UPDATE", recorder.calls[0][0])
        self.assertFalse(recorder.committed)  # the exception rolls the transaction back

    def test_deleting_the_last_admin_uses_the_same_lock_in_the_same_transaction(self):
        recorder = Recorder(fetchall=[('admin-1',)])
        with self.assertRaises(LastAdmin):
            recorder.store().delete_user('admin-1')
        self.assertEqual(len(recorder.calls), 1)
        self.assertIn('FOR UPDATE', recorder.calls[0][0])
        recorder = Recorder(fetchall=[('admin-1',), ('admin-2',)])
        self.assertTrue(recorder.store().delete_user('admin-1'))
        (lock, _), (delete, params) = recorder.calls
        self.assertIn('FOR UPDATE', lock)
        self.assertEqual((delete, params), ('DELETE FROM users WHERE id = %s', ('admin-1',)))

    def test_disabling_another_user_locks_first_then_updates_with_parameters(self):
        recorder = Recorder(fetchall=[('admin-1',)],
                            fetchone=('user-1', 'a@example.com', 'user', False, None))
        row = recorder.store().set_user_active('user-1', False)
        self.assertEqual(row['is_active'], False)
        (lock, _), (update, params) = recorder.calls
        self.assertIn('FOR UPDATE', lock)
        self.assertIn('UPDATE users SET is_active = %s WHERE id = %s', update)
        self.assertEqual(params, (False, 'user-1'))

    def test_make_admin_never_promotes_a_disabled_account(self):
        recorder = Recorder(fetchone=('user-1', 'user', False))
        self.assertEqual(recorder.store().make_admin('a@example.com'), 'inactive')
        self.assertEqual(len(recorder.calls), 1)  # no UPDATE
        self.assertEqual(recorder.calls[0][1], ('a@example.com',))
        recorder = Recorder(fetchone=('user-1', 'user', True))
        self.assertEqual(recorder.store().make_admin('a@example.com'), 'ok')
        self.assertIn("SET role = 'admin' WHERE id = %s AND is_active", recorder.calls[1][0])

    def test_admin_queries_read_no_chat_content(self):
        recorder = Recorder(fetchone=(3, 2))
        recorder.store().admin_stats()
        recorder.store().admin_list_users()
        sql = ' '.join(call[0] for call in recorder.calls)
        for column in ('title', 'text', 'observations', 'state', 'payload', 'chat_messages', 'name'):
            self.assertNotIn(column, sql)
        self.assertEqual(recorder.calls[-1][1], (ADMIN_LIST_LIMIT,))


if __name__ == '__main__':
    unittest.main()
