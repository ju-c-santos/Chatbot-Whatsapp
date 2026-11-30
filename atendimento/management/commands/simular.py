import hashlib
import hmac
import json
import time
import uuid
from urllib.request import Request, urlopen
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Entrega um evento fictício assinado ao servidor local."

    def add_arguments(self, parser):
        parser.add_argument("pergunta")
        parser.add_argument("--id")
        parser.add_argument("--numero",default="10001")
        parser.add_argument("--contato",default="5511999990000")
        parser.add_argument("--url", default="http://127.0.0.1:8080/webhook/",
                            help="URL do webhook Flask em modo simulado.")

    def handle(self,*args,**opts):
        if not settings.SIMULADO:
            raise CommandError("A simulação exige MODO_SIMULADO=true.")
        mid = opts["id"] or str(uuid.uuid4())
        valor = {"metadata":{"phone_number_id":opts["numero"]},"messages":[{"type":"text","id":mid,
                 "from":opts["contato"],"timestamp":str(int(time.time())),"text":{"body":opts["pergunta"]}}]}
        corpo = json.dumps({"object":"whatsapp_business_account","entry":[{"changes":[
                {"field":"messages","value":valor}]}]}).encode()
        assinatura = hmac.new(settings.APP_SECRET.encode(),corpo,hashlib.sha256).hexdigest()
        req = Request(opts["url"],data=corpo,headers={
            "Content-Type":"application/json","X-Hub-Signature-256":"sha256="+assinatura})
        with urlopen(req,timeout=10) as resposta:
            self.stdout.write(f"Webhook local: HTTP {resposta.status}. Identificador: {mid}")
