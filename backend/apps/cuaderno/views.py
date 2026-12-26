from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Apunte
from .serializers import (
    ApunteActualizarSerializer,
    ApunteSerializer,
    VersionApunteSerializer,
)
from .servicios import ConflictoDeVersionError, actualizar_apunte, crear_apunte


class ApunteViewSet(viewsets.ModelViewSet):
    serializer_class = ApunteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Apunte.objects.filter(usuario=self.request.user)
        tema = self.request.query_params.get("tema")
        if tema is not None:
            if not tema.isdigit():
                raise ValidationError({"tema": "Debe ser un identificador entero."})
            qs = qs.filter(tema_id=int(tema))
        modificado_desde = self.request.query_params.get("modificado_desde")
        if modificado_desde is not None:
            fecha = parse_datetime(modificado_desde)
            if fecha is None:
                raise ValidationError({"modificado_desde": "Debe ser una fecha ISO valida."})
            if timezone.is_naive(fecha):
                fecha = timezone.make_aware(fecha, timezone.get_current_timezone())
            qs = qs.filter(modificado__gte=fecha)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        apunte = crear_apunte(usuario=request.user, **serializer.validated_data)
        return Response(ApunteSerializer(apunte).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        apunte = self.get_object()
        serializer = ApunteActualizarSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        datos = dict(serializer.validated_data)
        version_base = datos.pop("version_base")
        try:
            actualizado = actualizar_apunte(
                usuario=request.user,
                apunte_id=apunte.pk,
                version_base=version_base,
                campos=datos,
            )
        except ConflictoDeVersionError as error:
            return Response(
                {
                    "codigo": "conflicto_de_version",
                    "detalle": "El apunte fue modificado desde una version mas reciente.",
                    "actual": ApunteSerializer(error.actual).data,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(ApunteSerializer(actualizado).data)

    @action(detail=True, methods=["get"], url_path="versiones")
    def versiones(self, request, pk=None):
        apunte = self.get_object()
        qs = apunte.versiones.all()
        pagina = self.paginate_queryset(qs)
        if pagina is not None:
            return self.get_paginated_response(VersionApunteSerializer(pagina, many=True).data)
        return Response(VersionApunteSerializer(qs, many=True).data)
