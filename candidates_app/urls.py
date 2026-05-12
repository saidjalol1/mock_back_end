from django.urls import path
from .views import (
    CandidateCreateView,
    CandidateUpdateView,
    AssignTestView,
    CandidatesViewSet,
    CanDeleteView,
    CandidateDetailView,
    CandidateAnswerUpdateView,
    MarkCandidateScoreView,
    TestResultsView,
    DashboardView,
    RetakeTestView,
    AssignSectionsView,
    CandidateResultsView,
    CandidateAnswerReviewView,
    SpeakingTestView,
    SpeakingRecordingView,
    SpeakingSubmissionView,
)

urlpatterns = [
    path('all', CandidatesViewSet.as_view({"get": "list"}), name='candidate_view'),
    path("register", CandidateCreateView.as_view(), name="candidate-register"),
    path("<int:pk>/update", CandidateUpdateView.as_view(), name="candidate-update"),
    path("<int:pk>/assign-test", AssignTestView.as_view(), name="candidate-assign-test"),
    path("<int:pk>/assign-sections", AssignSectionsView.as_view(), name="candidate-assign-sections"),
    path("<int:pk>/retake", RetakeTestView.as_view(), name="candidate-retake"),
    path("delete/<int:pk>", CanDeleteView.as_view(), name="can-delete"),
    path("me/", CandidateDetailView.as_view(), name="can-detail"),
    path("answer/", CandidateAnswerUpdateView.as_view(), name="answer"),
    path("<int:candidate_id>/mark-score", MarkCandidateScoreView.as_view(), name="mark-score"),
    path("answers/<int:id>/results", TestResultsView.as_view(), name="test_results"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    # Student results endpoints
    path("results/", CandidateResultsView.as_view(), name="candidate-results"),
    path("results/<str:section>/", CandidateAnswerReviewView.as_view(), name="candidate-answer-review"),
    # Speaking test endpoints
    path("speaking/test/", SpeakingTestView.as_view(), name="speaking-test"),
    path("speaking/recording/", SpeakingRecordingView.as_view(), name="speaking-recording"),
    path("speaking/submit/", SpeakingSubmissionView.as_view(), name="speaking-submit"),
]
