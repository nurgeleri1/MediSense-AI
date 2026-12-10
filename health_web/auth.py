"""Account rules for MediSense AI: Argon2id hashing, input validation, login throttling.

No plain-text password is stored or logged. Error messages are in Turkish and
safe to show; login failures never reveal whether the e-mail exists.
"""
import hashlib
import re
import secrets
import threading
import time
from datetime import timedelta
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# argon2-cffi defaults to Argon2id with RFC 9106 low-memory parameters.
_hasher = PasswordHasher()
# Verified when the e-mail does not exist, so timing does not reveal accounts.
_DUMMY_HASH = _hasher.hash('medisense-dummy-password-1')

EMAIL = re.compile(r'^[^@\s]{1,64}@[^@\s]{1,189}\.[^@\s.]{2,}$')
PASSWORD_MIN, PASSWORD_MAX = 10, 128
LOGIN_FAILED = 'E-posta veya şifre hatalı.'
TOO_MANY = 'Çok fazla başarısız deneme yapıldı. Lütfen 15 dakika sonra tekrar deneyin.'

# Absolute session length. "E-postamı hatırla" no longer extends it: it only keeps the
# e-mail address in its own cookie (REMEMBER_EMAIL_COOKIE) to prefill the login form.
SESSION_LIFETIME = timedelta(hours=12)
REMEMBER_EMAIL_COOKIE = 'medisense_email'
REMEMBER_EMAIL_AGE = timedelta(days=30)

# Inactivity logout: the single setting for every session. The page warns IDLE_WARNING
# before the end. For a manual browser check the length can be shortened for one run with
# environment variables (see idle_settings); nothing shorter is written in the code.
IDLE_TIMEOUT = timedelta(minutes=15)
IDLE_WARNING = timedelta(minutes=1)
IDLE_TIMEOUT_ENV = 'MEDISENSE_IDLE_TIMEOUT_SECONDS'
IDLE_WARNING_ENV = 'MEDISENSE_IDLE_WARNING_SECONDS'
IDLE_LOGOUT_NOTICE = 'Oturumunuz hareketsizlik nedeniyle kapatıldı.'

# KVKK consent: the register request must carry consent=true and this text version.
# The text is still a placeholder draft (see templates/auth.html); bump the version
# whenever the Aydınlatma Metni changes so stored consents stay attributable.
CONSENT_VERSION = 'kvkk-v0-draft'
CONSENT_REQUIRED = 'Hesap oluşturmak için Aydınlatma Metni’ni okuyup açık rıza vermeniz gerekiyor.'
CONSENT_OUTDATED = 'Onay metni güncellenmiş olabilir. Sayfayı yenileyip metni tekrar onaylayın.'

# Single switch for unfinished login-screen features (TR/EN selector). The "Şifremi unuttum"
# link is always shown since the reset API exists (2026-12-09).
SHOW_UNFINISHED_AUTH_FEATURES = False

# Password reset (2026-12-09). The same answer is given whether or not the e-mail has an
# account. The link is valid RESET_TOKEN_TTL and once; only the token's SHA-256 is stored.
RESET_TOKEN_TTL = timedelta(minutes=30)
FORGOT_SENT = ('Bu e-posta adresiyle kayıtlı bir hesap varsa şifre sıfırlama bağlantısı gönderildi. '
               'Bağlantı 30 dakika geçerlidir ve bir kez kullanılabilir.')
FORGOT_TOO_MANY = 'Çok fazla sıfırlama isteği gönderildi. Lütfen 15 dakika sonra tekrar deneyin.'
RESET_INVALID = 'Bu sıfırlama bağlantısı geçersiz, kullanılmış veya süresi dolmuş. Yeni bir bağlantı isteyin.'
RESET_DONE = 'Şifreniz değiştirildi. Yeni şifrenizle giriş yapabilirsiniz.'
RESET_TOKEN = re.compile(r'^[A-Za-z0-9_-]{43}$')
# Account deletion (2026-12-09): the password is asked again.
DELETE_WRONG_PASSWORD = 'Şifre hatalı. Hesabınız silinmedi.'
ACCOUNT_DELETED = 'Hesabınız, tüm sohbetleriniz ve mesajlarınız kalıcı olarak silindi.'

# Roles and account status (2026-12-10). An administrator sees counts and a masked account
# list only; no endpoint returns chat content, names or health information to them.
ADMIN_ROLE = 'admin'
ACCOUNT_DISABLED = 'Hesabınız devre dışı bırakılmış.'
ADMIN_ONLY = 'Bu işlem için yönetici yetkisi gerekiyor.'
LAST_ADMIN = 'Son aktif yönetici hesabı devre dışı bırakılamaz veya silinemez.'
SELF_STATUS = 'Kendi hesabınızın durumunu değiştiremezsiniz.'


def mask_email(email):
    """'nur@example.com' -> 'n***@example.com': first character of the name part, full domain."""
    local, _, domain = (email or '').partition('@')
    return f'{local[:1]}***@{domain}' if local and domain else '***'


def session_expired(login_at, now=None):
    """True when a login is older than SESSION_LIFETIME. A session without a login time
    (issued before this rule existed) is treated as expired: the user logs in again."""
    if not isinstance(login_at, (int, float)):
        return True
    now = time.time() if now is None else now
    return now - login_at > SESSION_LIFETIME.total_seconds()


def idle_settings(environ=None):
    """Seconds for the inactivity logout: timeout, warning, heartbeat and server grace.

    Defaults come from IDLE_TIMEOUT/IDLE_WARNING. The two environment variables are only
    for a temporary manual check (e.g. 120 and 30); invalid values fall back to the
    defaults. The page reports activity to the server at most every `heartbeat` seconds,
    so the server waits `grace` seconds longer than the page before it ends a session."""
    environ = {} if environ is None else environ
    timeout = int(IDLE_TIMEOUT.total_seconds())
    warning = int(IDLE_WARNING.total_seconds())
    try:
        custom_timeout = int(environ.get(IDLE_TIMEOUT_ENV) or 0)
        custom_warning = int(environ.get(IDLE_WARNING_ENV) or 0)
    except ValueError:
        custom_timeout = custom_warning = 0
    if custom_timeout >= 30:
        timeout = custom_timeout
        warning = min(warning, timeout // 2)
    if 5 <= custom_warning < timeout:
        warning = custom_warning
    heartbeat = max(10, min(60, timeout // 4))
    return {'timeout': timeout, 'warning': warning, 'heartbeat': heartbeat, 'grace': heartbeat + 15}


def idle_expired(last_active, timeout_with_grace, now=None):
    """True when the last recorded activity is older than the allowed idle time. A session
    without an activity time (issued before this rule existed) is treated as expired."""
    if not isinstance(last_active, (int, float)):
        return True
    now = time.time() if now is None else now
    return now - last_active > timeout_with_grace


def remembered_email(value):
    """The e-mail kept by "E-postamı hatırla", or '' when the cookie is missing or invalid."""
    email = normalize_email(value)
    return email if len(email) <= 254 and EMAIL.match(email) else ''


def hash_password(password):
    return _hasher.hash(password)


def verify_password(stored_hash, password):
    """(ok, new_hash_or_None). A missing account still costs one verification."""
    try:
        _hasher.verify(stored_hash or _DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False, None
    if not stored_hash:
        return False, None
    return True, (_hasher.hash(password) if _hasher.check_needs_rehash(stored_hash) else None)


def new_reset_token():
    """(token for the e-mail link, SHA-256 hex stored in the database)."""
    token = secrets.token_urlsafe(32)
    return token, reset_token_hash(token)


def reset_token_hash(token):
    return hashlib.sha256(token.encode('ascii')).hexdigest()


def password_problem(password, confirm):
    """The registration password rules; {'field', 'error'} or None. Shared by register and reset."""
    if len(password) < PASSWORD_MIN:
        return {'field': 'password', 'error': f'Şifre en az {PASSWORD_MIN} karakter olmalı.'}
    if len(password) > PASSWORD_MAX:
        return {'field': 'password', 'error': f'Şifre en fazla {PASSWORD_MAX} karakter olabilir.'}
    if not re.search(r'[^\W\d_]', password) or not re.search(r'\d', password):
        return {'field': 'password', 'error': 'Şifre en az bir harf ve bir rakam içermeli.'}
    if password != confirm:
        return {'field': 'password_confirm', 'error': 'Şifreler birbiriyle aynı değil.'}
    return None


def normalize_email(value):
    return value.strip().lower() if isinstance(value, str) else ''


def validate_registration(body):
    """(clean dict, None) or (None, {'field': ..., 'error': ...})."""
    if not isinstance(body, dict):
        return None, {'field': None, 'error': 'Geçerli bir form gönderin.'}
    name = body.get('name') if isinstance(body.get('name'), str) else ''
    name = re.sub(r'\s+', ' ', name).strip()
    email = normalize_email(body.get('email'))
    password = body.get('password') if isinstance(body.get('password'), str) else ''
    confirm = body.get('password_confirm') if isinstance(body.get('password_confirm'), str) else ''
    if not name:
        return None, {'field': 'name', 'error': 'Adınızı yazın.'}
    if len(name) > 100:
        return None, {'field': 'name', 'error': 'Ad en fazla 100 karakter olabilir.'}
    if not email:
        return None, {'field': 'email', 'error': 'E-posta adresinizi yazın.'}
    if len(email) > 254 or not EMAIL.match(email):
        return None, {'field': 'email', 'error': 'Geçerli bir e-posta adresi yazın (ornek@alan.com).'}
    problem = password_problem(password, confirm)
    if problem:
        return None, problem
    if body.get('consent') is not True:
        return None, {'field': 'consent', 'error': CONSENT_REQUIRED}
    if body.get('consent_version') != CONSENT_VERSION:
        return None, {'field': 'consent', 'error': CONSENT_OUTDATED}
    return {'name': name, 'email': email, 'password': password, 'consent_version': CONSENT_VERSION}, None


def validate_login(body):
    if not isinstance(body, dict):
        return None, {'field': None, 'error': 'Geçerli bir form gönderin.'}
    email = normalize_email(body.get('email'))
    password = body.get('password') if isinstance(body.get('password'), str) else ''
    if not email:
        return None, {'field': 'email', 'error': 'E-posta adresinizi yazın.'}
    if not password:
        return None, {'field': 'password', 'error': 'Şifrenizi yazın.'}
    if len(email) > 254 or len(password) > PASSWORD_MAX:
        return None, {'field': None, 'error': LOGIN_FAILED}
    # Only an explicit JSON true keeps the e-mail for the next login; it never changes
    # how long the session lasts.
    return {'email': email, 'password': password, 'remember': body.get('remember') is True}, None


def validate_forgot(body):
    if not isinstance(body, dict):
        return None, {'field': None, 'error': 'Geçerli bir form gönderin.'}
    email = normalize_email(body.get('email'))
    if not email:
        return None, {'field': 'email', 'error': 'E-posta adresinizi yazın.'}
    if len(email) > 254 or not EMAIL.match(email):
        return None, {'field': 'email', 'error': 'Geçerli bir e-posta adresi yazın (ornek@alan.com).'}
    return {'email': email}, None


def validate_reset(body):
    """Token from the link plus a new password under the registration rules."""
    if not isinstance(body, dict):
        return None, {'field': None, 'error': 'Geçerli bir form gönderin.'}
    token = body.get('token') if isinstance(body.get('token'), str) else ''
    password = body.get('password') if isinstance(body.get('password'), str) else ''
    confirm = body.get('password_confirm') if isinstance(body.get('password_confirm'), str) else ''
    if not RESET_TOKEN.match(token):
        return None, {'field': None, 'error': RESET_INVALID}
    problem = password_problem(password, confirm)
    if problem:
        return None, problem
    return {'token': token, 'password': password}, None


class LoginThrottle:
    """Failed logins per (ip, e-mail) and per ip in a sliding window (process memory)."""

    def __init__(self, per_account=5, per_ip=20, window=15 * 60, clock=time.monotonic):
        self.per_account, self.per_ip, self.window, self.clock = per_account, per_ip, window, clock
        self._failures = {}
        self._lock = threading.Lock()

    def _recent(self, key, now):
        items = [t for t in self._failures.get(key, []) if now - t < self.window]
        if items:
            self._failures[key] = items
        else:
            self._failures.pop(key, None)
        return items

    def blocked(self, ip, email):
        with self._lock:
            now = self.clock()
            return (len(self._recent(('acct', ip, email), now)) >= self.per_account or
                    len(self._recent(('ip', ip), now)) >= self.per_ip)

    def failed(self, ip, email):
        with self._lock:
            now = self.clock()
            for key in (('acct', ip, email), ('ip', ip)):
                self._failures.setdefault(key, []).append(now)

    def succeeded(self, ip, email):
        with self._lock:
            self._failures.pop(('acct', ip, email), None)
