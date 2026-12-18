"""
Settings for cfp.djangocon.us, a pretalx install.

pretalx owns almost every setting (see ``pretalx/settings.py`` in the installed
package) and reads its own ``PRETALX_*`` environment variables, documented at
https://docs.pretalx.org/administrator/configure/. This module:

1. maps the env var names our other Coolify apps use (``DJANGO_DEBUG``,
   ``REDIS_URL``) onto pretalx's names *before* pretalx's settings load, so
   every value pretalx derives from them stays consistent;
2. imports pretalx's settings;
3. overrides the few things pretalx can't take from the environment
   (``SECRET_KEY``, ``DATABASE_URL``) and adds Sentry and proxy handling.

Never put secrets in this file: the repository is public. They live in
Coolify's environment variables.
"""

import os
from pathlib import Path

import sentry_sdk
from environs import env

BASE_DIR = Path(__file__).resolve(strict=True).parent.parent

env.read_env(str(BASE_DIR / ".env"), recurse=False)

# --- 1. Bridge our env names to pretalx's, before pretalx reads them ---------

if "DJANGO_DEBUG" in os.environ:
    os.environ.setdefault("PRETALX_DEBUG", os.environ["DJANGO_DEBUG"])

# Uploads, logs and the HTML export live here; in production it is a
# persistent volume (see the Dockerfiles), never inside the image.
os.environ.setdefault("PRETALX_DATA_DIR", str(BASE_DIR / "data"))
os.environ.setdefault("PRETALX_FILESYSTEM_STATIC", str(BASE_DIR / "staticfiles"))

REDIS_URL = env.str("REDIS_URL", default="")
if REDIS_URL:
    # One Redis serves the cache, sessions and the Celery broker/results.
    os.environ.setdefault("PRETALX_REDIS", REDIS_URL)
    os.environ.setdefault("PRETALX_CELERY_BROKER", REDIS_URL)
    os.environ.setdefault("PRETALX_CELERY_BACKEND", REDIS_URL)

# --- 2. pretalx's settings ---------------------------------------------------

from pretalx.settings import *  # noqa: E402,F403
from pretalx.settings import DATABASES, SECRET_KEY  # noqa: E402

# --- 3. Our overrides --------------------------------------------------------

# pretalx falls back to a random key it writes to DATA_DIR/.secret. That is
# fine locally, but in production the key must be stable across deploys and
# containers, so set SECRET_KEY in Coolify.
SECRET_KEY = env.str("SECRET_KEY", default=SECRET_KEY)

DATABASE_URL = env.str("DATABASE_URL", default="")
if DATABASE_URL:
    DATABASES = {
        "default": {
            **env.dj_db_url("DATABASE_URL"),
            "CONN_MAX_AGE": 120,
            "CONN_HEALTH_CHECKS": True,
            "TEST": {},
        }
    }

# pretalx turns on Vite's dev mode whenever DEBUG is on, which loads the
# schedule editor from a Node dev server on :8080. We don't develop pretalx's
# frontend here, so use the prebuilt bundle `manage rebuild` installs instead.
VITE_DEV_MODE = env.bool("VITE_DEV_MODE", default=False)
if not VITE_DEV_MODE:
    VITE_CSP_UPDATE = {}

# Coolify's Traefik terminates TLS and forwards the original scheme.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

WSGI_APPLICATION = "config.wsgi.application"
ROOT_URLCONF = "config.urls"

# Sentry error reporting
# Disabled unless SENTRY_DSN is set. PII (user IPs, cookies, user data) is not
# sent unless SENTRY_SEND_DEFAULT_PII is explicitly enabled.

SENTRY_DSN = env.str("SENTRY_DSN", default="")

if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=env.str("SENTRY_ENVIRONMENT", default="production"),
        traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.1),
        send_default_pii=env.bool("SENTRY_SEND_DEFAULT_PII", default=False),
    )

# Django admin
# pretalx doesn't ship django.contrib.admin. We add it at ADMIN_URL for staff
# (users with is_staff, and is_superuser for full access). pretalx's own
# instance admin is separate, at /orga/admin/.

ADMIN_URL = env.str("ADMIN_URL", default="django-admin/")

INSTALLED_APPS += ["django.contrib.admin", "config"]  # noqa: F405

MIDDLEWARE.insert(  # noqa: F405
    MIDDLEWARE.index("django.contrib.auth.middleware.AuthenticationMiddleware") + 1,  # noqa: F405
    "config.middleware.AdminScopesDisabledMiddleware",
)

# Django Prodserver settings

INSTALLED_APPS += ["django_prodserver"]  # noqa: F405

PRODUCTION_PROCESSES = {
    "web": {
        "BACKEND": "django_prodserver.backends.servers.gunicorn.GunicornServer",
        # Matches pretalx's documented gunicorn options (recycle workers to
        # contain memory growth); see docs.pretalx.org/administrator/installation/
        "ARGS": {
            "bind": "0.0.0.0:8000",
            "workers": env.str("WEB_CONCURRENCY", default="3"),
            "max-requests": "1200",
            "max-requests-jitter": "50",
        },
    },
    # pretalx needs a Celery worker (emails, image processing, cleanup) but no
    # Celery beat: its periodic work runs from `manage runperiodic` on a timer
    # (a Coolify scheduled task), as pretalx's install docs describe.
    "worker": {
        "BACKEND": "django_prodserver.backends.workers.celery.CeleryWorker",
        "APP": "pretalx.celery_app.app",
        "ARGS": {"loglevel": "INFO", "concurrency": env.str("WORKER_CONCURRENCY", default="2")},
    },
}
