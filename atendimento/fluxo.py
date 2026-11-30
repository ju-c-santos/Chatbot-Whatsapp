import hashlib
import logging
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import Controle, Evento, Mensagem, Perfil
from .provedores import FalhaProvedor, enviar, responder

log = logging.getLogger(__name__)
JANELA = timedelta(hours=24)


def contexto(numero, contato, agora):
    return Mensagem.objects.filter(numero=numero, contato=contato, instante__gt=agora-JANELA,
                                   instante__lte=agora).order_by("instante","pk")


@transaction.atomic
def alternar():
    controle = Controle.objects.select_for_update().get(pk=1)
    controle.ativo = not controle.ativo
    controle.geracao += 1
    if controle.ativo:
        controle.reativado = timezone.now()
    controle.save()
    Evento.objects.filter(estado="pendente").update(estado="ignorado")
    return controle


@transaction.atomic
def receber(mid, numero, contato, texto, instante):
    controle = Controle.objects.select_for_update().get(pk=1)
    agora = timezone.now()
    if instante <= agora-JANELA:
        return
    chave = hashlib.sha256(mid.encode()).hexdigest()
    permitido = controle.ativo and (not controle.reativado or instante >= controle.reativado)
    evento, novo = Evento.objects.get_or_create(chave=chave, defaults={
        "geracao":controle.geracao,"estado":"pendente" if permitido else "ignorado"})
    if novo:
        evento.mensagem = Mensagem.objects.create(numero=numero,contato=contato,texto=texto,
                                                  papel="user",instante=min(instante,agora))
        evento.save(update_fields=["mensagem"])


def processar():
    with transaction.atomic():
        controle = Controle.objects.select_for_update().get(pk=1)
        evento = Evento.objects.filter(estado="pendente").order_by("pk").first()
        if evento is None:
            return False
        msg = evento.mensagem
        if not controle.ativo or evento.geracao != controle.geracao or not msg or msg.instante <= timezone.now()-JANELA:
            evento.estado = "ignorado"
        else:
            evento.estado = "gerando"
        evento.save(update_fields=["estado"])
    if evento.estado == "ignorado":
        return True
    from django.db.models import Q
    anteriores = contexto(msg.numero,msg.contato,timezone.now()).filter(Q(pk__lt=msg.pk) | Q(papel="assistant"))
    historico = [{"role":m.papel,"content":m.texto} for m in anteriores]
    mais_antigo = min([msg.instante, *(m.instante for m in anteriores)])
    try:
        resposta = responder(Perfil.objects.get(pk=1), historico, msg.texto)
    except FalhaProvedor:
        log.error("Falha ao consultar o provedor de IA.")
        Evento.objects.filter(pk=evento.pk).update(estado="falha_ia")
        return True

    with transaction.atomic():
        controle = Controle.objects.select_for_update().get(pk=1)
        if not controle.ativo or controle.geracao != evento.geracao or mais_antigo <= timezone.now()-JANELA:
            evento.estado = "ignorado"
        else:
            try:
                enviar(msg.numero,msg.contato,resposta)
            except FalhaProvedor:
                log.error("Envio não confirmado pela API do WhatsApp.")
                evento.estado = "falha_envio"
            else:
                Mensagem.objects.create(numero=msg.numero,contato=msg.contato,instante=timezone.now(),
                                        papel="assistant",texto=resposta)
                evento.estado = "respondido"
        evento.save(update_fields=["estado"])
    return True


@transaction.atomic
def limpar(agora):
    Controle.objects.select_for_update().get(pk=1)
    Mensagem.objects.filter(instante__lte=agora-JANELA).delete()
    Evento.objects.filter(recebido__lte=agora-timedelta(days=8)).delete()

