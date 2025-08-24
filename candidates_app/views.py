from rest_framework import generics, status, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Candidate, Test, CandidateAnswers
from .serializers import CandidateSerializer, CandidateAnswerSerializer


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
    

class CandidateAnswerUpdateView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CandidateAnswerSerializer
    queryset = CandidateAnswers.objects.all()

    def post(self, request, *args, **kwargs):
        candidate_id = request.data.get('candidate')
        if not candidate_id:
            return Response({"detail": "Candidate ID is required."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            candidate = Candidate.objects.get(pk=candidate_id)
        except Candidate.DoesNotExist:
            return Response({"detail": "Candidate not found."}, status=status.HTTP_404_NOT_FOUND)

     
        answer_obj, created = CandidateAnswers.objects.get_or_create(candidate=candidate)
        

        serializer = self.get_serializer(answer_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        if request.data.get("listening_answer"):
            candidate.test_listening = True
            candidate.save(update_fields=['test_listening'])
        if request.data.get("reading_answer"):
            candidate.test_reading = True
            candidate.save(update_fields=['test_reading'])
        if request.data.get("writing_task_1") or request.data.get("writing_task_2"):
            candidate.test_writing = True
            candidate.save(update_fields=['test_writing'])
            
        
        
        
        return Response(serializer.data, status=status.HTTP_200_OK)