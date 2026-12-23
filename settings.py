import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent
DATA_DIR=Path(os.getenv('CIVICAI_DATA_DIR') or str(BASE_DIR))
DATA_DIR.mkdir(parents=True,exist_ok=True)
DEBUG=os.getenv('DJANGO_DEBUG','1')=='1'
SECRET_KEY=os.getenv('SECRET_KEY') or ('local-development-only-change-me' if DEBUG else '')
ALLOWED_HOSTS=os.getenv('ALLOWED_HOSTS','localhost,127.0.0.1').split(',')
ROOT_URLCONF='urls'
INSTALLED_APPS=['operations','django.contrib.contenttypes','django.contrib.auth','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','operations.middleware.ResponseSafety','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':Path(os.getenv('CIVICAI_DATA_DIR') or str(BASE_DIR))/'django.sqlite3'}}
TEMPLATES=[{'BACKEND':'django.template.backends.jinja2.Jinja2','DIRS':[BASE_DIR/'templates'],'APP_DIRS':False,'OPTIONS':{'environment':'jinja_env.environment'}}]
STATIC_URL='/static/'
STATICFILES_DIRS=[BASE_DIR/'static']
STATIC_ROOT=BASE_DIR/'staticfiles'
SESSION_COOKIE_SECURE=not DEBUG
CSRF_COOKIE_SECURE=not DEBUG
SECURE_SSL_REDIRECT=not DEBUG
X_FRAME_OPTIONS='DENY'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
DATA_UPLOAD_MAX_MEMORY_SIZE=17*1024*1024
FILE_UPLOAD_MAX_MEMORY_SIZE=2*1024*1024
EMAIL_BACKEND=os.getenv('EMAIL_BACKEND','django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST=os.getenv('EMAIL_HOST','smtp.gmail.com')
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=os.getenv('EMAIL_HOST_USER','')
EMAIL_HOST_PASSWORD=os.getenv('EMAIL_HOST_PASSWORD','')
DEFAULT_FROM_EMAIL=EMAIL_HOST_USER or 'civicai@example.invalid'
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_AGE=1800
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_HSTS_SECONDS=0 if DEBUG else 31536000
SECURE_REFERRER_POLICY='same-origin'
if not DEBUG and len(SECRET_KEY)<50:
    raise RuntimeError('Production SECRET_KEY must be at least 50 characters')

CSRF_TRUSTED_ORIGINS=[x for x in os.getenv('CSRF_TRUSTED_ORIGINS','').split(',') if x]
if os.getenv('RENDER_EXTERNAL_HOSTNAME'):
    ALLOWED_HOSTS.append(os.environ['RENDER_EXTERNAL_HOSTNAME'])
    CSRF_TRUSTED_ORIGINS.append('https://'+os.environ['RENDER_EXTERNAL_HOSTNAME'])
if os.getenv('TRUST_PROXY','0')=='1':
    SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
CACHES={'default':{'BACKEND':'django.core.cache.backends.db.DatabaseCache','LOCATION':'civicai_cache'}}
EMAIL_TIMEOUT=10
if not DEBUG and os.getenv('DEMO_MODE','false').lower()=='true':
    raise RuntimeError('Demo accounts are forbidden in production')

# SQLite for local development; PostgreSQL is the production target.
from urllib.parse import urlparse, unquote
if os.getenv('DATABASE_URL'):
    u = urlparse(os.environ['DATABASE_URL'])
    if u.scheme not in ('postgres','postgresql'):
        raise RuntimeError('DATABASE_URL must be PostgreSQL')
    DATABASES['default'] = {'ENGINE':'django.db.backends.postgresql','NAME':unquote(u.path.lstrip('/')),'USER':unquote(u.username or ''),'PASSWORD':unquote(u.password or ''),'HOST':u.hostname,'PORT':u.port or 5432,'CONN_MAX_AGE':60,'OPTIONS':{'sslmode':os.getenv('PGSSLMODE','prefer')}}
else:
    DATABASES['default']['OPTIONS']={'timeout':20,'transaction_mode':'IMMEDIATE'}
DATABASES['default']['ATOMIC_REQUESTS']=True
MEDIA_ROOT=DATA_DIR/'private_media'
USE_TZ=True
TIME_ZONE='Asia/Kolkata'
SECURE_REDIRECT_EXEMPT=[r'^healthz$',r'^readyz$']
EMAIL_BACKEND=os.getenv('EMAIL_BACKEND') or ('django.core.mail.backends.locmem.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend')
