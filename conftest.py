import logging

import pytest

logging.disable(logging.CRITICAL)


@pytest.fixture(autouse=True)
def use_test_settings(settings):
    settings.DEBUG = False

    # pretalx's healthcheck needs a working cache; tests shouldn't need Redis.
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
        "redis_sessions": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    }

    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

    # Use a faster password hasher
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
