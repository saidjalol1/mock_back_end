import os
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import viewsets, permissions, status,generics
from rest_framework.parsers import MultiPartParser, FormParser

from django.conf import settings
from django.core.files.storage import default_storage

from .models import Test, Reading, Listening, Writing, ReadingPassage, ListenigParts, WritingTasks
from .serializers import TestSerializer, ReadingPassageSerializer, ReadingSerializer, ListeningSerializer, ListeningPartsSerializer, WritingTasksSerializer, WritingSerializer

class IsSuperuserOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and (request.user.is_superuser or request.user.is_staff))


class TestViewSet(viewsets.ModelViewSet):
    queryset = Test.objects.all().order_by("date_time")
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    

class CreateTestView(APIView):
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, *args, **kwargs):
        serializer = TestSerializer(data=request.data)
        if serializer.is_valid():
            test = serializer.save()
            
            
            reading = Reading.objects.create(test=test)
            passages = [ReadingPassage.objects.create(passage_number = i,reading_test = reading) for i in range(1,4)]
            
            listening = Listening.objects.create(test=test)
            parts_ = [ListenigParts.objects.create(listening_test=listening,part_number=i) for i in range(1,5)]
            
            writing = Writing.objects.create(test=test)
            tasks = [WritingTasks.objects.create(writing_test = writing, task_number=i) for i in range(1,3)]
            
            return Response(TestSerializer(test).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TestDetailView(generics.RetrieveAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    lookup_field = "pk"
    

class TestUpdateView(generics.UpdateAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class TestDeleteView(generics.DestroyAPIView):
    queryset = Test.objects.all()
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"

    

class ReadingUpdateView(generics.UpdateAPIView):
    queryset = Reading.objects.all()
    serializer_class = ReadingSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ReadingPassageUpdate(generics.UpdateAPIView):
    queryset = ReadingPassage.objects.all()
    serializer_class = ReadingPassageSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ListeningUpdateView(generics.UpdateAPIView):
    queryset = Listening.objects.all()
    serializer_class = ListeningSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
    

class ListeningPartUpdate(generics.UpdateAPIView):
    queryset = ListenigParts.objects.all()
    serializer_class = ListeningPartsSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
    

class WritingUpdateView(generics.UpdateAPIView):
    queryset = Writing.objects.all()
    serializer_class = WritingSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
    

class WritingTaskUpdate(generics.UpdateAPIView):
    queryset = WritingTasks.objects.all()
    serializer_class = WritingTasksSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"
    





class EditorJSImageUploadView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        if 'file' not in request.FILES:
            return Response(
                {"success": 0, "message": "No file uploaded"},
                status=status.HTTP_400_BAD_REQUEST
            )

        uploaded_file = request.FILES['file']

        # Save file to MEDIA_ROOT/editorjs/
        save_path = os.path.join('editorjs', uploaded_file.name)
        path = default_storage.save(save_path, uploaded_file)
        file_url = request.build_absolute_uri(settings.MEDIA_URL + path)

        return Response({
            "success": 1,
            "file": {
                "url": file_url
            }
        })