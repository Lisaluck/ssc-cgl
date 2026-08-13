"""Vercel Python entrypoint for Django WSGI app."""
import os
from pathlib import Path

import django
from django.core.wsgi import get_wsgi_application

BASE = Path(__file__).resolve().parents[1]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.chdir(BASE)

# Ensure project root is importable
import sys

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

django.setup()
app = get_wsgi_application()
