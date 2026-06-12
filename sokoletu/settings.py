from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# Security: Use environment variables for sensitive settings
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-dev-key-change-in-production'
)
DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
ALLOWED_HOSTS = os.environ.get(
    'ALLOWED_HOSTS',
    '127.0.0.1,localhost,192.168.191.60'
).split(',')

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Domain-based apps
    "core",
    "catalog",
    "pricing",
    "orders",
    "messaging",
    # Legacy market app - updated to use new domain models
    "market",
    # Auto-reload in development
    "django_browser_reload",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise serves static files in production (DEBUG=False).
    # Must be after SecurityMiddleware and before everything else.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Auto-reload in development
    "django_browser_reload.middleware.BrowserReloadMiddleware",
]

ROOT_URLCONF = "sokoletu.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "sokoletu.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Lusaka"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise compressed + manifest storage for cache-busting and compression
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Logging Configuration - Per SokoLetu specification
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{levelname}] {asctime} {name} {funcName}:{lineno} - {message}",
            "style": "{",
        },
        "simple": {
            "format": "[{levelname}] {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs" / "sokoletu.log",
            "formatter": "verbose",
        },
        "orders_file": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs" / "orders.log",
            "formatter": "verbose",
        },
        "pricing_file": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs" / "pricing.log",
            "formatter": "verbose",
        },
    },
    "loggers": {
        # Log order operations
        "orders.services": {
            "handlers": ["console", "file", "orders_file"],
            "level": "INFO",
            "propagate": False,
        },
        # Log pricing calculations
        "pricing.services": {
            "handlers": ["console", "file", "pricing_file"],
            "level": "INFO",
            "propagate": False,
        },
        # Log application events
        "sokoletu": {
            "handlers": ["console", "file"],
            "level": "INFO",
        },
    },
}

# Create logs directory if it doesn't exist
import os
logs_dir = BASE_DIR / "logs"
if not os.path.exists(logs_dir):
    os.makedirs(logs_dir)

# Authentication
LOGIN_URL = "login"  # Redirect to 'connexion/' URL when login required
LOGIN_REDIRECT_URL = "product_list"  # Redirect here after successful login
