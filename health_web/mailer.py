"""Password-reset e-mail for MediSense AI (2026-12-09).

SMTP settings come from .env (python-dotenv) or the environment:
  SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASSWORD, SMTP_FROM (default SMTP_USER),
  SMTP_SECURITY: starttls (default), ssl (port 465) or none.
Without SMTP_HOST (development mode) no e-mail is sent: the reset link is printed to the server
terminal only. The link is never written to the log file or returned to the browser.
"""
from email.message import EmailMessage
import os
import smtplib
import sys

SUBJECT = 'MediSense AI - şifre sıfırlama'


def smtp_settings(environ=None):
    """SMTP settings, or None when SMTP_HOST is not set (development mode)."""
    env = os.environ if environ is None else environ
    host = (env.get('SMTP_HOST') or '').strip()
    if not host:
        return None
    security = (env.get('SMTP_SECURITY') or 'starttls').strip().lower()
    default_port = 465 if security == 'ssl' else 587
    try:
        port = int(env.get('SMTP_PORT') or default_port)
    except ValueError:
        port = default_port
    user = (env.get('SMTP_USER') or '').strip()
    return {'host': host, 'port': port, 'user': user, 'password': env.get('SMTP_PASSWORD') or '',
            'sender': (env.get('SMTP_FROM') or user).strip(), 'security': security}


def reset_message(to, link, minutes):
    message = EmailMessage()
    message['Subject'] = SUBJECT
    message['To'] = to
    message.set_content(
        'Merhaba,\n\n'
        'MediSense AI hesabınız için şifre sıfırlama isteği aldık. Yeni şifre belirlemek için '
        f'aşağıdaki bağlantıyı açın. Bağlantı {minutes} dakika geçerlidir ve bir kez kullanılabilir.\n\n'
        f'{link}\n\n'
        'Bu isteği siz yapmadıysanız bu e-postayı yok sayabilirsiniz; şifreniz değişmez.\n')
    return message


def send_reset_link(to, link, minutes, environ=None, out=None):
    """Send the reset link. Returns 'smtp' or 'console' (development mode)."""
    settings = smtp_settings(environ)
    if settings is None:
        out = out or sys.stdout
        print(f'[MediSense geliştirme modu] SMTP ayarı yok; e-posta gönderilmedi. '
              f'Şifre sıfırlama bağlantısı ({to}): {link}', file=out, flush=True)
        return 'console'
    message = reset_message(to, link, minutes)
    message['From'] = settings['sender']
    if settings['security'] == 'ssl':
        server = smtplib.SMTP_SSL(settings['host'], settings['port'], timeout=15)
    else:
        server = smtplib.SMTP(settings['host'], settings['port'], timeout=15)
    with server:
        if settings['security'] == 'starttls':
            server.starttls()
        if settings['user']:
            server.login(settings['user'], settings['password'])
        server.send_message(message)
    return 'smtp'
