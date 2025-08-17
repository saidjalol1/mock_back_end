from django.urls import path
from .views import TestViewSet, CreateTestView, TestDetailView, TestDeleteView,TestUpdateView

urlpatterns = [
    path('all', TestViewSet.as_view({"get":"list"}), name='test_view'),
    path('add-test', CreateTestView.as_view(), name='create_test'),
    path("<int:pk>/", TestDetailView.as_view(), name="test-detail"),
    path("delete/<int:pk>", TestDeleteView.as_view(), name="test-delete"),
    path("update/<int:pk>", TestUpdateView.as_view(), name="test-update"), 
]
