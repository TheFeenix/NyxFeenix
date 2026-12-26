from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Tema
from .serializers import TemaSerializer


class TemaViewSet(viewsets.ModelViewSet):
    serializer_class = TemaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Tema.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    def destroy(self, request, *args, **kwargs):
        tema = self.get_object()
        if not tema.archivado:
            tema.archivado = True
            tema.save(update_fields=["archivado"])
        return Response(status=status.HTTP_204_NO_CONTENT)
