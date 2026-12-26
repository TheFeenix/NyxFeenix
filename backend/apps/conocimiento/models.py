from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Tema(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="temas",
    )
    nombre = models.CharField(max_length=200)
    objetivo = models.TextField(blank=True, default="")
    fecha_objetivo = models.DateField(null=True, blank=True)
    retencion_deseada = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.90"),
        validators=[
            MinValueValidator(Decimal("0.70")),
            MaxValueValidator(Decimal("0.99")),
        ],
    )
    archivado = models.BooleanField(default=False)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado", "id"]

    def __str__(self):
        return self.nombre
