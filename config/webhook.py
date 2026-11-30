import os

import django
from django.apps import apps

LIMITE_WEBHOOK = 3 * 1024 * 1024


def create_app():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    if not apps.ready:
        django.setup()

    from atendimento.webhook import criar_app

    app = criar_app()
    app.config["MAX_CONTENT_LENGTH"] = LIMITE_WEBHOOK
    return app


if __name__ == "__main__":
    from waitress import serve

    app = create_app()
    serve(
        app,
        host=os.getenv("WEBHOOK_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8080")),
        max_request_body_size=LIMITE_WEBHOOK,
    )
