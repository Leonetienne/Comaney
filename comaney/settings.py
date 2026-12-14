import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DEBUG", "").upper() == "TRUE"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-secret-key-change-in-production"
    else:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set in production (DEBUG is not True).")

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
if not ALLOWED_HOSTS:
    # Wildcard is opt-in for local dev only; in production ALLOWED_HOSTS must be configured.
    ALLOWED_HOSTS = ["*"] if DEBUG else []

CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

if not DEBUG:
    # This app is always deployed behind a reverse proxy that terminates TLS and
    # forwards plain HTTP to Gunicorn. It therefore never enforces or redirects to
    # HTTPS itself: HTTP->HTTPS redirection and HSTS are the proxy's responsibility.
    # We still mark the auth cookies Secure because the public edge (browser <->
    # proxy) is always HTTPS, so the cookies must never travel over plaintext.
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "feusers",
    "budget",
    "buddies",
    "mcp_server",
    "api",
]

MIDDLEWARE = [
    "comaney.middleware.AppErrorHeaderMiddleware",
    "comaney.middleware.SystemMisconfiguredMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "comaney.middleware.LastSeenMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# the E-<hex> line matches the X-App-Error-Id header of the failed response
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"stderr": {"class": "logging.StreamHandler"}},
    "loggers": {
        "comaney.errors": {"handlers": ["stderr"], "level": "ERROR", "propagate": False},
    },
}

ROOT_URLCONF = "comaney.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "feusers.context_processors.current_feuser",
                "comaney.public_pages.context_processor",
            ],
        },
    },
]

WSGI_APPLICATION = "comaney.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("DB_NAME", "comaney"),
        "USER": os.environ.get("DB_USER", "comaney"),
        "PASSWORD": os.environ.get("DB_PASSWORD", "comaney"),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    }
}

# Shared cache backend. Backs the brute-force rate limiter (feusers/rate_limit.py)
# so attempt counters are shared across all Gunicorn workers instead of living in
# each worker's memory. The DB cache backend reuses the existing MariaDB, so no
# extra service is needed; the "comaney_cache" table is created by a migration.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "comaney_cache",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SYSTEM_MISCONFIGURED = False
SYSTEM_MISCONFIGURED_MSG = ""

DATA_DIR = BASE_DIR / "data"
MEDIA_ROOT = DATA_DIR / "media"

if not DATA_DIR.is_dir():
    SYSTEM_MISCONFIGURED = True
    SYSTEM_MISCONFIGURED_MSG = (
        "The /data directory is not mounted. "
        "Mount a persistent volume at /app/data (e.g. comaney_data:/app/data in docker-compose.yml)."
    )
else:
    MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

DISABLE_EMAILING = os.environ.get("DISABLE_EMAILING", "").upper() in ("1", "TRUE", "YES")

if DISABLE_EMAILING:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
elif not os.environ.get("EMAIL_HOST") or not os.environ.get("EMAIL_PORT"):
    if not SYSTEM_MISCONFIGURED:
        SYSTEM_MISCONFIGURED = True
        SYSTEM_MISCONFIGURED_MSG = "Email is not configured. Set EMAIL_HOST and EMAIL_PORT, or set DISABLE_EMAILING=true to run without email."
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 1025))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "").upper() == "TRUE"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@comaney.local")

SITE_URL = os.environ.get("SITE_URL", "http://localhost:8080")

ENABLE_REGISTRATION = os.environ.get("ENABLE_REGISTRATION", "").upper() == "TRUE"

ENABLE_DEMO_USERS   = os.environ.get("ENABLE_DEMO_USERS", "").upper() == "TRUE"
DEMO_USER_EMAIL     = os.environ.get("DEMO_USER_EMAIL", "")
DEMO_USER_PASSWORD  = os.environ.get("DEMO_USER_PASSWORD", "")
DEMO_USER_AI_BUDGET = int(os.environ.get("DEMO_USER_AI_BUDGET", "0") or "0")  # cents; 0 = use global limit

AI_TRIAL_USAGE_LIMIT  = float(os.environ.get("AI_TRIAL_USAGE_LIMIT", "0"))  # cents
AI_TRIAL_DISABLED_FLAG = os.environ.get("AI_TRIAL_DISABLED_FLAG", str(BASE_DIR / "ai_trial_disabled.flag"))
# admin email whenever an AI response needed the JSON-repair call; default on
AI_NOTIFY_ADMIN_JSON_REPAIR = os.environ.get("AI_NOTIFY_ADMIN_JSON_REPAIR", "TRUE").upper() in ("1", "TRUE", "YES")

# AI_PROVIDER picks one file in ai_providers/; unset or "none" = no AI.
# Django-free, see ai_providers.resolve_ai_provider for every rule.
import ai_providers  # noqa: E402

_ai_provider, _ai_provider_error = ai_providers.resolve_ai_provider(os.environ)
ai_providers.set_provider(_ai_provider)
if _ai_provider_error and not SYSTEM_MISCONFIGURED:
    SYSTEM_MISCONFIGURED = True
    SYSTEM_MISCONFIGURED_MSG = _ai_provider_error

import logging  # noqa: E402

from budget.ai_availability import unlimited_shared_warning  # noqa: E402

_unlimited_warning = unlimited_shared_warning(
    bool(_ai_provider and _ai_provider.has_shared_access()), AI_TRIAL_USAGE_LIMIT,
)
if _unlimited_warning:
    logging.getLogger("comaney.settings").warning(_unlimited_warning)

ADMIN_NOTIFICATION_EMAIL = os.environ.get("ADMIN_NOTIFICATION_EMAIL", "")

YUBICO_CLIENT_ID  = os.environ.get("YUBICO_CLIENT_ID", "")
YUBICO_SECRET_KEY = os.environ.get("YUBICO_SECRET_KEY", "")
YUBICO_SERVER     = os.environ.get("YUBICO_SERVER", "https://api.yubico.com")

APP_VERSION = os.environ.get("APP_VERSION", "dev")

# Public static pages rendered from Markdown files.
# Map URL slug → (md_path, display_label).
PUBLIC_PAGES = {}
if _p := os.environ.get("PUBLIC_PAGE_IMPRINT_MD"):
    PUBLIC_PAGES["impressum"] = (_p, "Impressum")
if _p := os.environ.get("PUBLIC_PAGE_EUDATENSCHUTZ_MD"):
    PUBLIC_PAGES["datenschutzerklaerung"] = (_p, "Datenschutzerklärung")
