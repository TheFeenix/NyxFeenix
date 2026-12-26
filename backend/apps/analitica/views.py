from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.conocimiento.servicios import obtener_tema

from .servicios import calcular_resumen


class ResumenMetricasView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tema_param = request.query_params.get("tema")
        tema_id = None
        if tema_param is not None:
            if not tema_param.isdigit():
                raise ValidationError({"tema": "Debe ser un identificador entero."})
            tema_id = int(tema_param)
            if obtener_tema(request.user, tema_id) is None:
                raise NotFound("Tema no encontrado.")
        return Response(calcular_resumen(request.user, tema_id=tema_id))
