from django.urls import path
from .views import TestViewSet, CreateTestView

urlpatterns = [
    path('all', TestViewSet.as_view({"get":"list"}), name='test_view'),
    path('add-test', CreateTestView.as_view(), name='create_test'),
]
