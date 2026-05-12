from rest_framework import generics, permissions, viewsets, status
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import RegisterSerializer, EmailTokenObtainPairSerializer, UserSerializer
from django.contrib.auth import get_user_model
from rest_framework.response import Response
from common.permissions import IsSuperuserOrAdmin, IsSuperuser

User = get_user_model()


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.admins.all().order_by("date_joined")
    serializer_class = UserSerializer
    permission_classes = [IsSuperuserOrAdmin]


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [IsSuperuser]


class UpdatePasswordView(generics.UpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, *args, **kwargs):
        user = request.user
        new_password = request.data.get("password")

        if not new_password:
            return Response({"error": "Password is required"}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save(update_fields=["password"])
        return Response({"message": "Password updated successfully"})


class UserUpdateView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [IsSuperuser]
    lookup_field = "pk"


class UserDeleteView(generics.DestroyAPIView):
    queryset = User.objects.only("id")
    serializer_class = RegisterSerializer
    permission_classes = [IsSuperuser]
    lookup_field = "pk"


class CurrentUserView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        return Response({
            "id": user.id,
            "email": user.email,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        })
