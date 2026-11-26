import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


SECRET_KEY = os.getenv("GRIDSHIELD_SECRET_KEY", "gridshield-insecure-local-development-key-change-me")
DEBUG = env_bool("GRIDSHIELD_DEBUG", True)
ALLOWED_HOSTS = env_list("GRIDSHIELD_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "whitenoise.runserver_nostatic",
    "apps.accounts",
    "apps.core",
    "apps.assets",
    "apps.scada",
    "apps.mqtt",
    "apps.sensors",
    "apps.network",
    "apps.ai",
    "apps.incidents",
    "apps.reports",
    "apps.dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.AuditContextMiddleware",
]

ROOT_URLCONF = "gridshield.urls"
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
                "apps.core.context_processors.gridshield_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "gridshield.wsgi.application"
ASGI_APPLICATION = "gridshield.asgi.application"

DATABASE_ENGINE = os.getenv("GRIDSHIELD_DB_ENGINE", "django.db.backends.sqlite3")
if DATABASE_ENGINE == "django.db.backends.postgresql":
    DATABASES = {
        "default": {
            "ENGINE": DATABASE_ENGINE,
            "NAME": os.getenv("GRIDSHIELD_DB_NAME", "gridshield"),
            "USER": os.getenv("GRIDSHIELD_DB_USER", "gridshield"),
            "PASSWORD": os.getenv("GRIDSHIELD_DB_PASSWORD", ""),
            "HOST": os.getenv("GRIDSHIELD_DB_HOST", "localhost"),
            "PORT": os.getenv("GRIDSHIELD_DB_PORT", "5432"),
            "CONN_MAX_AGE": int(os.getenv("GRIDSHIELD_DB_CONN_MAX_AGE", "60")),
            "OPTIONS": {"sslmode": os.getenv("GRIDSHIELD_DB_SSLMODE", "prefer")},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / os.getenv("GRIDSHIELD_DB_NAME", "db.sqlite3"),
            "OPTIONS": {"timeout": 20},
        }
    }

AUTH_USER_MODEL = "accounts.User"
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
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": [
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_THROTTLE_RATES": {
        "token": os.getenv("GRIDSHIELD_TOKEN_THROTTLE_RATE", "20/min"),
        "analysis": os.getenv("GRIDSHIELD_ANALYSIS_THROTTLE_RATE", "10/min"),
    },
}

CELERY_BROKER_URL = os.getenv("GRIDSHIELD_CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("GRIDSHIELD_CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
CELERY_TASK_ALWAYS_EAGER = env_bool("GRIDSHIELD_CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE

GRIDSHIELD_MODE = os.getenv("GRIDSHIELD_MODE", "simulation").lower()
GRIDSHIELD_ENABLE_MQTT = env_bool("GRIDSHIELD_ENABLE_MQTT", False)
GRIDSHIELD_MQTT_BROKER_HOST = os.getenv("GRIDSHIELD_MQTT_BROKER_HOST", "localhost")
GRIDSHIELD_MQTT_BROKER_PORT = int(os.getenv("GRIDSHIELD_MQTT_BROKER_PORT", "1883"))
GRIDSHIELD_MQTT_USERNAME = os.getenv("GRIDSHIELD_MQTT_USERNAME", "")
GRIDSHIELD_MQTT_PASSWORD = os.getenv("GRIDSHIELD_MQTT_PASSWORD", "")
GRIDSHIELD_MQTT_TOPICS = env_list(
    "GRIDSHIELD_MQTT_TOPICS",
    "gridshield/+/telemetry,gridshield/+/status,gridshield/+/events",
)
GRIDSHIELD_MQTT_TLS = env_bool("GRIDSHIELD_MQTT_TLS", False)
GRIDSHIELD_MQTT_CLIENT_ID = os.getenv("GRIDSHIELD_MQTT_CLIENT_ID", "gridshield-monitor")
GRIDSHIELD_MAX_UPLOAD_MB = int(os.getenv("GRIDSHIELD_MAX_UPLOAD_MB", "5"))
GRIDSHIELD_SENSOR_WINDOW = int(os.getenv("GRIDSHIELD_SENSOR_WINDOW", "8"))
GRIDSHIELD_MODEL_DIR = BASE_DIR / "datasets" / "models"
GRIDSHIELD_MODEL_DIR.mkdir(parents=True, exist_ok=True)

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"standard": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "standard"}},
    "root": {"handlers": ["console"], "level": os.getenv("GRIDSHIELD_LOG_LEVEL", "INFO")},
}
