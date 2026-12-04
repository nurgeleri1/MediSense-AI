"""Account rules for MediSense AI: Argon2id hashing, input validation, login throttling.

No plain-text password is stored or logged. Error messages are in Turkish and
safe to show; login failures never reveal whether the e-mail exists.
"""
import re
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

# Session length: "Beni hatırla" keeps the login for 30 days, otherwise 12 hours.
SESSION_LIFETIME = timedelta(hours=12)
REMEMBER_LIFETIME = timedelta(days=30)

# KVKK consent: the register request must carry consent=true and this text version.
# The text is still a placeholder draft (see templates/auth.html); bump the version
# whenever the Aydınlatma Metni changes so stored consents stay attributable.
CONSENT_VERSION = 'kvkk-v0-draft'
CONSENT_REQUIRED = 'Hesap oluşturmak için Aydınlatma Metni’ni okuyup açık rıza vermeniz gerekiyor.'
CONSENT_OUTDATED = 'Onay metni güncellenmiş olabilir. Sayfayı yenileyip metni tekrar onaylayın.'

# Single switch for unfinished login-screen features (password reset link, TR/EN
# selector). Their code stays in place; /forgot-password still exists but is not linked.
SHOW_UNFINISHED_AUTH_FEATURES = False


def session_lifetime(remember):
    return REMEMBER_LIFETIME if remember else SESSION_LIFETIME


def session_expired(login_at, remember, now=None):
    """True when a login is older than its lifetime. A session without a login time
    (issued before this rule existed) is treated as expired: the user logs in again."""
    if not isinstance(login_at, (int, float)):
        return True
    now = time.time() if now is None else now
    return now - login_at > session_lifetime(remember).total_seconds()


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
    if len(password) < PASSWORD_MIN:
        return None, {'field': 'password', 'error': f'Şifre en az {PASSWORD_MIN} karakter olmalı.'}
    if len(password) > PASSWORD_MAX:
        return None, {'field': 'password', 'error': f'Şifre en fazla {PASSWORD_MAX} karakter olabilir.'}
    if not re.search(r'[^\W\d_]', password) or not re.search(r'\d', password):
        return None, {'field': 'password', 'error': 'Şifre en az bir harf ve bir rakam içermeli.'}
    if password != confirm:
        return None, {'field': 'password_confirm', 'error': 'Şifreler birbiriyle aynı değil.'}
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
    # Only an explicit JSON true counts; anything else keeps the 12-hour session.
    return {'email': email, 'password': password, 'remember': body.get('remember') is True}, None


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
