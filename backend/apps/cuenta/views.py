from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import LoginSerializer


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"estado": "ok"})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = authenticate(
            request._request,
            username=serializer.validated_data["usuario"],
            password=serializer.validated_data["clave"],
        )
        if usuario is None or not usuario.is_active:
            return Response(
                {"codigo": "credenciales_invalidas", "detalle": "Usuario o clave incorrectos."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request._request, usuario)
        return Response({"autenticado": True, "usuario": usuario.get_username()})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request._request)
        return Response({"autenticado": False, "usuario": None})


class SesionView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            return Response({"autenticado": True, "usuario": request.user.get_username()})
        return Response({"autenticado": False, "usuario": None})
