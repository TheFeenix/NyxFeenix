from django.urls import path

from .views import CsrfView, LoginView, LogoutView, SesionView

urlpatterns = [
    path("sesion/csrf/", CsrfView.as_view(), name="sesion-csrf"),
    path("sesion/login/", LoginView.as_view(), name="sesion-login"),
    path("sesion/logout/", LogoutView.as_view(), name="sesion-logout"),
    path("sesion/", SesionView.as_view(), name="sesion"),
]
