from django.urls import path
from .views import (
    # test controllers
    CreateTestView, 
    TestViewSet, 
    TestDetailView, 
    TestDeleteView,
    TestUpdateView,
    # Reading controllers
    ReadingUpdateView,
    ReadingPassageUpdate,
    
    # listening controllers
    ListeningUpdateView,
    ListeningPartUpdate,
    
    # writing controllers
    WritingUpdateView,
    WritingTaskUpdate,
    
    EditorJSImageUploadView
    )

urlpatterns = [
    # Test routes
    path('all', TestViewSet.as_view({"get":"list"}), name='test_view'),
    path('add-test', CreateTestView.as_view(), name='create_test'),
    path("<int:pk>/", TestDetailView.as_view(), name="test-detail"),
    path("delete/<int:pk>", TestDeleteView.as_view(), name="test-delete"),
    path("update/<int:pk>", TestUpdateView.as_view(), name="test-update"), 
    
    # Reading routes
    path("reading/passage-update/<int:pk>/", ReadingPassageUpdate.as_view(), name="passage-update"),
    path("reading/update-reading/<int:pk>/", ReadingUpdateView.as_view(), name="reading-update"), 
    
    # Listening routes
    path("listening/update-listening/<int:pk>/", ListeningUpdateView.as_view(), name="listening-update"), 
    path("listening/part-update/<int:pk>/", ListeningPartUpdate.as_view(), name="part-update"),
    
    # writing routes
    path("writing/update-writing/<int:pk>/", WritingUpdateView.as_view(), name="writing-update"), 
    path("writing/task-update/<int:pk>/", WritingTaskUpdate.as_view(), name="task-update"),
    
    path('uploadFile/', EditorJSImageUploadView.as_view(), name='editorjs-upload'),
    
]
