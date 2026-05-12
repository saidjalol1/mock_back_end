import os
from rest_framework import status, viewsets, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from django.conf import settings
from django.core.files.storage import default_storage

from .models import Test, Reading, Listening, Writing, Speaking, ReadingPassage, ListenigParts, WritingTasks, SpeakingPart, SpeakingQuestion
from .serializers import (
    TestSerializer, ReadingPassageSerializer, ReadingSerializer,
    ListeningSerializer, ListeningPartsSerializer, WritingTasksSerializer, WritingSerializer,
    SpeakingSerializer, SpeakingPartSerializer, SpeakingQuestionSerializer,
)
from common.permissions import IsSuperuserOrAdmin


class TestViewSet(viewsets.ModelViewSet):
    queryset = Test.objects.prefetch_related(
        "reading__passages", "listening__parts", "writing__tasks", "speaking__parts__questions"
    ).order_by("date_time")
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]


class CreateTestView(APIView):
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, *args, **kwargs):
        serializer = TestSerializer(data=request.data)
        if serializer.is_valid():
            test = serializer.save()

            reading = Reading.objects.create(test=test)
            ReadingPassage.objects.bulk_create([
                ReadingPassage(passage_number=i, reading_test=reading) for i in range(1, 4)
            ])

            listening = Listening.objects.create(test=test)
            ListenigParts.objects.bulk_create([
                ListenigParts(listening_test=listening, part_number=i) for i in range(1, 5)
            ])

            writing = Writing.objects.create(test=test)
            WritingTasks.objects.bulk_create([
                WritingTasks(writing_test=writing, task_number=i) for i in range(1, 3)
            ])

            # Create speaking section with 3 parts
            speaking = Speaking.objects.create(test=test)
            # Part 1: Introduction and Interview (4-5 minutes)
            part1 = SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=1,
                title="Introduction and Interview",
                instructions="The examiner will ask you general questions about yourself and familiar topics.",
                time_limit=300,  # 5 minutes
                preparation_time=0
            )
            # Part 2: Long Turn (3-4 minutes)
            part2 = SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=2,
                title="Long Turn",
                instructions="You will be given a cue card with a topic. You have 1 minute to prepare and should speak for 1-2 minutes.",
                time_limit=180,  # 3 minutes total (1 min prep + 2 min speaking)
                preparation_time=60
            )
            # Part 3: Discussion (4-5 minutes)
            part3 = SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=3,
                title="Discussion",
                instructions="The examiner will ask you more abstract questions related to the Part 2 topic.",
                time_limit=300,  # 5 minutes
                preparation_time=0
            )

            # Re-fetch with all relations to avoid N+1 in the response serializer
            test = Test.objects.prefetch_related(
                "reading__passages", "listening__parts", "writing__tasks", "speaking__parts__questions"
            ).get(pk=test.pk)

            return Response(TestSerializer(test).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TestDetailView(generics.RetrieveAPIView):
    queryset = Test.objects.prefetch_related(
        "reading__passages", "listening__parts", "writing__tasks", "speaking__parts__questions"
    )
    serializer_class = TestSerializer
    lookup_field = "pk"


class TestUpdateView(generics.UpdateAPIView):
    queryset = Test.objects.prefetch_related(
        "reading__passages", "listening__parts", "writing__tasks", "speaking__parts__questions"
    )
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class TestDeleteView(generics.DestroyAPIView):
    queryset = Test.objects.only("id")
    serializer_class = TestSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ReadingUpdateView(generics.UpdateAPIView):
    queryset = Reading.objects.prefetch_related("passages")
    serializer_class = ReadingSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ReadingPassageUpdate(generics.UpdateAPIView):
    queryset = ReadingPassage.objects.all()
    serializer_class = ReadingPassageSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ListeningUpdateView(generics.UpdateAPIView):
    queryset = Listening.objects.prefetch_related("parts")
    serializer_class = ListeningSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class ListeningPartUpdate(generics.UpdateAPIView):
    queryset = ListenigParts.objects.all()
    serializer_class = ListeningPartsSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class WritingUpdateView(generics.UpdateAPIView):
    queryset = Writing.objects.prefetch_related("tasks")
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
        save_path = os.path.join('editorjs', uploaded_file.name)
        path = default_storage.save(save_path, uploaded_file)
        file_url = request.build_absolute_uri(settings.MEDIA_URL + path)

        return Response({
            "success": 1,
            "file": {"url": file_url}
        })


class SpeakingUpdateView(generics.UpdateAPIView):
    queryset = Speaking.objects.prefetch_related("parts__questions")
    serializer_class = SpeakingSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class SpeakingPartUpdateView(generics.UpdateAPIView):
    queryset = SpeakingPart.objects.prefetch_related("questions")
    serializer_class = SpeakingPartSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class SpeakingPartCreateView(APIView):
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, *args, **kwargs):
        serializer = SpeakingPartSerializer(data=request.data)
        if serializer.is_valid():
            part = serializer.save()
            return Response(SpeakingPartSerializer(part).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SpeakingPartDeleteView(generics.DestroyAPIView):
    queryset = SpeakingPart.objects.all()
    serializer_class = SpeakingPartSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class SpeakingQuestionCreateView(APIView):
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, *args, **kwargs):
        serializer = SpeakingQuestionSerializer(data=request.data)
        if serializer.is_valid():
            question = serializer.save()
            return Response(SpeakingQuestionSerializer(question).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SpeakingQuestionUpdateView(generics.UpdateAPIView):
    queryset = SpeakingQuestion.objects.all()
    serializer_class = SpeakingQuestionSerializer
    permission_classes = [IsSuperuserOrAdmin]
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    lookup_field = "pk"


class SpeakingQuestionDeleteView(generics.DestroyAPIView):
    queryset = SpeakingQuestion.objects.all()
    serializer_class = SpeakingQuestionSerializer
    permission_classes = [IsSuperuserOrAdmin]
    lookup_field = "pk"


class AddSpeakingToTestView(APIView):
    """Add speaking section to an existing test that doesn't have one"""
    permission_classes = [IsSuperuserOrAdmin]

    def post(self, request, pk):
        try:
            test = Test.objects.get(pk=pk)
            
            # Check if speaking already exists
            if hasattr(test, 'speaking'):
                return Response(
                    {"detail": "Speaking section already exists for this test"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create speaking section with 3 parts
            speaking = Speaking.objects.create(test=test)
            
            # Part 1: Introduction and Interview (4-5 minutes)
            SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=1,
                title="Introduction and Interview",
                instructions="The examiner will ask you general questions about yourself and familiar topics.",
                time_limit=300,
                preparation_time=0
            )
            
            # Part 2: Long Turn (3-4 minutes)
            SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=2,
                title="Long Turn",
                instructions="You will be given a cue card with a topic. You have 1 minute to prepare and should speak for 1-2 minutes.",
                time_limit=180,
                preparation_time=60
            )
            
            # Part 3: Discussion (4-5 minutes)
            SpeakingPart.objects.create(
                speaking_test=speaking,
                part_number=3,
                title="Discussion",
                instructions="The examiner will ask you more abstract questions related to the Part 2 topic.",
                time_limit=300,
                preparation_time=0
            )
            
            # Re-fetch test with speaking data
            test = Test.objects.prefetch_related(
                "reading__passages", "listening__parts", "writing__tasks", "speaking__parts__questions"
            ).get(pk=pk)
            
            return Response(TestSerializer(test).data, status=status.HTTP_201_CREATED)
            
        except Test.DoesNotExist:
            return Response(
                {"detail": "Test not found"},
                status=status.HTTP_404_NOT_FOUND
            )
