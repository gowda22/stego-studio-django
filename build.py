import os

from django.core.management import execute_from_command_line

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Vercel collects static files automatically. Only the database needs a migration.
if os.environ.get("DATABASE_URL") and os.environ.get("STEGO_DEMO") != "1":
    execute_from_command_line(["manage.py", "migrate", "--noinput"])
