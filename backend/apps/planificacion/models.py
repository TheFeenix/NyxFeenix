from django.conf import settings
from django.db import models
from django.utils import timezone


class EstadoDeRepaso(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="estados_repaso",
    )
    actividad = models.ForeignKey(
        "practica.Actividad",
        on_delete=models.CASCADE,
        related_name="estados_repaso",
    )
    algoritmo = models.CharField(max_length=32)
    version_parametros = models.CharField(max_length=64, default="default")
    estado = models.JSONField()
    proximo_repaso = models.DateTimeField()
    calculado_en = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["proximo_repaso", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "actividad", "algoritmo"],
                name="unico_estado_por_usuario_actividad_algoritmo",
            ),
        ]

    def __str__(self):
        return f"{self.actividad_id} ({self.algoritmo})"
