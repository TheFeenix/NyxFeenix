from django.core.management.base import BaseCommand

from apps.practica.servicios import reconstruir_todos_los_estados


class Command(BaseCommand):
    def handle(self, *args, **options):
        cambiados = reconstruir_todos_los_estados()
        self.stdout.write(f"Estados actualizados: {cambiados}")
