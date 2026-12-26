from django.urls import path

from .views import ResumenMetricasView

urlpatterns = [
    path("metricas/resumen/", ResumenMetricasView.as_view(), name="metricas-resumen"),
]
