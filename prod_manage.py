"""manage.py komutlarını Supabase veritabanına karşı çalıştırır."""
import os
import sys
from pathlib import Path

from dotenv import dotenv_values

ALLOWED = {"check", "showmigrations", "migrate", "createsuperuser", "seed_demo"}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ALLOWED:
        sys.exit("İzin verilen komutlar: " + ", ".join(sorted(ALLOWED)))
    url = dotenv_values(Path(__file__).resolve().parent / ".env.supabase").get("DATABASE_URL")
    if not url:
        sys.exit(".env.supabase içinde DATABASE_URL bulunamadı.")
    os.environ["DATABASE_URL"] = url
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
