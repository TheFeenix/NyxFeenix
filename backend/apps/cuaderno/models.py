from django.conf import settings
from django.db import models


class Apunte(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="apuntes",
    )
    tema = models.ForeignKey(
        "conocimiento.Tema",
        on_delete=models.CASCADE,
        related_name="apuntes",
    )
    titulo = models.CharField(max_length=200)
    contenido = models.TextField(blank=True, default="")
    version = models.PositiveIntegerField(default=1)
    privado = models.BooleanField(default=False)
    creado = models.DateTimeField(auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-modificado", "-id"]

    def __str__(self):
        return self.titulo


class VersionApunte(models.Model):
    apunte = models.ForeignKey(
        Apunte,
        on_delete=models.CASCADE,
        related_name="versiones",
    )
    version = models.PositiveIntegerField()
    contenido = models.TextField(blank=True, default="")
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["version"]
        constraints = [
            models.UniqueConstraint(
                fields=["apunte", "version"],
                name="unica_version_por_apunte",
            ),
        ]

    def __str__(self):
        return f"{self.apunte_id} v{self.version}"
