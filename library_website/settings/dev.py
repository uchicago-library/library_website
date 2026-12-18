import os
import sys

from .base import *  # noqa: F401,F403

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True
TEMPLATES[0]["OPTIONS"]["debug"] = True  # noqa: F405

# Black in development, so local tabs stand apart from production's maroon.
FAVICON_URL = "https://www.lib.uchicago.edu/web-resources/img/favicon-black.ico"

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "z%4u$f(8jjkp@qqd$4g+w_xrbco3xbakg9=abrb*1ic7g@o*xc"

# Restricted directory locked down to campus by shib
RESTRICTED = 7163

# CGIMail testing configuration
SECURE_REFERRER_POLICY = "origin"
CGI_MAIL_SERVICE = "https://www.lib.uchicago.edu/cgi-bin/cgimail/cgimail"

# CGIMail Editor (Rebecca) - fallback surrogates for local development
# This list is used when the CGI_SURROGATES_API is not accessible
CGI_SURROGATES_FALLBACK = [
    "askus",
    "circ",
    "crerar",
    "dangelo",
    "dissertation",
    "eckhart",
    "ill",
    "law",
    "mansueto",
    "regenstein",
    "scrc",
    "ssa",
]

# Use database backend for search in dev (no Elasticsearch required)
WAGTAILSEARCH_BACKENDS = {
    "default": {
        "BACKEND": "wagtail.search.backends.database",
    }
}

# Skip in GitHub Actions - no file permissions
if os.getenv("GITHUB_ACTIONS") != "true":
    LOGGING = {
        "version": 1,
        "disable_existing_loggers": False,
        "handlers": {
            "file": {
                "level": "DEBUG",
                "class": "logging.FileHandler",
                "formatter": "default",
                "filename": "/var/log/django-errors.log",
            },
        },
        "loggers": {
            "django.request": {
                "handlers": ["file"],
                "level": "DEBUG",
                "propagate": True,
            },
        },
        "formatters": {
            "default": {
                "format": "[%(asctime)s] (%(process)d/%(thread)d) %(name)s %(levelname)s: %(message)s"
            }
        },
    }

# Database configuration for development
if "test" in sys.argv:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
            "TEST": {
                "NAME": ":memory:",
            },
        },
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql_psycopg2",
            "NAME": "lib_www_dev",
        }
    }

# FOLIO test environment
FOLIO_BASE_URL = "https://uchicago-test-okapi.folio.indexdata.com"

# FOLIO proxy for local development (via SSH tunnel to dldc2)
# Start tunnel: ssh -D 0.0.0.0:1080 -f -C -q -N dldc2
# Docker overrides this in docker.py to use host.docker.internal
FOLIO_PROXY = "socks5h://localhost:1080"

# Import secrets
try:
    from .secrets import *  # noqa: F401,F403
except ImportError:
    pass

# Import local overrides
try:
    from .local import *  # noqa: F401,F403
except ImportError:
    pass

# Specific settings for GitHub Workflow Actions
if "GITHUB" in os.environ:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
            "TEST": {
                "NAME": ":memory:",
            },
        },
    }

    COMPRESS_OFFLINE = False
