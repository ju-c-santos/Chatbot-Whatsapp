import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from atendimento.fluxo import limpar


class Command(BaseCommand):
    help = "Exclui conteúdo vencido. Com --continuo, executa a cada minuto."

    def add_arguments(self, parser):
        parser.add_argument("--continuo",action="store_true")

    def handle(self,*args,**opts):
        while True:
            limpar(timezone.now())
            if not opts["continuo"]:
                return
            time.sleep(60)

