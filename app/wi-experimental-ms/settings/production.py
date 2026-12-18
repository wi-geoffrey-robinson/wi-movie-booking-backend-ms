from .base import *  # noqa: F403, F401

import os
import requests
from wiconsulpythonadapter.consul import consul_settings
import wilogkit

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False
FLAVOUR = "prod"
DEBUG_CODE = consul_settings.get("DEBUG_CODE", False)

# Host Configuration
ALLOWED_HOSTS = [
    os.environ.get("MY_POD_IP", ""),
    ".workindia.in",
    ".workindia.local",
]
# Add Private IP of the ELB Instance to Allowed Host for the Health check not to throw CORS 400 Bad Request
EC2_PRIVATE_IP = None
try:
    EC2_PRIVATE_IP = requests.get(
        "http://169.254.169.254/latest/meta-data/local-ipv4", timeout=0.01
    ).text
except requests.exceptions.RequestException:
    pass

if EC2_PRIVATE_IP:
    ALLOWED_HOSTS.append(EC2_PRIVATE_IP)

    print("Allowed Host List:")
    print(ALLOWED_HOSTS)


# MYSQL
MYSQL_DATABASE_CONNECTION_MAX_AGE = consul_settings.get(
    "DATABASE_CONN_MAX_AGE", None
)

if MYSQL_DATABASE_CONNECTION_MAX_AGE:
    MYSQL_DATABASE_CONNECTION_MAX_AGE = float(
        MYSQL_DATABASE_CONNECTION_MAX_AGE
    )

# Database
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
NOSQL_DATABASES = {}


CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": consul_settings.get("CACHE_DEFAULT", ""),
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
    "ENVIRONMENT": "production",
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

LOGGERS = consul_settings.get("LOGGERS", {})  # additional loggers config
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json_formatter": wilogkit.logging.std_json_formatter(),
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json_formatter",
        },
    },
    "loggers": {
        "": {
            "handlers": ["console"],
            "level": "ERROR",
        },
        "jobs": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        # WI Packages
        "wilogkit": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "wi.event.kafka.log": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        # 3rd party Packages
        "elasticapm.transport": {
            "handlers": ["console"],
            "level": "CRITICAL",
            "propagate": False,
        },
        "gunicorn": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        **LOGGERS,
    },
}
