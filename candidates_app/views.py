import json
from django.core.mail import EmailMultiAlternatives
from rest_framework import generics, status, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Candidate, Test, CandidateAnswers
from .serializers import CandidateSerializer, CandidateAnswerSerializer
from .utils import convert_to_band_score_reading, listening_raw_to_band

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from config.settings import EMAIL_HOST_USER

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
            subject = f"You have been assigned to {test.name}"
            html_message = render_to_string("emails/test_assigned.html", {
                "candidate": candidate,
                "test": test
            })
            plain_message = strip_tags(html_message)

            send_mail(
                subject,
                plain_message,
                EMAIL_HOST_USER,  
                [candidate.email],            
                html_message=html_message,
            )

            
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
        
        # if request.data.get("listening_answer"):
        #     candidate.test_listening = True
        #     candidate.save(update_fields=['test_listening'])
        # if request.data.get("reading_answer"):
        #     candidate.test_reading = True
        #     candidate.save(update_fields=['test_reading'])
        # if request.data.get("writing_task_1") or request.data.get("writing_task_2"):
        #     candidate.test_writing = True
        #     candidate.save(update_fields=['test_writing'])
            
        
        
        
        return Response(serializer.data, status=status.HTTP_200_OK)
    

class MarkCandidateScoreView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, candidate_id):
        try:
            candidate = Candidate.objects.get(pk=candidate_id)
        except Candidate.DoesNotExist:
            return Response({"detail": "Candidate not found."}, status=status.HTTP_404_NOT_FOUND)

        if not candidate.test:
            return Response({"detail": "Candidate is not assigned to a test."}, status=status.HTTP_400_BAD_REQUEST)

        test = candidate.test
        try:
            answers = candidate.answer
        except CandidateAnswers.DoesNotExist:
            return Response({
                "candidate": candidate.id,
                "reading_score": 0,
                "reading_band": 0,
                "listening_score": 0,
                "listening_band": 0,
                "writing_task_1_score": 0,
                "writing_task_2_score": 0,
            }, status=status.HTTP_200_OK)

    
        reading_score = 0
        if hasattr(test, "reading") and test.reading.answer_sheet:
            correct_answers = json.loads(test.reading.answer_sheet)
            candidate_answers = json.loads(answers.reading_answer or "{}")

            for q, correct in correct_answers.items():
                try:
                    if candidate_answers.get(q, "").strip().lower() == str(correct).strip().lower():
                        reading_score += 1
                except:
                    pass

        reading_band = convert_to_band_score_reading(reading_score)


        listening_score = 0
        if hasattr(test, "listening") and test.listening.answer_sheet:
            correct_answers = json.loads(test.listening.answer_sheet)
            candidate_answers = json.loads(answers.listening_answer or "{}")

            for q, correct in correct_answers.items():
                try:
                    if candidate_answers.get(q, "").strip().lower() == str(correct).strip().lower():
                        listening_score += 1
                except:
                    pass

        listening_band = listening_raw_to_band(listening_score)

        writing_task_1_score = answers.writing_task_1_score or 0
        writing_task_2_score = answers.writing_task_2_score or 0

        # Save scores
        answers.reading_score = reading_band
        answers.listening_score = listening_band
        answers.writing_task_1_score = writing_task_1_score
        answers.writing_task_2_score = writing_task_2_score
        answers.save()

        return Response({
            "candidate": candidate.id,
            "reading_score": reading_score,
            "listening_score": listening_score,
            "writing_task_1_score": writing_task_1_score,
            "writing_task_2_score": writing_task_2_score,
        }, status=status.HTTP_200_OK)


class TestResultsView(APIView):
    permission_classes = [IsSuperuserOrAdmin]
    def get(self, request, id):
        test_ = Test.objects.get(id = id)
        print(test_)
        canidates = []
        if test_:
            canidates = [CandidateSerializer(candidate).data for candidate in test_.candidates.all()]
            
        return Response({"candidates":canidates})
    
    def round_to_ielts_band(self, score: float) -> float:
        if score is None:
            return 0
        return round(score * 2) / 2
    
    def post(self, request, id):
        body = request.data  
        candidate_id = body.get("candidateId")
        grades = body.get("grades")

        candidate = Candidate.objects.get(id = candidate_id)
        
        asnwer = None
        try:
            answer = candidate.answer  
            answer.writing_task_1_score = grades.get("task1Score", 0)
            answer.writing_task_2_score = grades.get("task2Score", 0)
            answer.save()
        except:
            answer = CandidateAnswers.objects.create(candidate = candidate).save()
            print(answer)
            answer.writing_task_1_score = grades.get("task1Score", 0)
            answer.writing_task_2_score = grades.get("task2Score", 0)
            answer.save()
        
        writing_scores = []

        if candidate.answer.writing_task_1_score:
            writing_scores.append(candidate.answer.writing_task_1_score)

        if candidate.answer.writing_task_2_score:
            writing_scores.append(candidate.answer.writing_task_2_score)

        raw_writing = sum(writing_scores) / len(writing_scores) if writing_scores else 0
        writing = self.round_to_ielts_band(raw_writing)
        
        context = {
            "candidate": candidate,
            "test": candidate.test,
            "reading": 8,
            "listening": 8.5,
            "writing": writing
        }


        html_content = render_to_string("emails/test_result.html", context)
        text_content = f"""
            Hello {candidate.full_name},

            Here are your test results for {candidate.test.name}:

            Reading Score: {context['reading']}
            Listening Score: {context['listening']}
            Writing : {context['writing']}

            Best regards,
            The Wester Team
            """

        subject = f"Your Test Results - {candidate.test.name}"
        from_email = "noreply@wester.com"
        to_email = [candidate.email]

        email = EmailMultiAlternatives(subject, text_content, from_email, to_email)
        email.attach_alternative(html_content, "text/html")
        email.send()

        return Response({"message": "Grades saved successfully"}, status=status.HTTP_201_CREATED)