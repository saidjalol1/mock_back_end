from rest_framework import serializers
from .models import (
    Test,
    Reading, 
    Listening, 
    Writing, 
    
    ReadingPassage,
    ListenigParts,
    WritingTasks
)


class ListeningPartsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListenigParts
        fields = "__all__"
     
        
class WritingTasksSerializer(serializers.ModelSerializer):
    class Meta:
        model = WritingTasks
        fields = "__all__"


class ReadingPassageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingPassage
        fields = "__all__"


class ReadingSerializer(serializers.ModelSerializer):
    passages = ReadingPassageSerializer(read_only = True, many=True)
    class Meta:
        model = Reading
        fields = "__all__"


class ListeningSerializer(serializers.ModelSerializer):
    parts = ListeningPartsSerializer(read_only=True, many=True)
    class Meta:
        model = Listening
        fields = "__all__"


class WritingSerializer(serializers.ModelSerializer):
    tasks = WritingTasksSerializer(read_only=True, many=True)
    class Meta:
        model = Writing
        fields = "__all__"
     
        
class TestSerializer(serializers.ModelSerializer):
    reading = ReadingSerializer(read_only=True)
    listening = ListeningSerializer(read_only=True)
    writing = WritingSerializer(read_only=True)
    
    class Meta:
        model = Test
        fields = "__all__"
        read_only_fields = ["test_id", "date_time"]



        