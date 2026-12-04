"""Shared settings for the integrated StudyAgent application."""

from django.core.exceptions import ImproperlyConfigured

from config.environment import BASE_DIR, env

SECRET_KEY = env.str("DJANGO_SECRET_KEY")
if not SECRET_KEY.strip():
    raise ImproperlyConfigured("Configure DJANGO_SECRET_KEY com uma chave não vazia.")

DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.core.apps.CoreConfig",
    "apps.accounts.apps.AccountsConfig",
    "apps.assistant.apps.AssistantConfig",
    "apps.calendar_app.apps.CalendarConfig",
    "apps.academics.apps.AcademicsConfig",
    "apps.study_plans.apps.StudyPlansConfig",
    "apps.planner.apps.PlannerConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.navigation",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env.str("DB_NAME", default="studyagent"),
        "USER": env.str("DB_USER", default="postgres"),
        "PASSWORD": env.str("DB_PASSWORD", default=""),
        "HOST": env.str("DB_HOST", default="localhost"),
        "PORT": env.int("DB_PORT", default=5432),
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=0),
        "CONN_HEALTH_CHECKS": True,
    }
}
DEFAULT_EXCEPTION_REPORTER_FILTER = "config.security.DatabaseSecretFilter"

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "assistant:index"
LOGOUT_REDIRECT_URL = "core:index"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# Media will need authenticated delivery for academic documents in a later phase.
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "apps.core.views.csrf_failure"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"secrets": {"()": "config.security.SecretRedactionFilter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["secrets"]}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

# External AI is opt-in. Local planning/documents work without an API key.
AGENT_PROVIDER = env.str("AGENT_PROVIDER", default="local")
AGENT_EXTERNAL_CALLS_ENABLED = env.bool("AGENT_EXTERNAL_CALLS_ENABLED", default=False)
AGENT_HYBRID_DIALOGUE_ENABLED = env.bool('AGENT_HYBRID_DIALOGUE_ENABLED', default=True)
AGENT_UNRESTRICTED_UNTIL = env.str('AGENT_UNRESTRICTED_UNTIL', default='')
OPENAI_API_KEY = env.str("OPENAI_API_KEY", default="")
AGENT_MODEL = env.str("AGENT_MODEL", default="gpt-6-luna")
AGENT_API_TIMEOUT = env.int("AGENT_API_TIMEOUT", default=30)
AGENT_PDF_TIMEOUT = env.int("AGENT_PDF_TIMEOUT", default=180)
AGENT_WORKER_POLL_SECONDS = env.float('AGENT_WORKER_POLL_SECONDS', default=0.5)
AGENT_SEMANTIC_ENABLED = env.bool('AGENT_SEMANTIC_ENABLED', default=True)
AGENT_SEMANTIC_PATH = env.str('AGENT_SEMANTIC_PATH', default=str(BASE_DIR / '.cache' / 'semantic' / 'minilm-v1'))
AGENT_OCR_ENABLED = env.bool('AGENT_OCR_ENABLED', default=True)
DATA_UPLOAD_MAX_MEMORY_SIZE = 160 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
