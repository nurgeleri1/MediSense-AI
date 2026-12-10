"""Forgot password / reset password and account deletion (2026-12-09; no real database or SMTP)."""
import io
import re
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from health_web import mailer
from health_web.auth import (RESET_TOKEN_TTL, FORGOT_SENT, RESET_INVALID, ACCOUNT_DELETED,
                             reset_token_hash, hash_password)
from health_web.db import SCHEMA, ChatStore
from health_web.test_auth import AuthTestCase, Client, FakeStore, PASSWORD

NEW_PASSWORD = 'YeniSifre2026'


class RecoveryStore(FakeStore):
    """FakeStore plus the reset-token table and account deletion, mirroring db.ChatStore."""

    def __init__(self):
        super().__init__()
        self.tokens = {}  # token_hash -> row
        self.now = lambda: datetime.now(timezone.utc)

    def get_password_hash(self, user_id):
        self._check()
        user = self.users.get(user_id)
        return user['password_hash'] if user else None

    def delete_user(self, user_id):
        self._check()
        self._guard_last_admin(user_id)  # same rule and order as db.ChatStore.delete_user
        if user_id not in self.users:
            return False
        del self.users[user_id]
        # ON DELETE CASCADE: the account's chats (with their messages) and reset tokens.
        for key in [k for k, v in self.sessions.items() if v['user_id'] == user_id]:
            del self.sessions[key]
        for key in [k for k, v in self.tokens.items() if v['user_id'] == user_id]:
            del self.tokens[key]
        return True

    def create_reset_token(self, user_id, token_hash, minutes):
        self._check()
        for row in self.tokens.values():
            if row['user_id'] == user_id and row['used_at'] is None:
                row['used_at'] = self.now()
        self.tokens[token_hash] = dict(id=str(uuid.uuid4()), user_id=user_id, token_hash=token_hash,
                                       expires_at=self.now() + timedelta(minutes=minutes), used_at=None)

    def reset_password(self, token_hash, password_hash):
        self._check()
        row = self.tokens.get(token_hash)
        if not row or row['used_at'] is not None or row['expires_at'] <= self.now():
            return False
        row['used_at'] = self.now()
        self.users[row['user_id']]['password_hash'] = password_hash
        return True


class RecoveryTestCase(AuthTestCase):
    def setUp(self):
        self.store = RecoveryStore()
        from health_web.app import create_app
        from health_web.test_auth import SECRET
        self.app = create_app(self.engine, store=self.store, auth=True, secret_key=SECRET)
        self.app.extensions['medisense_dispatch'] = lambda job: job()  # run the e-mail job inline
        self.out = io.StringIO()
        self.sent = []

    def forgot(self, client, email):
        client.page_csrf('/forgot-password')
        real = mailer.send_reset_link

        def capture(to, link, minutes, environ=None, out=None):
            self.sent.append((to, link, minutes))
            return real(to, link, minutes, environ={}, out=self.out)

        with patch.object(mailer, 'send_reset_link', capture):
            return client.post('/api/auth/forgot-password', {'email': email})

    def link_token(self):
        return re.search(r'token=([A-Za-z0-9_-]{43})', self.sent[-1][1]).group(1)


class ForgotPasswordTests(RecoveryTestCase):
    def setUp(self):
        super().setUp()
        self.client().register()

    def test_login_form_links_to_forgot_password(self):
        page = self.client().http.get('/login').text
        self.assertIn('href="/forgot-password"', page)
        self.assertIn('Şifremi unuttum', page)

    def test_same_answer_for_known_and_unknown_email(self):
        known = self.forgot(self.client(), 'ayse@example.com')
        unknown = self.forgot(self.client(), 'kimse@example.com')
        self.assertEqual(known.status_code, 200)
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(known.get_json(), unknown.get_json())
        self.assertEqual(known.get_json()['message'], FORGOT_SENT)
        # Only the existing account got a link.
        self.assertEqual([s[0] for s in self.sent], ['ayse@example.com'])

    def test_only_the_token_hash_is_stored_and_it_expires_in_30_minutes(self):
        self.forgot(self.client(), 'AYSE@example.com')
        token = self.link_token()
        self.assertNotIn(token, self.store.tokens)
        row = self.store.tokens[reset_token_hash(token)]
        left = row['expires_at'] - datetime.now(timezone.utc)
        self.assertTrue(timedelta(minutes=29) < left <= timedelta(minutes=30))
        self.assertEqual(RESET_TOKEN_TTL, timedelta(minutes=30))

    def test_without_smtp_the_link_goes_to_the_terminal_only(self):
        response = self.forgot(self.client(), 'ayse@example.com')
        self.assertIn('/reset-password?token=', self.out.getvalue())
        self.assertNotIn('token', response.get_data(as_text=True))

    def test_link_uses_app_base_url_when_set(self):
        with patch.dict('os.environ', {'APP_BASE_URL': 'https://medisense.example.org/'}):
            self.forgot(self.client(), 'ayse@example.com')
        self.assertTrue(self.sent[-1][1].startswith('https://medisense.example.org/reset-password?token='))

    def test_rate_limited(self):
        client = self.client()
        codes = [self.forgot(client, 'ayse@example.com').status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        self.assertEqual(len(self.sent), 3)

    def test_invalid_email_and_csrf(self):
        client = self.client()
        client.page_csrf('/forgot-password')
        self.assertEqual(client.post('/api/auth/forgot-password', {'email': 'yanlis'}).status_code, 400)
        client.csrf = 'wrong'
        self.assertEqual(client.post('/api/auth/forgot-password', {'email': 'ayse@example.com'}).status_code, 403)


class ResetPasswordTests(RecoveryTestCase):
    def setUp(self):
        super().setUp()
        self.client().register()
        self.forgot(self.client(), 'ayse@example.com')
        self.token = self.link_token()

    def reset(self, token=None, password=NEW_PASSWORD, confirm=None):
        client = self.client()
        page = client.http.get('/reset-password?token=' + (token or self.token))
        self.assertEqual(page.status_code, 200)
        client.page_csrf('/reset-password?token=' + (token or self.token))
        return client.post('/api/auth/reset-password', {
            'token': token or self.token, 'password': password,
            'password_confirm': password if confirm is None else confirm})

    def test_reset_page_carries_the_token_and_password_rules(self):
        page = self.client().http.get('/reset-password?token=' + self.token).text
        self.assertIn('value="%s"' % self.token, page)
        self.assertIn('data-rule="length"', page)
        self.assertIn('id="password_confirm"', page)

    def test_valid_token_sets_new_argon2id_password_once(self):
        response = self.reset()
        self.assertEqual(response.status_code, 200)
        user = next(iter(self.store.users.values()))
        self.assertTrue(user['password_hash'].startswith('$argon2id$'))
        self.assertEqual(self.client().login(password=NEW_PASSWORD).status_code, 200)
        self.assertEqual(self.client().login(password=PASSWORD).status_code, 401)
        self.assertIsNotNone(self.store.tokens[reset_token_hash(self.token)]['used_at'])
        again = self.reset(password='BaskaSifre2027')
        self.assertEqual(again.status_code, 400)
        self.assertEqual(again.get_json()['error'], RESET_INVALID)

    def test_registration_password_rules_apply(self):
        for password, field in (('kisa1', 'password'), ('sadeceharfler', 'password'), ('1234567890', 'password')):
            response = self.reset(password=password)
            self.assertEqual((response.status_code, response.get_json()['field']), (400, field), password)
        mismatch = self.reset(confirm='Farkli12345')
        self.assertEqual(mismatch.get_json()['field'], 'password_confirm')
        self.assertIsNone(self.store.tokens[reset_token_hash(self.token)]['used_at'])

    def test_expired_and_unknown_tokens_are_rejected(self):
        self.store.tokens[reset_token_hash(self.token)]['expires_at'] = datetime.now(timezone.utc) - timedelta(seconds=1)
        self.assertEqual(self.reset().status_code, 400)
        self.assertEqual(self.reset(token='A' * 43).status_code, 400)
        self.assertEqual(self.reset(token='kisa').status_code, 400)

    def test_new_request_invalidates_the_previous_link(self):
        self.forgot(self.client(), 'ayse@example.com')
        self.assertEqual(self.reset().status_code, 400)
        self.assertEqual(self.reset(token=self.link_token()).status_code, 200)


class DeleteAccountTests(RecoveryTestCase):
    def setUp(self):
        super().setUp()
        self.owner = self.client()
        self.owner.register()
        self.owner.bootstrap()
        self.owner.chat('başım ağrıyor')
        other = self.client()
        other.register(name='Mehmet', email='mehmet@example.com')
        other.bootstrap()
        other.chat('öksürüyorum')
        self.other_id = next(u['id'] for u in self.store.users.values() if u['email'] == 'mehmet@example.com')

    def delete(self, client, password=PASSWORD, csrf=None):
        return client.http.delete('/api/auth/me', json={'password': password},
                                  headers={'X-CSRF-Token': client.csrf if csrf is None else csrf})

    def test_menu_has_delete_account_and_dialog_explains_it(self):
        page = self.owner.http.get('/').text
        self.assertIn('id="delete-account"', page)
        self.assertIn('Hesabımı sil', page)
        dialog = re.search(r'<dialog id="account-delete-dialog".*?</dialog>', page, re.S).group(0)
        for words in ('Hesabınız', 'tüm sohbetleriniz', 'mesajlar', 'geri alınamaz', 'type="password"'):
            self.assertIn(words, dialog)

    def test_wrong_password_keeps_everything(self):
        response = self.delete(self.owner, password='YanlisSifre99')
        self.assertEqual(response.status_code, 401)
        self.assertNotIn('login_required', response.get_json())
        self.assertEqual(len(self.store.users), 2)
        self.assertEqual(self.owner.http.get('/api/auth/me').status_code, 200)
        self.assertEqual(self.delete(self.owner, password='').status_code, 400)

    def test_csrf_and_login_required(self):
        self.assertEqual(self.delete(self.owner, csrf='wrong').status_code, 403)
        self.assertEqual(self.delete(self.client(), csrf='x').status_code, 401)
        self.assertEqual(len(self.store.users), 2)

    def test_deletes_account_chats_and_session_only_for_this_user(self):
        response = self.delete(self.owner)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['redirect'], '/login')
        self.assertEqual(list(self.store.users), [self.other_id])
        self.assertTrue(self.store.sessions)
        self.assertTrue(all(v['user_id'] == self.other_id for v in self.store.sessions.values()))
        # The session is closed and the login page shows the one-time note.
        self.assertEqual(self.owner.http.get('/api/auth/me').status_code, 401)
        login = self.owner.http.get('/login').text
        self.assertIn(ACCOUNT_DELETED, login)
        self.assertNotIn(ACCOUNT_DELETED, self.owner.http.get('/login').text)
        self.assertEqual(self.owner.login().status_code, 401)

    def test_repeated_wrong_passwords_are_throttled(self):
        codes = [self.delete(self.owner, password='YanlisSifre99').status_code for _ in range(6)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(len(self.store.users), 2)


class SchemaAndSqlTests(unittest.TestCase):
    def test_reset_token_table(self):
        table = re.search(r'CREATE TABLE IF NOT EXISTS password_reset_tokens \((.*?)\);', SCHEMA, re.S).group(1)
        self.assertIn('id          UUID PRIMARY KEY', table)
        self.assertIn('user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE', table)
        self.assertIn('token_hash  TEXT NOT NULL UNIQUE', table)
        self.assertIn('expires_at  TIMESTAMPTZ NOT NULL', table)
        self.assertIn('used_at     TIMESTAMPTZ', table)

    def test_reset_password_marks_token_used_in_the_checking_update(self):
        calls = []

        class Cursor:
            rowcount = 1

            def execute(self, sql, params):
                calls.append((sql, params))

            def fetchone(self):
                return ('user-1',)

        class Connection:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def cursor(self):
                cursor = Cursor()

                class Manager:
                    def __enter__(self_inner):
                        return cursor

                    def __exit__(self_inner, *exc):
                        return False
                return Manager()

            def close(self):
                pass

        store = ChatStore.__new__(ChatStore)
        store.connect = lambda: Connection()
        self.assertTrue(store.reset_password('hash', 'new-hash'))
        first, second = calls
        self.assertIn('used_at IS NULL AND expires_at > now()', first[0])
        self.assertEqual(first[1], ('hash',))
        self.assertEqual(second[1], ('new-hash', 'user-1'))
        self.assertTrue(all('%s' in sql for sql, _ in calls))


class MailerTests(unittest.TestCase):
    def test_settings(self):
        self.assertIsNone(mailer.smtp_settings({}))
        s = mailer.smtp_settings({'SMTP_HOST': 'smtp.example.com', 'SMTP_USER': 'u@example.com'})
        self.assertEqual((s['port'], s['security'], s['sender']), (587, 'starttls', 'u@example.com'))
        self.assertEqual(mailer.smtp_settings({'SMTP_HOST': 'h', 'SMTP_SECURITY': 'ssl'})['port'], 465)

    def test_smtp_send(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host, port, timeout):
                sent['server'] = (host, port)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def starttls(self):
                sent['tls'] = True

            def login(self, user, password):
                sent['login'] = user

            def send_message(self, message):
                sent['message'] = message

        env = {'SMTP_HOST': 'smtp.example.com', 'SMTP_USER': 'u@example.com', 'SMTP_PASSWORD': 'x'}
        with patch('smtplib.SMTP', FakeSMTP):
            self.assertEqual(mailer.send_reset_link('a@example.com', 'https://x/reset-password?token=t', 30, env), 'smtp')
        self.assertEqual(sent['server'], ('smtp.example.com', 587))
        self.assertTrue(sent['tls'])
        self.assertEqual(sent['message']['To'], 'a@example.com')
        self.assertIn('30 dakika', sent['message'].get_content())


if __name__ == '__main__':
    unittest.main()
