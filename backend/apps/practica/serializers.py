from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from apps.conocimiento.servicios import obtener_tema
from apps.cuaderno.servicios import obtener_apunte

from .models import Actividad, Intento


class ActividadSerializer(serializers.ModelSerializer):
    tema = serializers.IntegerField(source="tema_id")
    apunte_origen = serializers.IntegerField(
        source="apunte_origen_id",
        required=False,
        allow_null=True,
    )
    criterios = serializers.CharField(allow_blank=True, required=False, default="")

    class Meta:
        model = Actividad
        fields = [
            "id",
            "tema",
            "tipo",
            "enunciado",
            "respuesta_esperada",
            "criterios",
            "estado",
            "apunte_origen",
            "creado",
        ]
        read_only_fields = ["id", "creado"]

    def validate_tema(self, value):
        if obtener_tema(self.context["request"].user, value) is None:
            raise serializers.ValidationError("Tema no encontrado.")
        return value

    def validate(self, attrs):
        usuario = self.context["request"].user
        tema_id = attrs.get("tema_id", self.instance.tema_id if self.instance else None)
        apunte_origen_id = attrs.get(
            "apunte_origen_id",
            self.instance.apunte_origen_id if self.instance else None,
        )
        if apunte_origen_id is not None:
            apunte = obtener_apunte(usuario, apunte_origen_id)
            if apunte is None:
                raise serializers.ValidationError({"apunte_origen": "Apunte no encontrado."})
            if apunte.tema_id != tema_id:
                raise serializers.ValidationError(
                    {"apunte_origen": "El apunte de origen debe pertenecer al mismo tema."}
                )
        return attrs


class IntentoSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField()
    actividad = serializers.IntegerField(source="actividad_id")
    respuesta = serializers.CharField(
        allow_blank=True,
        required=False,
        default="",
        trim_whitespace=False,
    )
    resultado = serializers.IntegerField(min_value=1, max_value=4)
    confianza_previa = serializers.IntegerField(
        min_value=1,
        max_value=5,
        required=False,
        allow_null=True,
    )
    tiempo_ms = serializers.IntegerField(min_value=0)
    nivel_ayuda = serializers.IntegerField(
        min_value=0,
        max_value=3,
        required=False,
        default=0,
    )
    tipo_error = serializers.ChoiceField(
        choices=Intento.TipoError.choices,
        required=False,
        allow_null=True,
    )
    sesion = serializers.UUIDField()

    class Meta:
        model = Intento
        fields = [
            "id",
            "actividad",
            "momento",
            "respuesta",
            "resultado",
            "confianza_previa",
            "tiempo_ms",
            "nivel_ayuda",
            "tipo_error",
            "sesion",
            "recibido_en",
        ]
        read_only_fields = ["recibido_en"]

    def validate_id(self, value):
        if Intento.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Ya existe un intento con este identificador.")
        return value

    def validate_momento(self, value):
        if value > timezone.now() + timedelta(minutes=5):
            raise serializers.ValidationError(
                "El momento del intento no puede estar mas de 5 minutos en el futuro."
            )
        return value

    def validate_actividad(self, value):
        usuario = self.context["request"].user
        if not Actividad.objects.filter(usuario=usuario, pk=value).exists():
            raise serializers.ValidationError("Actividad no encontrada.")
        return value


class IntentoLoteItemSerializer(IntentoSerializer):
    confianza_previa = serializers.IntegerField(
        min_value=1,
        max_value=5,
        required=False,
        allow_null=True,
        default=None,
    )
    tipo_error = serializers.ChoiceField(
        choices=Intento.TipoError.choices,
        required=False,
        allow_null=True,
        default=None,
    )

    def validate_id(self, value):
        return value


class IntentoLoteSerializer(serializers.Serializer):
    intentos = serializers.ListField(child=serializers.DictField(), max_length=200)
