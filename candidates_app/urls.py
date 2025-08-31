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
    TestResultsView
)


urlpatterns = [
    path('all', CandidatesViewSet.as_view({"get":"list"}), name='candidate_view'),
    path("register", CandidateCreateView.as_view(), name="candidate-register"),
    path("<int:pk>/update", CandidateUpdateView.as_view(), name="candidate-update"),
    path("<int:pk>/assign-test", AssignTestView.as_view(), name="candidate-assign-test"),
    path("delete/<int:pk>", CanDeleteView.as_view(), name="can-delete"),
    path("test/", CandidateDetailView.as_view(), name="can-detail"),
    path("test/", CandidateDetailView.as_view(), name="can-detail"),
    path("answer/", CandidateAnswerUpdateView.as_view(), name="answer"),
    
    path("<int:candidate_id>/mark-score",MarkCandidateScoreView.as_view(), name="mark-score" ),
    path("answers/<int:id>/results", TestResultsView.as_view(), name="test_results")
]
