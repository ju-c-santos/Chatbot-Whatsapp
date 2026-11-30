import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch
from django.conf import settings
from django.db import OperationalError
from django.test import TransactionTestCase
from django.utils import timezone
from config.webhook import create_app
from .models import Controle, Evento, Perfil, Mensagem
from . import fluxo

class AtendimentoTests(TransactionTestCase):
    def setUp(self):
        Controle.objects.get_or_create(pk=1)
        Perfil.objects.get_or_create(pk=1)
        self.webhook = create_app().test_client()
        self.agora = timezone.now().replace(microsecond=0)

    def evento(self, mid="a", contato="55", numero="11", texto="Preços?", quando=None, status=False):
        valor = {"metadata":{"phone_number_id":numero}}
        if status:
            valor["statuses"] = [{"id":mid, "status":"read"}]
        else:
            valor["messages"] = [{"type":"text","id":mid,"from":contato,
                "timestamp":str(int((quando or self.agora).timestamp())), "text":{"body":texto}}]
        body = json.dumps({"object":"whatsapp_business_account","entry":[{"changes":[
            {"field":"messages","value":valor}]}]}).encode()
        return self.post_assinado(body)

    def post_assinado(self, body):
        sig = hmac.new(settings.APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
        return self.webhook.post("/webhook/", data=body, content_type="application/json",
                                 headers={"X-Hub-Signature-256": "sha256=" + sig})

    def test_isolamento_e_ordem(self):
        self.evento("a", texto="antes", quando=self.agora-timedelta(hours=2))
        self.evento("b", contato="99")
        self.evento("c", numero="22")
        fluxo.processar()
        self.assertEqual([m.papel for m in fluxo.contexto("11","55",timezone.now())], ["user","assistant"])
        self.assertEqual(fluxo.contexto("11","55",timezone.now())[0].texto,"antes")

    def test_limite_exato_e_limpeza(self):
        self.evento()
        fluxo.processar()
        self.assertTrue(fluxo.contexto("11","55",self.agora+timedelta(hours=24,microseconds=-1)))
        self.assertFalse(fluxo.contexto("11","55",self.agora+timedelta(hours=24)).filter(papel="user").exists())
        fluxo.limpar(self.agora+timedelta(hours=24))
        self.assertFalse(Mensagem.objects.filter(papel="user").exists())

    def test_estilo_seguinte(self):
        Perfil.objects.update(precos="Café R$ 5",tom="direto",emojis=False)
        self.evento()
        fluxo.processar()
        Perfil.objects.update(tom="cordial",emojis=True)
        self.evento("b")
        fluxo.processar()
        respostas = list(Mensagem.objects.filter(papel="assistant").order_by("pk").values_list("texto",flat=True))
        self.assertEqual(respostas,["Café R$ 5","Olá! Café R$ 5 😊"])

    @patch("atendimento.fluxo.enviar")
    def test_pausa_durante_geracao(self, enviar):
        self.evento()
        def pausar(*args):
            fluxo.alternar()
            return "resposta"
        with patch("atendimento.fluxo.responder",side_effect=pausar):
            fluxo.processar()
        enviar.assert_not_called()
        self.assertFalse(Mensagem.objects.filter(papel="assistant").exists())

    def test_reativacao_sem_retroativos(self):
        self.evento("pendente")
        fluxo.alternar()
        self.assertEqual(self.evento("pausada").status_code,200)
        with patch("atendimento.fluxo.responder") as ia:
            while fluxo.processar(): pass
            ia.assert_not_called()
        fluxo.alternar()
        self.evento("pausada")
        self.assertFalse(fluxo.processar())
        self.evento("nova", quando=timezone.now()+timedelta(seconds=1))
        self.assertTrue(fluxo.processar())
        self.assertEqual(Mensagem.objects.filter(papel="assistant").count(),1)

    def test_duplicata_e_status(self):
        self.assertEqual(self.evento().status_code, 200)
        self.assertEqual(Evento.objects.get().estado, "pendente")
        self.assertFalse(Mensagem.objects.filter(papel="assistant").exists())
        self.evento(status=True)
        self.evento()
        fluxo.processar()
        self.evento()
        self.assertFalse(fluxo.processar())
        self.assertEqual(Mensagem.objects.count(),2)

    def test_verificacao_e_assinatura(self):
        params = {"hub.mode": "subscribe", "hub.verify_token": settings.VERIFY_TOKEN, "hub.challenge": "123"}
        r = self.webhook.get("/webhook/", query_string=params)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, b"123")
        self.assertEqual(r.mimetype, "text/plain")
        params["hub.verify_token"] = "incorreto"
        self.assertEqual(self.webhook.get("/webhook/", query_string=params).status_code, 403)
        self.assertEqual(self.webhook.post("/webhook/", data=b"{}").status_code, 403)
        self.assertEqual(self.post_assinado(b'{"object":').status_code, 400)
        self.assertFalse(Evento.objects.exists())

    def test_falha_temporaria_na_fila_permite_reentrega(self):
        with patch("atendimento.webhook.receber", side_effect=OperationalError("detalhe privado")), self.assertLogs() as log:
            resposta = self.evento()
        self.assertEqual(resposta.status_code, 503)
        self.assertNotIn("detalhe privado", " ".join(log.output))
        self.assertFalse(Evento.objects.exists())
        self.assertEqual(self.evento().status_code, 200)
        self.assertEqual(Evento.objects.get().estado, "pendente")

    def test_servicos_separados(self):
        self.assertEqual(self.webhook.get("/healthz").status_code, 200)
        self.assertEqual(self.webhook.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/webhook/").status_code, 404)
