import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles", "atendimento",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": ["django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": os.getenv("POSTGRES_DB","atendimento"),
    "USER": os.getenv("POSTGRES_USER","atendimento"), "PASSWORD": os.getenv("POSTGRES_PASSWORD",""),
    "HOST": os.getenv("POSTGRES_HOST","localhost"), "PORT": os.getenv("POSTGRES_PORT","5432")}}
if sslmode := os.getenv("POSTGRES_SSLMODE"):
    DATABASES["default"]["OPTIONS"] = {"sslmode": sslmode}
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SIMULADO = os.getenv("MODO_SIMULADO", "false").lower() == "true"
VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN","")
APP_SECRET = os.getenv("META_APP_SECRET","")
# Evita incluir query strings de verificação e detalhes de requisições em logs.
LOGGING = {"version": 1, "disable_existing_loggers": False,
    "handlers": {"nulo": {"class": "logging.NullHandler"}},
    "loggers": {name: {"handlers":["nulo"], "propagate":False} for name in
                ("django.server", "django.request", "django.db.backends", "django.security")}}
