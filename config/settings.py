import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
ON_VERCEL = os.environ.get("VERCEL") == "1"
DEBUG = not ON_VERCEL and os.environ.get("DJANGO_DEBUG", "1") == "1"
DEMO_MODE = os.environ.get("STEGO_DEMO") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if ON_VERCEL and not DEMO_MODE:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY for the Vercel deployment.")
    # The public demo has no accounts or signed session data.
    SECRET_KEY = get_random_secret_key() if DEMO_MODE else "local-development-key-for-steganography"

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
if ON_VERCEL:
    ALLOWED_HOSTS.append(".vercel.app")
ALLOWED_HOSTS += os.environ.get("DJANGO_ALLOWED_HOSTS", "").split()

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = ["django.contrib.staticfiles", "studio"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
}]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
database_url = os.environ.get("DATABASE_URL")
if database_url:
    DATABASES["default"] = dj_database_url.parse(database_url, conn_max_age=0)
elif ON_VERCEL and not DEMO_MODE:
    raise ImproperlyConfigured("Connect PostgreSQL and set DATABASE_URL on Vercel.")

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 32_768
DATA_UPLOAD_MAX_NUMBER_FILES = 1
FILE_UPLOAD_MAX_MEMORY_SIZE = 4_100_000

if ON_VERCEL:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    CSRF_COOKIE_SECURE = True
