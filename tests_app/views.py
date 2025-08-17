from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import viewsets, permissions, status,generics

from .models import Test
from .serializers import TestSerializer

class IsSuperuserOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and (request.user.is_superuser or request.user.is_staff))


class TestViewSet(viewsets.ModelViewSet):
    queryset = Test.objects.all().order_by("date_time")
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    


class CreateTestView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = TestSerializer(data=request.data)
        if serializer.is_valid():
            test = serializer.save()
            return Response(TestSerializer(test).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TestDetailView(generics.RetrieveAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    lookup_field = "pk"
    

class TestUpdateView(generics.UpdateAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class TestDeleteView(generics.DestroyAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
