import hashlib
import hmac
import json
from datetime import datetime, timezone

from django.conf import settings
from django.db import DatabaseError, close_old_connections
from flask import Flask, Response, current_app, request

from .fluxo import receber
from .models import Controle


def criar_app():
    app = Flask(__name__, static_folder=None)

    @app.teardown_appcontext
    def fechar_conexao(_erro):
        close_old_connections()

    @app.get("/healthz")
    def healthz():
        return Response("ok", mimetype="text/plain")

    app.add_url_rule("/webhook/", view_func=verificar, methods=["GET"])
    app.add_url_rule("/webhook/", view_func=receber_evento, methods=["POST"])
    return app


def verificar():
    token = request.args.get("hub.verify_token", "").encode()
    desafio = request.args.get("hub.challenge")
    if (
        settings.VERIFY_TOKEN
        and desafio
        and request.args.get("hub.mode") == "subscribe"
        and hmac.compare_digest(settings.VERIFY_TOKEN.encode(), token)
    ):
        return Response(desafio, mimetype="text/plain")
    return Response(status=403)


def receber_evento():
    corpo = request.get_data()
    assinatura = request.headers.get("X-Hub-Signature-256", "").encode()
    if not settings.APP_SECRET:
        return Response(status=403)
    esperado = hmac.new(settings.APP_SECRET.encode(), corpo, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(("sha256=" + esperado).encode(), assinatura):
        return Response(status=403)

    try:
        evento = json.loads(corpo)
    except (ValueError, RecursionError):
        return Response(status=400)
    if not isinstance(evento, dict) or evento.get("object") != "whatsapp_business_account":
        return Response(status=400)

    try:
        for mensagem in mensagens_de_texto(evento):
            receber(*mensagem)
    except (DatabaseError, Controle.DoesNotExist):
        current_app.logger.error("O webhook não conseguiu gravar o evento na fila.")
        return Response(status=503)
    return Response(status=200)


def objetos(lista):
    return (item for item in lista if isinstance(item, dict)) if isinstance(lista, list) else ()


def mensagens_de_texto(evento):
    for entry in objetos(evento.get("entry")):
        for change in objetos(entry.get("changes")):
            valor = change.get("value")
            if change.get("field") != "messages" or not isinstance(valor, dict):
                continue
            meta = valor.get("metadata")
            numero = meta.get("phone_number_id") if isinstance(meta, dict) else None
            if not isinstance(numero, str) or not numero.isascii() or not numero.isdigit() or len(numero) > 64:
                continue
            for msg in objetos(valor.get("messages")):
                if msg.get("type") != "text" or not isinstance(msg.get("text"), dict):
                    continue
                mid, contato, texto = msg.get("id"), msg.get("from"), msg["text"].get("body")
                if not all(isinstance(s, str) and s.strip() for s in (mid, contato, texto)) or len(contato) > 64:
                    continue
                try:
                    instante = datetime.fromtimestamp(int(msg["timestamp"]), timezone.utc)
                except (KeyError, TypeError, ValueError, OverflowError, OSError):
                    continue
                yield mid, numero, contato, texto, instante
