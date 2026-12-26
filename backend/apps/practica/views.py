from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Actividad, Intento
from .serializers import ActividadSerializer, IntentoLoteSerializer, IntentoSerializer
from .servicios import cola, reconstruir_estado_de_actividad, registrar_lote


class ActividadViewSet(viewsets.ModelViewSet):
    serializer_class = ActividadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Actividad.objects.filter(usuario=self.request.user)
        tema = self.request.query_params.get("tema")
        if tema is not None:
            if not tema.isdigit():
                raise ValidationError({"tema": "Debe ser un identificador entero."})
            qs = qs.filter(tema_id=int(tema))
        return qs

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    def destroy(self, request, *args, **kwargs):
        actividad = self.get_object()
        if actividad.estado != Actividad.Estado.ARCHIVADA:
            actividad.estado = Actividad.Estado.ARCHIVADA
            actividad.save(update_fields=["estado"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class IntentoListaCrearView(generics.ListCreateAPIView):
    serializer_class = IntentoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Intento.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        try:
            intento = serializer.save(usuario=self.request.user)
        except (DjangoValidationError, IntegrityError):
            raise ValidationError({"id": "Ya existe un intento con este identificador."})
        reconstruir_estado_de_actividad(self.request.user, intento.actividad_id)


class IntentoDetalleView(generics.RetrieveAPIView):
    serializer_class = IntentoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        return Intento.objects.filter(usuario=self.request.user)


class IntentoLoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = IntentoLoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resultado = registrar_lote(
            request.user,
            serializer.validated_data["intentos"],
            contexto_request=request,
        )
        return Response(resultado)


def _entero_no_negativo(valor: str | None, por_defecto: int, nombre: str) -> int:
    if valor is None:
        return por_defecto
    if not valor.isdigit():
        raise ValidationError({nombre: "Debe ser un entero no negativo."})
    return int(valor)


class ColaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dias = _entero_no_negativo(request.query_params.get("dias"), 2, "dias")
        limite_nuevas = _entero_no_negativo(
            request.query_params.get("limite_nuevas"),
            10,
            "limite_nuevas",
        )
        ahora = timezone.now()
        items = cola(request.user, ahora, dias_adelante=dias, limite_nuevas=limite_nuevas)
        return Response(
            {
                "generada_en": ahora.isoformat(),
                "items": [
                    {
                        "actividad": ActividadSerializer(item["actividad"]).data,
                        "proximo_repaso": (
                            item["proximo_repaso"].isoformat()
                            if item["proximo_repaso"] is not None
                            else None
                        ),
                        "nueva": item["nueva"],
                    }
                    for item in items
                ],
            }
        )
