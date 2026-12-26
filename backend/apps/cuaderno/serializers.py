from rest_framework import serializers

from apps.conocimiento.servicios import obtener_tema

from .models import Apunte, VersionApunte


class ApunteSerializer(serializers.ModelSerializer):
    tema = serializers.IntegerField(source="tema_id")
    contenido = serializers.CharField(
        allow_blank=True,
        required=False,
        default="",
        trim_whitespace=False,
    )

    class Meta:
        model = Apunte
        fields = [
            "id",
            "tema",
            "titulo",
            "contenido",
            "version",
            "privado",
            "creado",
            "modificado",
        ]
        read_only_fields = ["id", "version", "creado", "modificado"]

    def validate_tema(self, value):
        if obtener_tema(self.context["request"].user, value) is None:
            raise serializers.ValidationError("Tema no encontrado.")
        return value


class ApunteActualizarSerializer(serializers.Serializer):
    version_base = serializers.IntegerField(min_value=1)
    tema = serializers.IntegerField(source="tema_id", required=False)
    titulo = serializers.CharField(max_length=200, required=False)
    contenido = serializers.CharField(
        allow_blank=True,
        required=False,
        trim_whitespace=False,
    )
    privado = serializers.BooleanField(required=False)

    def validate_tema(self, value):
        if obtener_tema(self.context["request"].user, value) is None:
            raise serializers.ValidationError("Tema no encontrado.")
        return value


class VersionApunteSerializer(serializers.ModelSerializer):
    class Meta:
        model = VersionApunte
        fields = ["id", "version", "contenido", "fecha"]
        read_only_fields = ["id", "version", "contenido", "fecha"]
