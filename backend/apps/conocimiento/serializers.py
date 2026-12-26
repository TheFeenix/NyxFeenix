from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Tema


class TemaSerializer(serializers.ModelSerializer):
    retencion_deseada = serializers.DecimalField(
        max_digits=3,
        decimal_places=2,
        min_value=Decimal("0.70"),
        max_value=Decimal("0.99"),
        required=False,
    )

    class Meta:
        model = Tema
        fields = [
            "id",
            "nombre",
            "objetivo",
            "fecha_objetivo",
            "retencion_deseada",
            "archivado",
            "creado",
        ]
        read_only_fields = ["id", "creado"]

    def validate_fecha_objetivo(self, value):
        if value is not None and value < timezone.localdate():
            raise serializers.ValidationError("La fecha objetivo no puede ser anterior a hoy.")
        return value
