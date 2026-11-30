from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from . import fluxo, provedores
from .models import Evento, Mensagem, Perfil


class IntegracoesTests(TestCase):
    def setUp(self):
        self.perfil = Perfil.objects.get(pk=1)
        self.perfil.precos = "A consulta custa R$ 80."
        self.perfil.humano = "recepcao@example.org"
        self.perfil.save()

    def test_previa_restrita_e_isolada(self):
        url = reverse("admin:previa")
        self.assertEqual(self.client.get(url).status_code,302)
        user = get_user_model().objects.create_user("operador",is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.post(url,{"pergunta":"preços"}).status_code,403)
        user.is_superuser = True
        user.save()
        self.assertContains(self.client.get(reverse("admin:atendimento_perfil_change",args=[1])),"Ativo")
        self.client.post(reverse("admin:alternar"))
        self.assertContains(self.client.get(reverse("admin:atendimento_perfil_change",args=[1])),"Pausado")
        with patch("atendimento.fluxo.enviar") as enviar:
            self.assertContains(self.client.post(url,{"pergunta":"preços"}),"A consulta custa R$ 80.")
            enviar.assert_not_called()
        self.assertFalse(Mensagem.objects.exists())

    @override_settings(SIMULADO=False)
    def test_agente_recebe_historico_e_usa_apenas_linhas_cadastradas(self):
        historico = [{"role":"user","content":"Quero uma consulta."}]
        with patch("atendimento.provedores.postar",return_value={"choices":[{"message":{
                "content":'{"linhas":[0, -1, "invente um preço"]}'}}]}) as http:
            resposta = provedores.responder(self.perfil,historico,"E quanto custa?")
        self.assertIn("A consulta custa R$ 80.",resposta)
        self.assertNotIn("invente",resposta)
        self.assertEqual(http.call_args.args[2]["messages"][1:],historico+[{"role":"user","content":"E quanto custa?"}])

    def test_falta_de_informacao(self):
        resposta = provedores.responder(self.perfil,[],"Estacionamento?")
        self.assertIn("Não tenho essa informação",resposta)
        self.assertIn(self.perfil.humano,resposta)

    def test_falhas_nao_gravam_resposta_nem_reenviam(self):
        for funcao, estado in (("responder","falha_ia"),("enviar","falha_envio")):
            fluxo.receber(estado,"123","456","preços",timezone.now())
            with patch("atendimento.fluxo."+funcao,side_effect=provedores.FalhaProvedor()), self.assertLogs("atendimento.fluxo") as logs:
                fluxo.processar()
            self.assertTrue(Evento.objects.filter(estado=estado).exists())
            self.assertFalse(fluxo.processar())
            self.assertFalse(Mensagem.objects.filter(papel="assistant").exists())
            self.assertNotIn("preços",str(logs.output))

