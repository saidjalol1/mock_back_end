from django.urls import path
from .views import (
    CreateTestView, 
    TestViewSet, 
    TestDetailView, 
    TestDeleteView,
    TestUpdateView,
    
    ReadingUpdateView,
    CreateReadingPassage,
    CreateReadingPassageUpdate,
    )

urlpatterns = [
    path('all', TestViewSet.as_view({"get":"list"}), name='test_view'),
    path('add-test', CreateTestView.as_view(), name='create_test'),
    path("<int:pk>/", TestDetailView.as_view(), name="test-detail"),
    path("delete/<int:pk>", TestDeleteView.as_view(), name="test-delete"),
    path("update/<int:pk>", TestUpdateView.as_view(), name="test-update"), 
    
    path("create/reading/passage", CreateReadingPassage.as_view(), name="reading-passage-create"),
    path("reading/passage-update/<int:pk>", CreateReadingPassageUpdate.as_view(), name="passage-update"),
    path("reading/update-reading/<int:pk>/", ReadingUpdateView.as_view(), name="reading-update"), 
]
