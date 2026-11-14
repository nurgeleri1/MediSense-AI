"""Optional PostgreSQL chat history for MediSense AI.

The password is never written in code: DATABASE_URL is read from a .env file
(python-dotenv) or the environment. Persistence is opt-in: only the directly
started application (app.py __main__) creates a ChatStore. Tests and imports of
create_app() never connect to the database.

Stored data is health information (KVKK special category). The browser
session cookie id is never stored; each conversation gets its own random id.
"""
from pathlib import Path
import json
import logging
import os
import sys
import uuid

log = logging.getLogger('medisense.db')
ROOT = Path(__file__).resolve().parent.parent
# Conversations whose last activity is older than this are deleted at app start.
RETENTION_DAYS = 30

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
"""


def load_env():
    """Read .env from the project root (or health_web/) without overriding real env vars."""
    from dotenv import load_dotenv
    for candidate in (ROOT / '.env', Path(__file__).resolve().parent / '.env'):
        if candidate.is_file():
            load_dotenv(candidate, override=False)
    return os.environ.get('DATABASE_URL')


def placeholder_password(url):
    return 'ŞİFRENİZ' in (url or '') or 'SIFRENIZ' in (url or '').upper()


class ChatStore:
    def __init__(self, url):
        import psycopg2
        from psycopg2.extras import Json
        self._psycopg2 = psycopg2
        self._json = Json
        self.url = url

    def connect(self):
        return self._psycopg2.connect(self.url, connect_timeout=5)

    def init_schema(self):
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(SCHEMA)

    def purge_expired(self, days=RETENTION_DAYS):
        """Delete sessions inactive for `days` days; their messages cascade. Returns count."""
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM chat_sessions WHERE updated_at < now() - make_interval(days => %s)",
                        (int(days),))
            return cur.rowcount

    def new_session_id(self):
        return str(uuid.uuid4())

    def save_turn(self, session_id, chat, snapshot, start):
        """Store messages chat['messages'][start:] and the session summary."""
        messages = chat.get('messages', [])
        title = next((m.get('text', '')[:120] for m in messages if m.get('role') == 'user'), None)
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO chat_sessions (id, title, status, assessment_complete, observations)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (id) DO UPDATE SET updated_at = now(), title = EXCLUDED.title,
                       status = EXCLUDED.status, assessment_complete = EXCLUDED.assessment_complete,
                       observations = EXCLUDED.observations""",
                (session_id, title, snapshot.get('status'), bool(snapshot.get('assessment_complete')),
                 self._json(snapshot.get('observations', []))))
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
                     message.get('status'), self._json(json.loads(json.dumps(payload, default=str)))))

    def end_session(self, session_id):
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute('UPDATE chat_sessions SET ended_at = now() WHERE id = %s', (session_id,))


def store_from_env():
    """Return a ready ChatStore, or None (history disabled) with a logged reason."""
    url = load_env()
    if not url:
        log.warning('DATABASE_URL tanımlı değil; sohbet geçmişi kaydedilmeyecek.')
        return None
    if placeholder_password(url):
        log.warning('.env içindeki DATABASE_URL şifresi doldurulmamış; sohbet geçmişi kaydedilmeyecek.')
        return None
    try:
        store = ChatStore(url)
        store.init_schema()
        removed = store.purge_expired()
        log.info('Sohbet geçmişi etkin; %s günden eski %s oturum silindi.', RETENTION_DAYS, removed)
        return store
    except Exception as error:  # Chat keeps working in memory if the database is unavailable.
        log.error('PostgreSQL bağlantısı kurulamadı; sohbet geçmişi kaydedilmeyecek: %s', type(error).__name__)
        return None


def main():
    """`python health_web/db.py`: test the connection and create the tables."""
    url = load_env()
    if not url:
        print('HATA: DATABASE_URL bulunamadı. Proje kökündeki .env dosyasını kontrol edin.')
        return 2
    if placeholder_password(url):
        print('HATA: .env içindeki DATABASE_URL şifresi hâlâ "ŞİFRENİZ". Gerçek şifreyi girin.')
        return 2
    try:
        store = ChatStore(url)
        with store.connect() as conn, conn.cursor() as cur:
            cur.execute('SELECT version(), current_database(), current_user')
            version, database, user = cur.fetchone()
        store.init_schema()
        removed = store.purge_expired()
        with store.connect() as conn, conn.cursor() as cur:
            cur.execute("""SELECT table_name FROM information_schema.tables
                           WHERE table_schema = 'public' AND table_name LIKE 'chat_%%' ORDER BY 1""")
            tables = [row[0] for row in cur.fetchall()]
    except Exception as error:
        message = str(error).strip().splitlines()[0] if str(error).strip() else type(error).__name__
        print(f'HATA: PostgreSQL bağlantısı başarısız ({type(error).__name__}): {message}')
        return 1
    print(f'Bağlantı başarılı: {version.split(",")[0]}')
    print(f'Veritabanı: {database} | Kullanıcı: {user}')
    print(f'Tablolar: {", ".join(tables)}')
    print(f'Saklama süresi: {RETENTION_DAYS} gün; silinen eski oturum: {removed}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
