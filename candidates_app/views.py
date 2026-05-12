import json
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, status, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Candidate, Test, CandidateAnswers, SpeakingRecording
from .serializers import CandidateSerializer, CandidateListSerializer, CandidateAnswerSerializer
from .utils import (
    convert_to_band_score_reading, listening_raw_to_band,
    calculate_section_score, send_resend_email, send_resend_test_result,
    send_section_result_email,
)
from common.permissions import IsSuperuserOrAdmin


def _auto_grade_and_notify(candidate, submitted_data):
    """Auto-grade reading/listening after submission and email the candidate."""
    try:
        candidate_full = Candidate.objects.select_related(
            "test__reading", "test__listening", "answer"
        ).get(pk=candidate.pk)
        test = candidate_full.test
        if not test:
            return
        answers = candidate_full.answer

        graded = False
        if submitted_data.get("reading_answer"):
            reading_obj = getattr(test, "reading", None)
            raw = calculate_section_score(
                reading_obj.answer_sheet if reading_obj else None,
                answers.reading_answer
            )
            answers.reading_score = convert_to_band_score_reading(raw)
            answers.save(update_fields=["reading_score"])
            graded = True

        if submitted_data.get("listening_answer"):
            listening_obj = getattr(test, "listening", None)
            raw = calculate_section_score(
                listening_obj.answer_sheet if listening_obj else None,
                answers.listening_answer
            )
            answers.listening_score = listening_raw_to_band(raw)
            answers.save(update_fields=["listening_score"])
            graded = True

        if graded:
            send_section_result_email(candidate_full, answers)
    except Exception:
        pass  # Never block the main response due to email/grading failure


class CandidatesViewSet(viewsets.ModelViewSet):
    queryset = Candidate.objects.select_related("test", "answer").order_by("-date_joined")
    permission_classes = [IsSuperuserOrAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return CandidateListSerializer
        return CandidateSerializer
    
    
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
            candidate = Candidate.objects.select_related("test").get(pk=pk)
            test_id = request.data.get("test_id")
            test = Test.objects.get(id=test_id)

            same_test = candidate.test_id == test.id

            # Decrement old test seat when switching to a different test
            if candidate.test and not same_test and candidate.test.status != "completed":
                candidate.test.registered_seats = max(0, candidate.test.registered_seats - 1)
                candidate.test.save(update_fields=["registered_seats"])

            candidate.test = test
            candidate.status = "registered"
            # Only reset section flags when switching to a different test
            if not same_test:
                candidate.test_reading = False
                candidate.test_listening = False
                candidate.test_writing = False
            candidate.save()

            # Clear old answers when reassigning to a different test
            if not same_test:
                CandidateAnswers.objects.filter(candidate=candidate).update(
                    reading_answer='{}',
                    listening_answer='{}',
                    writing_task_1='',
                    writing_task_2='',
                    reading_score=0,
                    listening_score=0,
                    writing_task_1_score=0,
                    writing_task_2_score=0,
                    speaking_score=0,
                )

            # Only increment seat when assigning to a new/different test
            if not same_test and test.status != "completed":
                test.registered_seats += 1
                test.save(update_fields=["registered_seats"])

            send_resend_email(candidate, test)

            # Re-fetch with relations for the response
            candidate.refresh_from_db()
            return Response(CandidateSerializer(candidate).data, status=status.HTTP_200_OK)

        except Candidate.DoesNotExist:
            return Response({"error": "Candidate not found"}, status=status.HTTP_404_NOT_FOUND)
        except Test.DoesNotExist:
            return Response({"error": "Test not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CanDeleteView(generics.DestroyAPIView):
    queryset = Candidate.objects.select_related("test")
    serializer_class = CandidateSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"

    def perform_destroy(self, instance):
        if instance.test and instance.test.status != "completed":
            instance.test.registered_seats = max(0, instance.test.registered_seats - 1)
            instance.test.save(update_fields=["registered_seats"])
        instance.delete()
        

class CandidateDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            candidate = Candidate.objects.select_related(
                "test__reading", "test__listening", "test__writing", "answer"
            ).prefetch_related(
                "test__reading__passages",
                "test__listening__parts",
                "test__writing__tasks",
            ).get(id=request.user.id)
            return Response(CandidateSerializer(candidate).data, status=status.HTTP_200_OK)
        except Candidate.DoesNotExist:
            return Response({"detail": "Candidate not found."}, status=status.HTTP_404_NOT_FOUND)
    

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

        # Consolidate flag updates into a single save
        update_fields = []
        if request.data.get("listening_answer"):
            candidate.test_listening = True
            update_fields.append('test_listening')
        if request.data.get("reading_answer"):
            candidate.test_reading = True
            update_fields.append('test_reading')
        if request.data.get("writing_task_1") or request.data.get("writing_task_2"):
            candidate.test_writing = True
            update_fields.append('test_writing')
        if update_fields:
            candidate.save(update_fields=update_fields)

        # Auto-grade reading/listening and email results immediately
        _auto_grade_and_notify(candidate, request.data)

        return Response(serializer.data, status=status.HTTP_200_OK)
    

class MarkCandidateScoreView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, candidate_id):
        try:
            candidate = Candidate.objects.select_related("test__reading", "test__listening", "answer").get(pk=candidate_id)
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

        # Reading
        reading_obj = getattr(test, "reading", None)
        reading_score = calculate_section_score(
            reading_obj.answer_sheet if reading_obj else None,
            answers.reading_answer
        )
        reading_band = convert_to_band_score_reading(reading_score)

        # Listening
        listening_obj = getattr(test, "listening", None)
        listening_score = calculate_section_score(
            listening_obj.answer_sheet if listening_obj else None,
            answers.listening_answer
        )
        listening_band = listening_raw_to_band(listening_score)

        # Writing
        writing_task_1_score = answers.writing_task_1_score or 0
        writing_task_2_score = answers.writing_task_2_score or 0

        answers.reading_score = reading_band
        answers.listening_score = listening_band
        answers.save(update_fields=["reading_score", "listening_score"])

        return Response({
            "candidate": candidate.id,
            "reading_score": reading_score,
            "reading_band": reading_band,
            "listening_score": listening_score,
            "listening_band": listening_band,
            "writing_task_1_score": writing_task_1_score,
            "writing_task_2_score": writing_task_2_score,
        }, status=status.HTTP_200_OK)


class TestResultsView(APIView):
    permission_classes = [IsSuperuserOrAdmin]

    def get(self, request, id):
        try:
            test_ = Test.objects.prefetch_related(
                "candidates__answer",
                "reading",
                "listening",
                "writing__tasks",
            ).get(id=id)
        except Test.DoesNotExist:
            return Response({"error": "Test not found"}, status=status.HTTP_404_NOT_FOUND)

        candidates = [CandidateListSerializer(c).data for c in test_.candidates.all()]
        return Response({"candidates": candidates})

    def round_to_ielts_band(self, score: float) -> float:
        if score is None:
            return 0
        return round(score * 2) / 2

    def post(self, request, id):
        body = request.data
        candidate_id = body.get("candidateId")
        grades = body.get("grades", {})

        try:
            candidate = Candidate.objects.select_related("answer", "test").get(id=candidate_id)
        except Candidate.DoesNotExist:
            return Response({"detail": "Candidate not found."}, status=status.HTTP_404_NOT_FOUND)

        answer, _ = CandidateAnswers.objects.get_or_create(candidate=candidate)

        answer.writing_task_1_score = grades.get("task1Score", 0)
        answer.writing_task_2_score = grades.get("task2Score", 0)

        update_fields = ["writing_task_1_score", "writing_task_2_score"]

        # Only update speaking_score if explicitly provided — don't overwrite with 0
        if "speaking_score" in body:
            answer.speaking_score = body["speaking_score"]
            update_fields.append("speaking_score")

        answer.save(update_fields=update_fields)

        # Re-fetch to get current speaking_score in case it wasn't updated above
        answer.refresh_from_db()

        writing_scores = []
        total_weight = 0
        if answer.writing_task_1_score:
            writing_scores.append(answer.writing_task_1_score * 1)
            total_weight += 1
        if answer.writing_task_2_score:
            writing_scores.append(answer.writing_task_2_score * 2)
            total_weight += 2

        raw_writing = sum(writing_scores) / total_weight if total_weight else 0
        writing = self.round_to_ielts_band(raw_writing)

        context = {
            "candidate": candidate,
            "test": candidate.test,
            "reading": answer.reading_score,
            "listening": answer.listening_score,
            "writing": writing,
            "speaking": answer.speaking_score,
        }

        send_resend_test_result(candidate, context)

        return Response({"message": "Grades saved successfully"}, status=status.HTTP_200_OK)


class DashboardView(APIView):
    """Returns all stats needed for the admin dashboard in one request."""
    permission_classes = [IsSuperuserOrAdmin]

    def get(self, request):
        from tests_app.models import Test as TestModel
        tests = TestModel.objects.all()
        candidates = Candidate.objects.all()

        total_tests = tests.count()
        scheduled_tests = tests.filter(status="scheduled").count()
        completed_tests = tests.filter(status="completed").count()
        total_candidates = candidates.count()

        # Upcoming: scheduled, ordered by date
        upcoming = list(
            tests.filter(status="scheduled")
            .order_by("scheduled_time")
            .values("id", "name", "test_type", "scheduled_time", "venue",
                    "registered_seats", "max_seats", "status")[:5]
        )

        # Recently completed
        held = list(
            tests.filter(status="completed")
            .order_by("-scheduled_time")
            .annotate(candidate_count=Count("candidates"))
            .values("id", "name", "test_type", "scheduled_time",
                    "candidate_count", "status")[:5]
        )

        # Chart: candidates registered per month (last 6 months)
        from django.db.models.functions import TruncMonth
        monthly = (
            candidates
            .annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(academic=Count("id", filter=Q(test__test_type="academic")),
                      general=Count("id", filter=Q(test__test_type="general")))
            .order_by("month")
        )
        chart_labels = [m["month"].strftime("%b %Y") if m["month"] else "" for m in monthly]
        chart_academic = [m["academic"] for m in monthly]
        chart_general = [m["general"] for m in monthly]

        # Distribution
        academic_count = tests.filter(test_type="academic").count()
        general_count = tests.filter(test_type="general").count()

        return Response({
            "stats": {
                "totalTests": total_tests,
                "scheduledTests": scheduled_tests,
                "completedTests": completed_tests,
                "totalCandidates": total_candidates,
            },
            "upcomingTests": upcoming,
            "heldTests": held,
            "chart": {
                "labels": chart_labels,
                "academic": chart_academic,
                "general": chart_general,
            },
            "distribution": {
                "academic": academic_count,
                "general": general_count,
            }
        })


class RetakeTestView(APIView):
    """Reset a candidate's answers and section flags so they can retake."""
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, pk):
        sections = request.data.get("sections", ["reading", "listening", "writing"])

        try:
            candidate = Candidate.objects.select_related("answer", "test").get(pk=pk)
        except Candidate.DoesNotExist:
            return Response({"error": "Candidate not found"}, status=status.HTTP_404_NOT_FOUND)

        if not candidate.test:
            return Response({"error": "Candidate has no assigned test"}, status=status.HTTP_400_BAD_REQUEST)

        # Reset section flags
        update_fields = ["allowed_sections"]
        if "reading" in sections:
            candidate.test_reading = False
            update_fields.append("test_reading")
        if "listening" in sections:
            candidate.test_listening = False
            update_fields.append("test_listening")
        if "writing" in sections:
            candidate.test_writing = False
            update_fields.append("test_writing")

        candidate.allowed_sections = sections
        candidate.status = "registered"
        update_fields.append("status")
        candidate.save(update_fields=update_fields)

        # Clear the relevant answers
        try:
            answer = candidate.answer
            answer_update = []
            if "reading" in sections:
                answer.reading_answer = "{}"
                answer.reading_score = 0
                answer_update += ["reading_answer", "reading_score"]
            if "listening" in sections:
                answer.listening_answer = "{}"
                answer.listening_score = 0
                answer_update += ["listening_answer", "listening_score"]
            if "writing" in sections:
                answer.writing_task_1 = ""
                answer.writing_task_2 = ""
                answer.writing_task_1_score = 0
                answer.writing_task_2_score = 0
                answer_update += ["writing_task_1", "writing_task_2",
                                   "writing_task_1_score", "writing_task_2_score"]
            if answer_update:
                answer.save(update_fields=answer_update)
        except CandidateAnswers.DoesNotExist:
            pass

        # Send retake notification email
        try:
            send_resend_email(candidate, candidate.test)
        except Exception as e:
            # Log error but don't fail the request
            print(f"Failed to send retake email for candidate {candidate.id}: {str(e)}")

        return Response(CandidateListSerializer(candidate).data, status=status.HTTP_200_OK)


class AssignSectionsView(APIView):
    """Assign a test to a candidate with specific sections only."""
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, pk):
        try:
            candidate = Candidate.objects.select_related("test").get(pk=pk)
        except Candidate.DoesNotExist:
            return Response({"error": "Candidate not found"}, status=status.HTTP_404_NOT_FOUND)

        test_id = request.data.get("test_id")
        sections = request.data.get("sections", ["reading", "listening", "writing"])

        if not sections:
            return Response({"error": "At least one section required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            test = Test.objects.get(id=test_id)
        except Test.DoesNotExist:
            return Response({"error": "Test not found"}, status=status.HTTP_404_NOT_FOUND)

        same_test = candidate.test_id == test.id

        if candidate.test and not same_test and candidate.test.status != "completed":
            candidate.test.registered_seats = max(0, candidate.test.registered_seats - 1)
            candidate.test.save(update_fields=["registered_seats"])

        candidate.test = test
        candidate.status = "registered"
        candidate.allowed_sections = sections

        # Only reset flags for newly assigned sections that haven't been completed yet
        # Never reset a section the candidate already finished
        if "reading" in sections and not candidate.test_reading:
            candidate.test_reading = False
        if "listening" in sections and not candidate.test_listening:
            candidate.test_listening = False
        if "writing" in sections and not candidate.test_writing:
            candidate.test_writing = False

        candidate.save()

        if not same_test and test.status != "completed":
            test.registered_seats += 1
            test.save(update_fields=["registered_seats"])

        send_resend_email(candidate, test)
        candidate.refresh_from_db()
        return Response(CandidateListSerializer(candidate).data, status=status.HTTP_200_OK)


class CandidateResultsView(APIView):
    """
    Retrieve test results for the authenticated candidate.
    Includes all section scores and submission status.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get results for the authenticated candidate."""
        try:
            candidate = Candidate.objects.select_related(
                "test", "answer"
            ).get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if candidate has completed test
        if not candidate.test:
            return Response(
                {"detail": "No test assigned."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if any section has been completed
        if not (candidate.test_reading or candidate.test_listening or candidate.test_writing):
            return Response(
                {"detail": "No test sections completed yet."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Build results response
        answer = candidate.answer if hasattr(candidate, 'answer') else None
        
        results = {
            "candidate": {
                "id": candidate.id,
                "full_name": candidate.full_name,
                "email": candidate.email,
            },
            "test": {
                "id": candidate.test.id,
                "name": candidate.test.name,
                "test_type": candidate.test.test_type,
                "scheduled_time": candidate.test.scheduled_time,
                "venue": candidate.test.venue,
            },
            "sections_completed": {
                "reading": candidate.test_reading,
                "listening": candidate.test_listening,
                "writing": candidate.test_writing,
                "speaking": candidate.test_speaking,
            },
            "allowed_sections": candidate.allowed_sections or ['reading', 'listening', 'writing'],
            "scores": {
                "reading": {
                    "band": answer.reading_score if (answer and candidate.test_reading) else 0,
                    "completed": candidate.test_reading,
                },
                "listening": {
                    "band": answer.listening_score if (answer and candidate.test_listening) else 0,
                    "completed": candidate.test_listening,
                },
                "writing": {
                    "task_1_band": answer.writing_task_1_score if answer else 0,
                    "task_2_band": answer.writing_task_2_score if answer else 0,
                    "overall_band": self._calculate_writing_band(answer) if answer else 0,
                    "completed": candidate.test_writing,
                },
                "speaking": {
                    "band": answer.speaking_score if answer else 0,
                    "completed": False,  # Speaking is always manual
                },
            },
            "overall_band": self._calculate_overall_band(candidate, answer),
            "submission_date": candidate.date,
        }

        return Response(results, status=status.HTTP_200_OK)

    @staticmethod
    def _calculate_writing_band(answer):
        """Calculate overall writing band from task scores."""
        if not answer:
            return 0
        
        writing_scores = []
        total_weight = 0
        
        if answer.writing_task_1_score:
            writing_scores.append(answer.writing_task_1_score * 1)
            total_weight += 1
        if answer.writing_task_2_score:
            writing_scores.append(answer.writing_task_2_score * 2)
            total_weight += 2
        
        if total_weight == 0:
            return 0
        
        raw_writing = sum(writing_scores) / total_weight
        # Round to nearest 0.5
        return round(raw_writing * 2) / 2

    @staticmethod
    def _calculate_overall_band(candidate, answer):
        """Calculate overall band score from all sections."""
        if not answer:
            return 0
        
        scores = []
        
        if candidate.test_reading and answer.reading_score:
            scores.append(answer.reading_score)
        if candidate.test_listening and answer.listening_score:
            scores.append(answer.listening_score)
        if candidate.test_writing:
            writing_band = CandidateResultsView._calculate_writing_band(answer)
            if writing_band:
                scores.append(writing_band)
        if answer.speaking_score:
            scores.append(answer.speaking_score)
        
        if not scores:
            return 0
        
        overall = sum(scores) / len(scores)
        # Round to nearest 0.5
        return round(overall * 2) / 2


class CandidateAnswerReviewView(APIView):
    """
    Retrieve detailed answer review for authenticated candidate.
    Includes submitted answers for Reading and Listening sections.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, section):
        """
        Get answer review for a specific section.
        
        Args:
            section: 'reading', 'listening', or 'writing'
        """
        if section not in ['reading', 'listening', 'writing']:
            return Response(
                {"detail": "Invalid section. Must be 'reading', 'listening', or 'writing'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            candidate = Candidate.objects.select_related(
                "test", "answer"
            ).get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not candidate.test:
            return Response(
                {"detail": "No test assigned."},
                status=status.HTTP_404_NOT_FOUND
            )

        answer = candidate.answer if hasattr(candidate, 'answer') else None
        if not answer:
            return Response(
                {"detail": "No answers found."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if section was completed
        section_completed_map = {
            'reading': candidate.test_reading,
            'listening': candidate.test_listening,
            'writing': candidate.test_writing,
        }

        if not section_completed_map.get(section):
            return Response(
                {"detail": f"{section.capitalize()} section not completed."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Build response based on section
        if section == 'reading':
            return self._get_reading_review(candidate, answer)
        elif section == 'listening':
            return self._get_listening_review(candidate, answer)
        elif section == 'writing':
            return self._get_writing_review(candidate, answer)

    @staticmethod
    def _get_reading_review(candidate, answer):
        """Get reading section review with correct answers and per-question result."""
        try:
            candidate_answers = json.loads(answer.reading_answer) if answer.reading_answer else {}
        except json.JSONDecodeError:
            candidate_answers = {}

        reading_obj = getattr(candidate.test, 'reading', None)
        try:
            correct_answers = json.loads(reading_obj.answer_sheet) if reading_obj and reading_obj.answer_sheet else {}
        except (json.JSONDecodeError, TypeError):
            correct_answers = {}

        from .utils import calculate_section_score
        questions = []
        for q in range(1, 41):
            q_str = str(q)
            correct = correct_answers.get(q_str, "")
            candidate_val = _resolve_candidate_answer(q, candidate_answers)
            is_correct = _answers_match(candidate_val, correct) if correct and candidate_val else None
            questions.append({
                "number": q,
                "candidate_answer": candidate_val or "",
                "correct_answer": correct,
                "is_correct": is_correct,
            })

        return Response({
            "section": "reading",
            "test_name": candidate.test.name,
            "score": answer.reading_score,
            "questions": questions,
            "submission_date": candidate.date,
        }, status=status.HTTP_200_OK)

    @staticmethod
    def _get_listening_review(candidate, answer):
        """Get listening section review with correct answers and per-question result."""
        try:
            candidate_answers = json.loads(answer.listening_answer) if answer.listening_answer else {}
        except json.JSONDecodeError:
            candidate_answers = {}

        listening_obj = getattr(candidate.test, 'listening', None)
        try:
            correct_answers = json.loads(listening_obj.answer_sheet) if listening_obj and listening_obj.answer_sheet else {}
        except (json.JSONDecodeError, TypeError):
            correct_answers = {}

        questions = []
        for q in range(1, 41):
            q_str = str(q)
            correct = correct_answers.get(q_str, "")
            candidate_val = _resolve_candidate_answer(q, candidate_answers)
            is_correct = _answers_match(candidate_val, correct) if correct and candidate_val else None
            questions.append({
                "number": q,
                "candidate_answer": candidate_val or "",
                "correct_answer": correct,
                "is_correct": is_correct,
            })

        return Response({
            "section": "listening",
            "test_name": candidate.test.name,
            "score": answer.listening_score,
            "questions": questions,
            "submission_date": candidate.date,
        }, status=status.HTTP_200_OK)

    @staticmethod
    def _get_writing_review(candidate, answer):
        """Get writing section review."""
        return Response({
            "section": "writing",
            "test_name": candidate.test.name,
            "task_1": {
                "score": answer.writing_task_1_score,
                "content": answer.writing_task_1,
            },
            "task_2": {
                "score": answer.writing_task_2_score,
                "content": answer.writing_task_2,
            },
            "submission_date": candidate.date,
            "note": "Writing tasks are manually graded by instructors.",
        }, status=status.HTTP_200_OK)


def _resolve_candidate_answer(q_num, candidate_answers):
    """Resolve candidate answer for a question number, handling range keys."""
    q_str = str(q_num)
    if q_str in candidate_answers:
        return str(candidate_answers[q_str]).strip()
    for key, val in candidate_answers.items():
        if "-" in key:
            try:
                start, end = map(int, key.split("-"))
                if start <= q_num <= end:
                    idx = q_num - start
                    if isinstance(val, list) and idx < len(val):
                        return str(val[idx]).strip()
                    if isinstance(val, str):
                        parts = [p.strip() for p in val.split("/")]
                        if idx < len(parts):
                            return parts[idx]
            except (ValueError, TypeError):
                pass
    return None


def _answers_match(candidate_val, correct_val):
    """Case-insensitive match supporting comma options and slash pairs."""
    if not candidate_val or not correct_val:
        return False
    cand = str(candidate_val).strip().lower()
    for opt in str(correct_val).strip().lower().split(","):
        opt = opt.strip()
        if "/" in opt:
            parts = sorted(p.strip() for p in opt.split("/"))
            cand_parts = sorted(p.strip() for p in cand.split("/"))
            if parts == cand_parts:
                return True
        elif cand == opt:
            return True
    return False


class SpeakingTestView(APIView):
    """
    Get speaking test content for authenticated candidate.
    Returns all parts and questions for the speaking test.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get speaking test content for the authenticated candidate."""
        try:
            candidate = Candidate.objects.select_related(
                "test__speaking"
            ).prefetch_related(
                "test__speaking__parts__questions"
            ).get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not candidate.test:
            return Response(
                {"detail": "No test assigned."},
                status=status.HTTP_404_NOT_FOUND
            )

        speaking_test = getattr(candidate.test, 'speaking', None)
        if not speaking_test:
            return Response(
                {"detail": "No speaking test configured."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if candidate is allowed to take speaking
        allowed_sections = candidate.allowed_sections or ['reading', 'listening', 'writing', 'speaking']
        if 'speaking' not in allowed_sections:
            return Response(
                {"detail": "Speaking section not allowed for this candidate."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Check if already completed
        if candidate.test_speaking:
            return Response(
                {"detail": "Speaking test already completed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Build response
        parts_data = []
        for part in speaking_test.parts.all():
            questions_data = []
            for question in part.questions.all():
                questions_data.append({
                    "id": question.id,
                    "question_text": question.question_text,
                    "question_order": question.question_order,
                    "time_limit": question.time_limit,
                    "is_cue_card": question.is_cue_card,
                    "cue_card_points": question.cue_card_points,
                })
            
            parts_data.append({
                "id": part.id,
                "part_number": part.part_number,
                "title": part.title,
                "instructions": part.instructions,
                "time_limit": part.time_limit,
                "preparation_time": part.preparation_time,
                "questions": questions_data,
            })

        response_data = {
            "test": {
                "id": candidate.test.id,
                "name": candidate.test.name,
                "time_limit": speaking_test.time_limit,
            },
            "candidate": {
                "id": candidate.id,
                "full_name": candidate.full_name,
            },
            "parts": parts_data,
            "total_time_limit": speaking_test.time_limit,
        }

        return Response(response_data, status=status.HTTP_200_OK)


class SpeakingRecordingView(APIView):
    """
    Handle speaking recording uploads.
    Accepts audio files for each question in the speaking test.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Upload a speaking recording for a specific question."""
        try:
            candidate = Candidate.objects.get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Validate required fields
        part_number = request.data.get('part_number')
        question_id = request.data.get('question_id')
        audio_file = request.FILES.get('audio_file')
        duration = request.data.get('duration')

        if not all([part_number, question_id, audio_file, duration]):
            return Response(
                {"detail": "Missing required fields: part_number, question_id, audio_file, duration"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate part number
        try:
            part_number = int(part_number)
            if part_number not in [1, 2, 3]:
                raise ValueError()
        except (ValueError, TypeError):
            return Response(
                {"detail": "Invalid part_number. Must be 1, 2, or 3."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate question ID
        try:
            question_id = int(question_id)
        except (ValueError, TypeError):
            return Response(
                {"detail": "Invalid question_id. Must be an integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate duration
        try:
            duration = float(duration)
            if duration <= 0 or duration > 300:  # Max 5 minutes per question
                raise ValueError()
        except (ValueError, TypeError):
            return Response(
                {"detail": "Invalid duration. Must be between 0 and 300 seconds."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate file type and size
        if not audio_file.name.lower().endswith(('.mp3', '.wav', '.m4a', '.webm')):
            return Response(
                {"detail": "Invalid file type. Supported formats: mp3, wav, m4a, webm"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if audio_file.size > 50 * 1024 * 1024:  # 50MB limit
            return Response(
                {"detail": "File too large. Maximum size is 50MB."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create or update recording
        recording, created = SpeakingRecording.objects.update_or_create(
            candidate=candidate,
            part_number=part_number,
            question_id=question_id,
            defaults={
                'audio_file': audio_file,
                'duration': duration,
                'file_size': audio_file.size,
            }
        )

        return Response({
            "id": recording.id,
            "part_number": recording.part_number,
            "question_id": recording.question_id,
            "duration": recording.duration,
            "file_size": recording.file_size,
            "recorded_at": recording.recorded_at,
            "created": created,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def get(self, request):
        """Get all recordings for the authenticated candidate."""
        try:
            candidate = Candidate.objects.get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        recordings = SpeakingRecording.objects.filter(candidate=candidate)
        
        recordings_data = []
        for recording in recordings:
            recordings_data.append({
                "id": recording.id,
                "part_number": recording.part_number,
                "question_id": recording.question_id,
                "duration": recording.duration,
                "file_size": recording.file_size,
                "recorded_at": recording.recorded_at,
                "audio_url": request.build_absolute_uri(recording.audio_file.url) if recording.audio_file else None,
            })

        return Response({
            "recordings": recordings_data,
            "total_recordings": len(recordings_data),
        }, status=status.HTTP_200_OK)


class SpeakingSubmissionView(APIView):
    """
    Submit the speaking test after all recordings are complete.
    Marks the speaking test as completed for the candidate.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Submit the speaking test."""
        try:
            candidate = Candidate.objects.select_related("test__speaking").get(pk=request.user.id)
        except Candidate.DoesNotExist:
            return Response(
                {"detail": "Candidate not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not candidate.test:
            return Response(
                {"detail": "No test assigned."},
                status=status.HTTP_404_NOT_FOUND
            )

        speaking_test = getattr(candidate.test, 'speaking', None)
        if not speaking_test:
            return Response(
                {"detail": "No speaking test configured."},
                status=status.HTTP_404_NOT_FOUND
            )

        if candidate.test_speaking:
            return Response(
                {"detail": "Speaking test already submitted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if candidate has recordings for all required questions
        recordings = SpeakingRecording.objects.filter(candidate=candidate)
        
        # Get total expected questions from speaking test
        total_questions = 0
        for part in speaking_test.parts.all():
            total_questions += part.questions.count()

        if recordings.count() < total_questions:
            return Response(
                {"detail": f"Incomplete recordings. Expected {total_questions}, got {recordings.count()}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mark speaking test as completed
        candidate.test_speaking = True
        candidate.save(update_fields=['test_speaking'])

        # Calculate total duration
        total_duration = sum(recording.duration for recording in recordings)

        return Response({
            "message": "Speaking test submitted successfully.",
            "candidate_id": candidate.id,
            "total_recordings": recordings.count(),
            "total_duration": total_duration,
            "submitted_at": timezone.now(),
        }, status=status.HTTP_200_OK)