from rest_framework import generics, status, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Candidate, Test
from .serializers import CandidateSerializer


class IsSuperuserOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and (request.user.is_superuser or request.user.is_staff))


class CandidatesViewSet(viewsets.ModelViewSet):
    queryset = Candidate.objects.all().order_by("date_joined")
    serializer_class = CandidateSerializer
    permission_classes = [IsSuperuserOrAdmin]
    
    
class CandidateCreateView(generics.CreateAPIView):
    permission_classes = [IsSuperuserOrAdmin]
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer


class CandidateUpdateView(generics.UpdateAPIView):
    permission_classes = [IsSuperuserOrAdmin]
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    lookup_field = "pk" 


class AssignTestView(APIView):
    permission_classes = [IsSuperuserOrAdmin]
    def post(self, request, pk):
        try:
            candidate = Candidate.objects.get(pk=pk)
            test_id = request.data.get("test_id")
            test = Test.objects.get(id=test_id)
            candidate.test = test
            candidate.status = "registered"
            candidate.save()
            if test.status != "completed":
                test.registered_seats += 1
                test.save()
                
            return Response(CandidateSerializer(candidate).data, status=status.HTTP_200_OK)
        except Candidate.DoesNotExist:
            return Response({"error": "Candidate not found"}, status=status.HTTP_404_NOT_FOUND)
        except Test.DoesNotExist:
            return Response({"error": "Test not found"}, status=status.HTTP_404_NOT_FOUND)


class CanDeleteView(generics.DestroyAPIView):
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
    
    def perform_destroy(self, instance):
        if instance.test:
            if instance.test.status != "completed":
                instance.test.registered_seats += 1
                instance.test.save()
            instance.test.registered_seats -= 1
            instance.test.save()
            
        instance.delete()
        

class CandidateDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        candidate = Candidate.objects.get(id = request.user.id)
        if candidate:
            return Response(CandidateSerializer(candidate).data, status=status.HTTP_200_OK)