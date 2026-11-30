import os
os.environ.setdefault("DJANGO_SECRET_KEY", "somente-testes")
from .settings import *

if os.getenv("TEST_POSTGRES") != "1":
    DATABASES = {"default": {"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}}
SIMULADO = True
APP_SECRET = "assinatura-teste"
VERIFY_TOKEN = "verificador-teste"

