from .base import *  # noqa: F403, F401
from wiconsulpythonadapter.consul import consul_settings
import wilogkit

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True
FLAVOUR = "stag"
DEBUG_CODE = consul_settings.get("DEBUG_CODE", True)

ALLOWED_HOSTS = ["*"]

MYSQL_DATABASE_CONNECTION_MAX_AGE = consul_settings.get(
    "DATABASE_CONN_MAX_AGE", None
)

if MYSQL_DATABASE_CONNECTION_MAX_AGE:
    MYSQL_DATABASE_CONNECTION_MAX_AGE = float(
        MYSQL_DATABASE_CONNECTION_MAX_AGE
    )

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
        "NAME": consul_settings.get("DATABASE_NAME", ""),
        "USER": consul_settings.get("DATABASE_USER", "postgres"),
        "PASSWORD": consul_settings.get("DATABASE_PASSWORD", "postgres"),
        "HOST": consul_settings.get(
            "DATABASE_HOST", "staging-release-postgresql"
        ),
        "PORT": consul_settings.get("DATABASE_PORT", "5432"),
        "CONN_MAX_AGE": consul_settings.get("DATABASE_CONN_MAX_AGE", None),
    }
}

# NOSQL DATABASES
SHOULD_AUTHENTICATE_MONGODB = True

NOSQL_DATABASES = {}


CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://"
        + str(consul_settings.get("REDIS_DEFAULT", ""))
        + ":6379/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "SOCKET_CONNECT_TIMEOUT": 1,  # in seconds
            "SOCKET_TIMEOUT": 1,  # in seconds
        },
        "KEY_PREFIX": "experimental",
    }
}


ELASTIC_APM = {
    "SERVICE_NAME": "wi-experimental-ms",
    "SECRET_TOKEN": consul_settings.get("APM_SECRET_TOKEN", ""),
    "SERVER_URL": consul_settings.get("APM_SERVER_URL", ""),
    "TRANSACTION_SAMPLE_RATE": consul_settings.get(
        "APM_TRANSACTION_SAMPLE_RATE", 0.2
    ),
    "DEBUG": True,
    "ENVIRONMENT": "develop",
    "TRANSACTIONS_IGNORE_PATTERNS": ["health"],
}

STATSD_EXPORTERS = {
    # Default Exporter
    "default": {
        "HOST": consul_settings.get("STATSD_HOST", "localhost"),
        "PORT": consul_settings.get("STATSD_PORT", 9125),
        "SERVICE_NAME": "wi-experimental-ms",
        "PREFIX": "",
    },
    # Secondary Exporter
    "exporter_1": {
        "HOST": consul_settings.get("STATSD_EXP1_HOST", "statsd-exporter"),
        "PORT": consul_settings.get("STATSD_EXP1_PORT", 9125),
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
