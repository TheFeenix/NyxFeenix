from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Actividad(models.Model):
    class Tipo(models.TextChoices):
        PREGUNTA_RESPUESTA = "pregunta_respuesta", "Pregunta y respuesta"
        COMPLETAR = "completar", "Completar"
        RESPUESTA_LIBRE = "respuesta_libre", "Respuesta libre"

    class Estado(models.TextChoices):
        CANDIDATA = "candidata", "Candidata"
        APROBADA = "aprobada", "Aprobada"
        ARCHIVADA = "archivada", "Archivada"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="actividades",
    )
    tema = models.ForeignKey(
        "conocimiento.Tema",
        on_delete=models.CASCADE,
        related_name="actividades",
    )
    tipo = models.CharField(max_length=32, choices=Tipo.choices)
    enunciado = models.TextField()
    respuesta_esperada = models.TextField()
    criterios = models.TextField(blank=True, default="")
    estado = models.CharField(
        max_length=16,
        choices=Estado.choices,
        default=Estado.APROBADA,
    )
    apunte_origen = models.ForeignKey(
        "cuaderno.Apunte",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="actividades",
    )
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado", "id"]

    def __str__(self):
        return self.enunciado[:60]


class Intento(models.Model):
    class TipoError(models.TextChoices):
        CONCEPTUAL = "conceptual", "Conceptual"
        PROCEDIMENTAL = "procedimental", "Procedimental"
        DESCUIDO = "descuido", "Descuido"

    id = models.UUIDField(primary_key=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="intentos",
    )
    actividad = models.ForeignKey(
        Actividad,
        on_delete=models.CASCADE,
        related_name="intentos",
    )
    momento = models.DateTimeField()
    respuesta = models.TextField(blank=True, default="")
    resultado = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)],
    )
    confianza_previa = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    tiempo_ms = models.PositiveIntegerField()
    nivel_ayuda = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(3)],
    )
    tipo_error = models.CharField(
        max_length=16,
        choices=TipoError.choices,
        null=True,
        blank=True,
    )
    sesion = models.UUIDField()
    recibido_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["momento", "id"]

    def save(self, *args, **kwargs):
        if not self._state.adding or (
            self.pk is not None and Intento.objects.filter(pk=self.pk).exists()
        ):
            raise ValidationError("Los intentos son inmutables y solo admiten creacion.")
        return super().save(*args, **kwargs)
