"""Inactivity logout (15 minutes, one setting), its server-side enforcement, the login-page
note, the warning dialog, tab sharing through localStorage (timestamp only) and the
composer hint change. The browser timer itself is checked by hand (see auth.idle_settings)."""
import re
import time
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from health_web import auth
from health_web.app import create_app
from health_web.test_auth import SECRET, Client, FakeStore, stub_engine

HERE = Path(__file__).resolve().parent
APP_JS = (HERE / 'static' / 'app.js').read_text(encoding='utf-8')
STYLE = (HERE / 'static' / 'style.css').read_text(encoding='utf-8')
NOTICE = 'Oturumunuz hareketsizlik nedeniyle kapatıldı.'


class RecordingStore(FakeStore):
    def __init__(self):
        super().__init__()
        self.ended = []

    def end_session(self, session_id):
        self.ended.append(session_id)


class IdleTestCase(unittest.TestCase):
    def setUp(self):
        self.store = RecordingStore()
        with patch.dict('os.environ', {}, clear=False) as environ:
            environ.pop(auth.IDLE_TIMEOUT_ENV, None)
            environ.pop(auth.IDLE_WARNING_ENV, None)
            self.app = create_app(stub_engine, store=self.store, auth=True, secret_key=SECRET)
        self.idle = self.app.config['MEDISENSE_IDLE']
        self.client = Client(self.app)
        self.client.register()
        self.start = time.time()

    def at(self, seconds):
        """Run requests as if `seconds` had passed since login."""
        return patch('health_web.auth.time.time', return_value=self.start + seconds)

    def limit(self):
        return self.idle['timeout'] + self.idle['grace']


class SettingsTests(unittest.TestCase):
    def test_default_is_fifteen_minutes_with_one_minute_warning(self):
        settings = auth.idle_settings({})
        self.assertEqual((settings['timeout'], settings['warning']), (900, 60))
        self.assertEqual(settings['heartbeat'], 60)
        self.assertGreater(settings['grace'], settings['heartbeat'])

    def test_single_setting_changes_the_length(self):
        with patch.object(auth, 'IDLE_TIMEOUT', timedelta(minutes=20)):
            self.assertEqual(auth.idle_settings({})['timeout'], 1200)

    def test_environment_shortens_only_for_a_manual_check(self):
        settings = auth.idle_settings({auth.IDLE_TIMEOUT_ENV: '120', auth.IDLE_WARNING_ENV: '30'})
        self.assertEqual((settings['timeout'], settings['warning']), (120, 30))
        self.assertLess(settings['heartbeat'], settings['timeout'])

    def test_invalid_or_tiny_environment_values_fall_back(self):
        for env in ({auth.IDLE_TIMEOUT_ENV: 'abc'}, {auth.IDLE_TIMEOUT_ENV: '5'},
                    {auth.IDLE_WARNING_ENV: '9999'}, {auth.IDLE_WARNING_ENV: '0'}):
            with self.subTest(env=env):
                settings = auth.idle_settings(env)
                self.assertEqual((settings['timeout'], settings['warning']), (900, 60))

    def test_short_code_values_are_not_written_in_the_code(self):
        self.assertEqual(auth.IDLE_TIMEOUT, timedelta(minutes=15))
        self.assertEqual(auth.IDLE_WARNING, timedelta(minutes=1))


class ServerEnforcementTests(IdleTestCase):
    def test_active_within_the_limit_stays_logged_in(self):
        with self.at(14 * 60):
            self.assertEqual(self.client.http.get('/api/auth/me').status_code, 200)

    def test_idle_api_request_is_rejected_with_reason(self):
        with self.at(self.limit() + 1):
            response = self.client.http.get('/api/auth/me')
        self.assertEqual(response.status_code, 401)
        body = response.get_json()
        self.assertTrue(body['login_required'])
        self.assertEqual(body['reason'], 'idle')

    def test_idle_page_request_redirects_to_login_with_note_once(self):
        with self.at(self.limit() + 1):
            response = self.client.http.get('/')
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers['Location'].endswith('/login'))
            first = self.client.http.get('/login').text
            second = self.client.http.get('/login').text
        self.assertIn(NOTICE, first)
        self.assertRegex(first, r'id="auth-info"[^>]*>' + re.escape(NOTICE))
        self.assertNotIn(NOTICE, second)

    def test_post_after_idle_is_rejected_before_csrf(self):
        with self.at(self.limit() + 1):
            response = self.client.chat('başım ağrıyor')
        self.assertEqual(response.status_code, 401)

    def test_replayed_old_cookie_is_still_rejected(self):
        cookie = self.client.http.get_cookie('medisense_session').value
        with self.at(self.limit() + 1):
            self.assertEqual(self.client.http.get('/api/auth/me').status_code, 401)
            stranger = self.app.test_client()
            stranger.set_cookie('medisense_session', cookie)
            self.assertEqual(stranger.get('/api/auth/me').status_code, 401)
            self.assertEqual(stranger.post('/api/auth/activity',
                                           headers={'X-CSRF-Token': self.client.csrf}).status_code, 401)

    def test_cookie_without_activity_time_must_log_in_again(self):
        with self.client.http.session_transaction() as cookie:
            cookie.pop('last_active')
        self.assertEqual(self.client.http.get('/api/auth/me').status_code, 401)

    def test_heartbeat_extends_the_session(self):
        with self.at(10 * 60):
            self.assertEqual(self.client.post('/api/auth/activity').status_code, 200)
        with self.at(10 * 60 + self.limit() - 5):
            self.assertEqual(self.client.http.get('/api/auth/me').status_code, 200)
        with self.at(10 * 60 + self.limit() - 5 + self.limit() + 1):
            self.assertEqual(self.client.http.get('/api/auth/me').status_code, 401)

    def test_ordinary_requests_count_as_activity(self):
        with self.at(10 * 60):
            self.assertEqual(self.client.http.get('/api/history').status_code, 200)
        with self.at(20 * 60):
            self.assertEqual(self.client.http.get('/api/auth/me').status_code, 200)

    def test_activity_needs_csrf_and_login(self):
        self.assertEqual(self.client.http.post('/api/auth/activity').status_code, 403)
        self.assertEqual(self.app.test_client().post('/api/auth/activity').status_code, 401)

    def test_idle_logout_drops_server_state_and_closes_the_chat(self):
        self.client.bootstrap()
        self.client.chat('başım ağrıyor')
        states = self.app.extensions['medisense_states']
        self.assertEqual(len(states), 1)
        db_id = next(iter(states.values())).get('db_id')
        with self.at(self.limit() + 1):
            self.client.http.get('/api/auth/me')
        self.assertEqual(states, {})
        if db_id:
            self.assertIn(db_id, self.store.ended)


class PageLogoutTests(IdleTestCase):
    def test_page_timer_logout_shows_note(self):
        response = self.client.post('/api/auth/logout', {'reason': 'idle'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.http.get('/api/auth/me').status_code, 401)
        self.assertIn(NOTICE, self.client.http.get('/login').text)

    def test_ordinary_logout_shows_no_note(self):
        self.client.post('/api/auth/logout')
        self.assertNotIn(NOTICE, self.client.http.get('/login').text)

    def test_logged_out_pages_are_not_cached(self):
        self.assertEqual(self.client.http.get('/').headers['Cache-Control'], 'no-store')


class PageTests(IdleTestCase):
    def test_home_page_carries_the_single_setting_and_warning(self):
        page = self.client.http.get('/').text
        self.assertIn('data-idle-timeout="900"', page)
        self.assertIn('data-idle-warning="60"', page)
        self.assertIn('Oturumunuz hareketsizlik nedeniyle 1 dakika içinde kapanacak.', page)
        self.assertRegex(page, r'id="idle-continue"[^>]*>Devam et<')

    def test_shortened_check_changes_the_warning_text(self):
        env = {auth.IDLE_TIMEOUT_ENV: '120', auth.IDLE_WARNING_ENV: '30'}
        with patch.dict('os.environ', env):
            app = create_app(stub_engine, store=RecordingStore(), auth=True, secret_key=SECRET)
        client = Client(app)
        client.register()
        page = client.http.get('/').text
        self.assertIn('data-idle-timeout="120"', page)
        self.assertIn('30 saniye içinde kapanacak', page)

    def test_without_accounts_there_is_no_idle_timer(self):
        page = create_app(stub_engine).test_client().get('/').text
        self.assertNotIn('data-idle-timeout', page)

    def test_composer_hint_keeps_only_the_disclaimer(self):
        page = self.client.http.get('/').text
        self.assertNotIn('Enter ile gönder', page)
        self.assertNotIn('Shift + Enter', page)
        self.assertIn('MediSense AI kesin tanı koymaz.', page)
        # The mobile rule that hid the first hint span would now hide the disclaimer.
        self.assertNotIn('.composer-hint span:first-child', STYLE)

    def test_enter_still_sends_and_shift_enter_still_adds_a_line(self):
        handler = APP_JS[APP_JS.index('$("#message-input").addEventListener("keydown"'):][:400]
        self.assertIn('e.key === "Enter"', handler)
        self.assertIn('shiftKey', handler)


class FrontendTimerTests(unittest.TestCase):
    """Static checks of app.js; the timer's timing is verified by hand in the browser."""

    def idle_module(self):
        start = APP_JS.index('HAREKETSİZLİKTE OTOMATİK ÇIKIŞ')
        return APP_JS[start:APP_JS.index('UYGULAMAYI BAŞLAT', start)]

    def test_local_storage_gets_only_the_activity_timestamp(self):
        writes = re.findall(r'localStorage\.setItem\((.*?)\);', APP_JS)
        self.assertEqual(writes, ['KEY, String(localLast)'])
        self.assertIn('const KEY = "medisense.lastActivity";', APP_JS)
        self.assertIn('localLast = Date.now();', self.idle_module())
        # No other way of writing to localStorage exists in the chat page.
        uses = re.findall(r'localStorage\.(\w+)', APP_JS)
        self.assertEqual(set(uses), {'getItem', 'setItem'})
        self.assertNotRegex(APP_JS, r'localStorage\s*\[')
        self.assertNotIn('localStorage.removeItem', APP_JS)

    def test_session_storage_holds_no_chat_content(self):
        writes = re.findall(r'sessionStorage\.setItem\((.*?)\);', APP_JS)
        self.assertEqual(writes, ['SUMMARY_PREF_KEY, open ? "open" : "closed"'])

    def test_reading_user_activity_counts_with_throttle(self):
        module = self.idle_module()
        for event in ('pointerdown', 'keydown', 'submit', 'pointermove', 'scroll', 'wheel'):
            self.assertIn(f'"{event}"', module)
        self.assertIn('PASSIVE_THROTTLE = 5000', module)
        self.assertIn('/api/auth/activity', module)

    def test_tabs_share_activity_and_logout_clears_the_screen(self):
        module = self.idle_module()
        self.assertIn('Math.max(localLast, sharedLast())', module)
        self.assertIn('addEventListener("storage"', module)
        self.assertIn('reason: "idle"', module)
        self.assertIn('document.body.replaceChildren()', module)
        self.assertIn('window.location.replace("/login")', module)
        self.assertIn('event.persisted', APP_JS)
        self.assertNotIn('location.assign("/login")', APP_JS)


if __name__ == '__main__':
    unittest.main()
