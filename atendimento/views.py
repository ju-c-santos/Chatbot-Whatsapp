import hashlib
import hmac
import json
from datetime import datetime, timezone
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .fluxo import receber


def objetos(lista):
    return (item for item in lista if isinstance(item, dict)) if isinstance(lista, list) else ()


@csrf_exempt
@require_http_methods(["GET", "POST"])
def webhook(request):
    if request.method == "GET":
        token = request.GET.get("hub.verify_token","").encode()
        if (settings.VERIFY_TOKEN and request.GET.get("hub.mode") == "subscribe"
                and hmac.compare_digest(settings.VERIFY_TOKEN.encode(), token)):
            return HttpResponse(request.GET.get("hub.challenge",""), content_type="text/plain")
        return HttpResponse(status=403)
    esperado = "sha256=" + hmac.new(settings.APP_SECRET.encode(),request.body,hashlib.sha256).hexdigest()
    if not settings.APP_SECRET or not hmac.compare_digest(
            esperado.encode(),request.headers.get("X-Hub-Signature-256","").encode()):
        return HttpResponse(status=403)
    try:
        evento = json.loads(request.body)
    except (ValueError, UnicodeError):
        return HttpResponse(status=400)
    if not isinstance(evento, dict) or evento.get("object") != "whatsapp_business_account":
        return HttpResponse(status=400)
    for entry in objetos(evento.get("entry")):
        for change in objetos(entry.get("changes")):
            valor = change.get("value")
            if change.get("field") != "messages" or not isinstance(valor,dict):
                continue
            meta = valor.get("metadata")
            numero = meta.get("phone_number_id") if isinstance(meta,dict) else None
            if not isinstance(numero,str) or not numero.isascii() or not numero.isdigit() or len(numero)>64:
                continue
            for msg in objetos(valor.get("messages")):
                if msg.get("type") != "text" or not isinstance(msg.get("text"),dict):
                    continue
                mid, contato, corpo = msg.get("id"), msg.get("from"), msg["text"].get("body")
                if not all(isinstance(s,str) and s.strip() for s in (mid,contato,corpo)) or len(contato)>64:
                    continue
                try:
                    instante = datetime.fromtimestamp(int(msg["timestamp"]), timezone.utc)
                except (KeyError, TypeError, ValueError, OverflowError, OSError):
                    continue
                receber(mid,numero,contato,corpo,instante)
    return HttpResponse(status=200)

