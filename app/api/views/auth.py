from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.serializers import (
    LoginSerializer,
    RegisterSerializer,
    RegisterStudioSerializer,
    UserSerializer,
)


class RegisterView(CreateAPIView):
    """Create a new user account. Does not log the user in."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class RegisterStudioView(CreateAPIView):
    """Create a studio account. The studio starts PENDING until an admin verifies it."""

    serializer_class = RegisterStudioSerializer
    permission_classes = [AllowAny]


@method_decorator(ensure_csrf_cookie, name="dispatch")
class LoginView(APIView):
    """
    Check credentials and start a session.

    Sets the `sessionid` cookie and a `csrftoken` cookie. Send the csrftoken
    value back in the `X-CSRFToken` header on later POSTs (e.g. logout).
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """End the current session."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
