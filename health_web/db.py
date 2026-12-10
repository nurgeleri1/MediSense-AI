"""PostgreSQL users and chat history for MediSense AI.

The password is never written in code: DATABASE_URL is read from a .env file
(python-dotenv) or the environment. Only the directly started application
(app.py __main__) creates a ChatStore; tests use in-memory fakes.

Stored data is health information (KVKK special category).
- Users: name, e-mail and an Argon2id password hash. No plain-text password.
- A user's conversations are kept until that user deletes them.
- Conversations created before accounts existed (user_id IS NULL) are never
  shown to any user, never assigned to anyone and never deleted automatically.
"""
from contextlib import contextmanager
from pathlib import Path
import json
import logging
import os
import sys
import uuid

log = logging.getLogger('medisense.db')
ROOT = Path(__file__).resolve().parent.parent
# Legacy browser-owned history (no accounts) listed this many days back.
RETENTION_DAYS = 30
HISTORY_LIMIT = 50

SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_sessions (
    id                  UUID PRIMARY KEY,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at            TIMESTAMPTZ,
    title               TEXT,
    status              TEXT,
    assessment_complete BOOLEAN NOT NULL DEFAULT FALSE,
    observations        JSONB NOT NULL DEFAULT '[]'::jsonb
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id          BIGSERIAL PRIMARY KEY,
    session_id  UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    text        TEXT NOT NULL,
    status      TEXT,
    payload     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (session_id, position)
);
CREATE INDEX IF NOT EXISTS chat_messages_session_idx ON chat_messages (session_id, position);
CREATE INDEX IF NOT EXISTS chat_sessions_updated_idx ON chat_sessions (updated_at DESC);
-- Browser history owner (pre-account sessions): SHA-256 of a random cookie.
ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS owner_hash TEXT;
CREATE INDEX IF NOT EXISTS chat_sessions_owner_idx ON chat_sessions (owner_hash, updated_at DESC);
-- Accounts. E-mail is unique case-insensitively; only an Argon2id hash is stored.
CREATE TABLE IF NOT EXISTS users (
    id             UUID PRIMARY KEY,
    name           TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100),
    email          TEXT NOT NULL CHECK (char_length(email) BETWEEN 3 AND 254),
    password_hash  TEXT NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at  TIMESTAMPTZ
);
CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_key ON users (lower(email));
-- Owner account; NULL for conversations created before accounts existed.
ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES users(id) ON DELETE CASCADE;
-- Conversation state (without messages) so an old chat can be resumed safely.
ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS state JSONB;
CREATE INDEX IF NOT EXISTS chat_sessions_user_idx ON chat_sessions (user_id, updated_at DESC);
-- KVKK explicit consent given at registration (server time + consented text version).
-- NULL for accounts created before consent was recorded.
ALTER TABLE users ADD COLUMN IF NOT EXISTS consent_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS consent_version TEXT;
-- Password reset: only the SHA-256 of the e-mailed token is stored; one use, 30 minutes.
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS password_reset_tokens_user_idx ON password_reset_tokens (user_id);
"""


class DuplicateEmail(Exception):
    """An account with this e-mail already exists."""


class NotOwner(Exception):
    """The conversation id exists but belongs to another owner."""


def load_env():
    """Read .env from the project root (or health_web/) without overriding real env vars."""
    from dotenv import load_dotenv
    for candidate in (ROOT / '.env', Path(__file__).resolve().parent / '.env'):
        if candidate.is_file():
            load_dotenv(candidate, override=False)
    return os.environ.get('DATABASE_URL')


def placeholder_password(url):
    return 'ŞİFRENİZ' in (url or '') or 'SIFRENIZ' in (url or '').upper()


def _json_safe(value):
    return json.loads(json.dumps(value, default=lambda o: list(o) if isinstance(o, (set, tuple)) else str(o)))


class ChatStore:
    def __init__(self, url):
        import psycopg2
        from psycopg2.extras import Json
        self._psycopg2 = psycopg2
        self._json = Json
        self.url = url

    def connect(self):
        return self._psycopg2.connect(self.url, connect_timeout=5)

    @contextmanager
    def _tx(self):
        """One transaction on a short-lived connection that is always closed."""
        conn = self.connect()
        try:
            with conn:
                with conn.cursor() as cur:
                    yield cur
        finally:
            conn.close()

    def init_schema(self):
        with self._tx() as cur:
            cur.execute(SCHEMA)

    def new_session_id(self):
        return str(uuid.uuid4())

    # ---------- users ----------
    @staticmethod
    def _user(row):
        return {'id': str(row[0]), 'name': row[1], 'email': row[2]} if row else None

    def create_user(self, name, email, password_hash, consent_version=None):
        """consent_version: KVKK text the user consented to; the time is the server's now()."""
        user_id = str(uuid.uuid4())
        try:
            with self._tx() as cur:
                cur.execute('INSERT INTO users (id, name, email, password_hash, consent_at, consent_version) '
                            'VALUES (%s, %s, %s, %s, CASE WHEN %s IS NULL THEN NULL ELSE now() END, %s) '
                            'RETURNING id, name, email',
                            (user_id, name, email, password_hash, consent_version, consent_version))
                return self._user(cur.fetchone())
        except self._psycopg2.errors.UniqueViolation:
            raise DuplicateEmail(email) from None

    def get_user_by_email(self, email):
        """(user dict, password hash) or (None, None)."""
        with self._tx() as cur:
            cur.execute('SELECT id, name, email, password_hash FROM users WHERE lower(email) = lower(%s)', (email,))
            row = cur.fetchone()
        return (self._user(row), row[3]) if row else (None, None)

    def get_user(self, user_id):
        with self._tx() as cur:
            cur.execute('SELECT id, name, email FROM users WHERE id = %s', (user_id,))
            return self._user(cur.fetchone())

    def record_login(self, user_id, new_hash=None):
        with self._tx() as cur:
            if new_hash:
                cur.execute('UPDATE users SET last_login_at = now(), password_hash = %s WHERE id = %s',
                            (new_hash, user_id))
            else:
                cur.execute('UPDATE users SET last_login_at = now() WHERE id = %s', (user_id,))

    def get_password_hash(self, user_id):
        """Stored Argon2id hash of this account, or None."""
        with self._tx() as cur:
            cur.execute('SELECT password_hash FROM users WHERE id = %s', (user_id,))
            row = cur.fetchone()
        return row[0] if row else None

    def delete_user(self, user_id):
        """Delete the account; its chats, messages and reset tokens go with it (ON DELETE CASCADE)."""
        with self._tx() as cur:
            cur.execute('DELETE FROM users WHERE id = %s', (user_id,))
            return cur.rowcount == 1

    # ---------- password reset ----------
    def create_reset_token(self, user_id, token_hash, minutes):
        """Store a new reset token (its hash only); earlier unused tokens of the account stop working."""
        with self._tx() as cur:
            cur.execute('UPDATE password_reset_tokens SET used_at = now() WHERE user_id = %s AND used_at IS NULL',
                        (user_id,))
            cur.execute('INSERT INTO password_reset_tokens (id, user_id, token_hash, expires_at) '
                        'VALUES (%s, %s, %s, now() + make_interval(mins => %s))',
                        (str(uuid.uuid4()), user_id, token_hash, int(minutes)))

    def reset_password(self, token_hash, password_hash):
        """In one transaction: use a valid (unused, unexpired) token and set the new password hash.

        Returns True on success, False when the token is unknown, used or expired. The token is
        marked used by the same UPDATE that checks it, so it cannot be used twice."""
        with self._tx() as cur:
            cur.execute('UPDATE password_reset_tokens SET used_at = now() '
                        'WHERE token_hash = %s AND used_at IS NULL AND expires_at > now() RETURNING user_id',
                        (token_hash,))
            row = cur.fetchone()
            if row is None:
                return False
            cur.execute('UPDATE users SET password_hash = %s WHERE id = %s', (password_hash, row[0]))
            return cur.rowcount == 1

    # ---------- conversations ----------
    def save_turn(self, session_id, chat, snapshot, start, owner=None, user_id=None):
        """Store messages chat['messages'][start:], the summary and the resumable state.

        user_id/owner are set only when the session is created; an existing id of
        another account is never updated (NotOwner)."""
        messages = chat.get('messages', [])
        title = next((m.get('text', '')[:120] for m in messages if m.get('role') == 'user'), None)
        state = _json_safe({k: v for k, v in chat.items() if k != 'messages'})
        with self._tx() as cur:
            cur.execute(
                """INSERT INTO chat_sessions (id, title, status, assessment_complete, observations,
                                              owner_hash, user_id, state)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (id) DO UPDATE SET updated_at = now(),
                       -- Keep an existing title: the automatic one never changes after the
                       -- first user message, and a user-chosen one must not be overwritten.
                       title = COALESCE(chat_sessions.title, EXCLUDED.title),
                       status = EXCLUDED.status, assessment_complete = EXCLUDED.assessment_complete,
                       observations = EXCLUDED.observations, state = EXCLUDED.state
                   WHERE chat_sessions.user_id IS NOT DISTINCT FROM EXCLUDED.user_id""",
                (session_id, title, snapshot.get('status'), bool(snapshot.get('assessment_complete')),
                 self._json(snapshot.get('observations', [])), owner, user_id, self._json(state)))
            if cur.rowcount == 0:
                raise NotOwner(session_id)
            for position in range(start, len(messages)):
                message = messages[position]
                if message.get('role') not in ('user', 'assistant'):
                    continue
                payload = {k: v for k, v in message.items() if k not in ('role', 'text', 'status')}
                cur.execute(
                    """INSERT INTO chat_messages (session_id, position, role, text, status, payload)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       ON CONFLICT (session_id, position) DO NOTHING""",
                    (session_id, position, message['role'], message.get('text', ''),
                     message.get('status'), self._json(_json_safe(payload))))

    def end_session(self, session_id):
        with self._tx() as cur:
            cur.execute('UPDATE chat_sessions SET ended_at = now() WHERE id = %s', (session_id,))

    @staticmethod
    def _iso(value):
        return value.isoformat() if value is not None else None

    def _summary(self, r):
        return {'id': str(r[0]), 'title': r[1] or 'Adsız sohbet', 'status': r[2],
                'assessment_complete': bool(r[3]), 'created_at': self._iso(r[4]),
                'updated_at': self._iso(r[5]), 'ended_at': self._iso(r[6]),
                'user_message_count': int(r[7])}

    _LIST = """SELECT s.id, s.title, s.status, s.assessment_complete, s.created_at, s.updated_at, s.ended_at,
                      (SELECT count(*) FROM chat_messages m WHERE m.session_id = s.id AND m.role = 'user')
               FROM chat_sessions s """

    def list_sessions(self, owner, limit=HISTORY_LIMIT, days=RETENTION_DAYS):
        """Legacy browser-owned sessions (no accounts), newest first."""
        if not owner:
            return []
        with self._tx() as cur:
            cur.execute(self._LIST + """WHERE s.owner_hash = %s AND s.user_id IS NULL
                                          AND s.updated_at >= now() - make_interval(days => %s)
                                        ORDER BY s.updated_at DESC LIMIT %s""", (owner, int(days), int(limit)))
            return [self._summary(r) for r in cur.fetchall()]

    def list_user_sessions(self, user_id, limit=HISTORY_LIMIT):
        """Only this account's sessions; ownerless legacy rows are never included."""
        if not user_id:
            return []
        with self._tx() as cur:
            cur.execute(self._LIST + 'WHERE s.user_id = %s ORDER BY s.updated_at DESC LIMIT %s',
                        (user_id, int(limit)))
            return [self._summary(r) for r in cur.fetchall()]

    def _get(self, column, owner, session_id, with_state=False):
        assert column in ('owner_hash', 'user_id')
        if not owner:
            return None
        extra = ' AND user_id IS NULL' if column == 'owner_hash' else ''
        with self._tx() as cur:
            cur.execute(f"""SELECT id, title, status, assessment_complete, observations, created_at,
                                   updated_at, ended_at, state
                            FROM chat_sessions WHERE id = %s AND {column} = %s{extra}""", (session_id, owner))
            row = cur.fetchone()
            if row is None:
                return None
            cur.execute("""SELECT position, role, text, status, payload FROM chat_messages
                           WHERE session_id = %s ORDER BY position""", (session_id,))
            messages, positions = [], []
            for position, role, text, status, payload in cur.fetchall():
                message = dict(payload) if isinstance(payload, dict) else {}
                message.update(role=role, text=text, status=status)
                messages.append(message)
                positions.append(position)
        result = {'id': str(row[0]), 'title': row[1] or 'Adsız sohbet', 'status': row[2],
                  'assessment_complete': bool(row[3]),
                  'observations': row[4] if isinstance(row[4], list) else [],
                  'created_at': self._iso(row[5]), 'updated_at': self._iso(row[6]),
                  'ended_at': self._iso(row[7]), 'messages': messages}
        if with_state:
            result['state'] = row[8] if isinstance(row[8], dict) else None
            result['positions'] = positions
        return result

    def get_session(self, owner, session_id):
        """Legacy browser-owned session, or None."""
        return self._get('owner_hash', owner, session_id)

    def get_user_session(self, user_id, session_id, with_state=False):
        """This account's session with all messages in order, or None (missing or not owned)."""
        return self._get('user_id', user_id, session_id, with_state)

    def delete_user_session(self, user_id, session_id):
        """Delete one owned session in one transaction; messages cascade. False if not owned."""
        if not user_id:
            return False
        with self._tx() as cur:
            cur.execute('DELETE FROM chat_sessions WHERE id = %s AND user_id = %s', (session_id, user_id))
            return cur.rowcount == 1

    def rename_user_session(self, user_id, session_id, title):
        """Set the title of one owned session; returns its summary, or None if not owned.

        updated_at is left unchanged so renaming does not reorder the history list."""
        if not user_id:
            return None
        with self._tx() as cur:
            cur.execute('UPDATE chat_sessions SET title = %s WHERE id = %s AND user_id = %s RETURNING id',
                        (title, session_id, user_id))
            if cur.fetchone() is None:
                return None
            cur.execute(self._LIST + 'WHERE s.id = %s AND s.user_id = %s', (session_id, user_id))
            return self._summary(cur.fetchone())


def store_from_env():
    """Return a ready ChatStore, or None with a logged reason (no automatic deletion)."""
    url = load_env()
    if not url:
        log.error('DATABASE_URL tanımlı değil; giriş ve sohbet geçmişi kullanılamaz.')
        return None
    if placeholder_password(url):
        log.error('.env içindeki DATABASE_URL şifresi doldurulmamış; giriş ve sohbet geçmişi kullanılamaz.')
        return None
    try:
        store = ChatStore(url)
        store.init_schema()
        log.info('PostgreSQL bağlantısı hazır; kullanıcı sohbetleri kullanıcı silene kadar saklanır.')
        return store
    except Exception as error:
        log.error('PostgreSQL bağlantısı kurulamadı: %s', type(error).__name__)
        return None


def main():
    """`python health_web/db.py`: test the connection and create missing tables/columns."""
    url = load_env()
    if not url:
        print('HATA: DATABASE_URL bulunamadı. Proje kökündeki .env dosyasını kontrol edin.')
        return 2
    if placeholder_password(url):
        print('HATA: .env içindeki DATABASE_URL şifresi hâlâ "ŞİFRENİZ". Gerçek şifreyi girin.')
        return 2
    try:
        store = ChatStore(url)
        with store._tx() as cur:
            cur.execute('SELECT version(), current_database(), current_user')
            version, database, user = cur.fetchone()
        store.init_schema()
        with store._tx() as cur:
            cur.execute("""SELECT table_name FROM information_schema.tables
                           WHERE table_schema = 'public' ORDER BY 1""")
            tables = [row[0] for row in cur.fetchall()]
            cur.execute('SELECT count(*), count(user_id) FROM chat_sessions')
            total, owned = cur.fetchone()
    except Exception as error:
        message = str(error).strip().splitlines()[0] if str(error).strip() else type(error).__name__
        print(f'HATA: PostgreSQL bağlantısı başarısız ({type(error).__name__}): {message}')
        return 1
    print(f'Bağlantı başarılı: {version.split(",")[0]}')
    print(f'Veritabanı: {database} | Kullanıcı: {user}')
    print(f'Tablolar: {", ".join(tables)}')
    print(f'Sohbet oturumu: {total} (hesaba bağlı: {owned}, hesapsız eski kayıt: {total - owned})')
    print('Otomatik silme yok: kullanıcı sohbetleri kullanıcı silene kadar, eski kayıtlar süresiz saklanır.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
