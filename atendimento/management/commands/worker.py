import time
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from atendimento.fluxo import processar


class Command(BaseCommand):
    help = "Processa a fila de atendimento em ordem de recebimento."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Processar até esvaziar a fila e sair.")

    def handle(self, *args, **opts):
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(46781091)")
            if not cursor.fetchone()[0]:
                raise CommandError("Outro worker já está ativo.")
            try:
                while True:
                    if not processar():
                        if opts["once"]:
                            break
                        time.sleep(0.5)
            finally:
                cursor.execute("SELECT pg_advisory_unlock(46781091)")

