import os
from .base import *  # noqa: F403, F401
import wilogkit

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True
FLAVOUR = "dev"
DEBUG_CODE = True

ALLOWED_HOSTS = ["*"]

# Environment variables are being set in docker-compose.yml
# and used in this file
REDIS_HOST = os.environ.get("REDIS_HOST", "127.0.0.1")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "0.0.0.0")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
STATSD_HOST = os.environ.get("STATSD_HOST", "localhost")
STATSD_PORT = os.environ.get("STATSD_PORT", "9125")
ES_HOST = os.environ.get("ES_HOST", "127.0.0.1")
ES_PORT = int(os.environ.get("ES_PORT", 9200))
ES8_HOST = os.environ.get("ES8_HOST", "127.0.0.1")
ES8_PORT = int(os.environ.get("ES8_PORT", 9208))

REST_FRAMEWORK = {
    "DEFAULT_METADATA_CLASS": "wi-experimental-ms.metadata.CustomMetadata",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

# Django Debug Toolbar (development / staging only)
INSTALLED_APPS += ["debug_toolbar"]  # noqa: F405
MIDDLEWARE = [  # noqa: F405
    "debug_toolbar.middleware.DebugToolbarMiddleware",
    *MIDDLEWARE,
]
INTERNAL_IPS = list(ALLOWED_HOSTS) + [
    "127.0.0.1",
    "localhost",
]
DEBUG_TOOLBAR_CONFIG = {
    "SHOW_COLLAPSED": True,
    "SHOW_TOOLBAR_CALLBACK": lambda request: DEBUG,
}
DEBUG_TOOLBAR_PANELS = [
    "debug_toolbar.panels.history.HistoryPanel",
    "debug_toolbar.panels.versions.VersionsPanel",
    "debug_toolbar.panels.timer.TimerPanel",
    "debug_toolbar.panels.settings.SettingsPanel",
    "debug_toolbar.panels.headers.HeadersPanel",
    "debug_toolbar.panels.request.RequestPanel",
    "debug_toolbar.panels.sql.SQLPanel",
    "debug_toolbar.panels.staticfiles.StaticFilesPanel",
    "debug_toolbar.panels.templates.TemplatesPanel",
    "debug_toolbar.panels.cache.CachePanel",
    "debug_toolbar.panels.signals.SignalsPanel",
    "debug_toolbar.panels.logging.LoggingPanel",
    "debug_toolbar.panels.redirects.RedirectsPanel",
    "debug_toolbar.panels.profiling.ProfilingPanel",
]

# DATABASES
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "wiexperimentaldb",
        "USER": POSTGRES_USER,
        "PASSWORD": POSTGRES_PASSWORD,
        "HOST": POSTGRES_HOST,
        "PORT": POSTGRES_PORT,
        "CONN_MAX_AGE": 0,
    }
}


# NOSQL DATABASES
NOSQL_DATABASES = {}


CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"redis://{REDIS_HOST}:{REDIS_PORT}/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "SOCKET_CONNECT_TIMEOUT": 1,  # in seconds
            "SOCKET_TIMEOUT": 1,  # in seconds
        },
        "KEY_PREFIX": "experimental",
    }
}


ELASTIC_APM = {
    "ENABLED": False,
}

# StatsD
STATSD_EXPORTERS = {
    # Default Exporter
    "default": {
        "HOST": STATSD_HOST,
        "PORT": STATSD_PORT,
        "SERVICE_NAME": "wi-experimental-ms",
        "PREFIX": "",
    },
    # Secondary Exporter
    "exporter_1": {
        "HOST": STATSD_HOST,
        "PORT": STATSD_PORT,
        "SERVICE_NAME": "wi-experimental-ms",
        "PREFIX": "",
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "dev_formatter": wilogkit.logging.std_dev_formatter(),
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "dev_formatter",
        },
    },
    "loggers": {
        "": {
            "handlers": ["console"],
            "level": "ERROR",
        },
        "api": {
            "handlers": ["console"],
            "level": "DEBUG",
        },
        "elasticapm": {"handlers": ["console"], "level": "WARNING"},
        # WI Packages
        "wilogkit": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        # 3rd party Packages
        "gunicorn": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
}
