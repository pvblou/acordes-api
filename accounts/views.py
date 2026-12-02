from django.conf import settings
from django.contrib.auth import get_user_model
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenObtainPairView,
    TokenRefreshView,
)

from .serializers import GoogleLoginSerializer, RegisterSerializer, UserSerializer

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Crea un usuario nuevo."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_scope = "auth"


class LoginView(TokenObtainPairView):
    """Entrega access y refresh token (JWT) con usuario y contraseña."""

    throttle_scope = "auth"


class RefreshView(TokenRefreshView):
    throttle_scope = "auth"


class LogoutView(TokenBlacklistView):
    """Envía el refresh token para invalidarlo (blacklist)."""

    throttle_scope = "auth"


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


def _unique_username(email):
    base = email.split("@")[0][:130] or "usuario"
    username, n = base, 1
    while User.objects.filter(username=username).exists():
        username = f"{base}{n}"
        n += 1
    return username


class GoogleLoginView(APIView):
    """
    Integración externa: Google OAuth.
    El frontend obtiene un `id_token` con Google Identity Services y lo envía aquí.
    El servidor lo verifica contra Google y entrega JWT propios (Simple JWT).
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"
    serializer_class = GoogleLoginSerializer

    def post(self, request):
        serializer = GoogleLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not settings.GOOGLE_CLIENT_ID:
            return Response(
                {"detail": "Google OAuth no está configurado (falta GOOGLE_CLIENT_ID)."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            info = google_id_token.verify_oauth2_token(
                serializer.validated_data["id_token"],
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,  # valida audiencia, firma y expiración
            )
        except ValueError:
            return Response({"detail": "Token de Google inválido."}, status=status.HTTP_401_UNAUTHORIZED)

        if not info.get("email") or not info.get("email_verified"):
            return Response(
                {"detail": "La cuenta de Google no tiene un correo verificado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = info["email"].lower()
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User(
                username=_unique_username(email),
                email=email,
                first_name=info.get("given_name", ""),
                last_name=info.get("family_name", ""),
            )
            user.set_unusable_password()
            user.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user": UserSerializer(user).data,
            }
        )
