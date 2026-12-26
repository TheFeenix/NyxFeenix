from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    ActividadViewSet,
    ColaView,
    IntentoDetalleView,
    IntentoListaCrearView,
    IntentoLoteView,
)

router = SimpleRouter()
router.register("actividades", ActividadViewSet, basename="actividad")

urlpatterns = [
    *router.urls,
    path("intentos/", IntentoListaCrearView.as_view(), name="intento-list"),
    path("intentos/lote/", IntentoLoteView.as_view(), name="intento-lote"),
    path("intentos/<uuid:pk>/", IntentoDetalleView.as_view(), name="intento-detail"),
    path("cola/", ColaView.as_view(), name="cola"),
]
