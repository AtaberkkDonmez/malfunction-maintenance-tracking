"""Yalnızca GitHub Actions testleri için ayarlar.

Asıl ayarlar SSL zorunlu tutar, testteki PostgreSQL ise SSL kullanmaz. DATABASE_URL
bilerek tanımlanmaz; testlerin bir kısmı onun yokluğuna göre çalışır.
"""
import os

from config.settings import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "postgres",
        "USER": "postgres",
        "PASSWORD": "postgres",
        "HOST": "127.0.0.1",
        "PORT": os.environ.get("CI_POSTGRES_PORT", "5432"),
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }
}
