from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import generics, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Actividad, Intento
from .serializers import ActividadSerializer, IntentoSerializer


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
            serializer.save(usuario=self.request.user)
        except (DjangoValidationError, IntegrityError):
            raise ValidationError({"id": "Ya existe un intento con este identificador."})


class IntentoDetalleView(generics.RetrieveAPIView):
    serializer_class = IntentoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        return Intento.objects.filter(usuario=self.request.user)
