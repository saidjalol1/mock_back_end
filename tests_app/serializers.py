import os
from mutagen import File as MutagenFile
import json
from rest_framework import serializers
from .models import (
    Test,
    Reading, 
    Listening, 
    Writing, 
    Speaking,
    
    ReadingPassage,
    ListenigParts,
    WritingTasks,
    SpeakingPart,
    SpeakingQuestion
)


class ListeningPartsSerializer(serializers.ModelSerializer):
    audio = serializers.FileField(required=False, allow_null=True)
    audio_length = serializers.SerializerMethodField(required=False, allow_null = True)

    class Meta:
        model = ListenigParts
        fields = "__all__"
    
    def get_audio_length(self, obj):
        if obj.audio:
            try:
                audio_file = MutagenFile(obj.audio.path)
                if audio_file and audio_file.info:
                    return int(audio_file.info.length)
            except Exception:
                return None
        return None
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.audio:
            data["audio"] = instance.audio.url
        return data

    def update(self, instance, validated_data):
        new_audio = validated_data.get("audio", None)
        if new_audio and instance.audio and instance.audio != new_audio:
            old_path = instance.audio.path
            if os.path.isfile(old_path):
                os.remove(old_path)

        return super().update(instance, validated_data)

        
class WritingTasksSerializer(serializers.ModelSerializer):
    class Meta:
        model = WritingTasks
        fields = "__all__"


class ReadingPassageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingPassage
        fields = "__all__"


class ReadingSerializer(serializers.ModelSerializer):
    passages = ReadingPassageSerializer(read_only=True, many=True)
    answer_sheet = serializers.JSONField(write_only=True, required=False)
    test = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = Reading
        fields = "__all__"

    def validate_answer_sheet(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Answer sheet must be a dictionary")
        
        # Validate that keys are integers between 1-40
        for key in value.keys():
            try:
                q_num = int(key)
                if q_num < 1 or q_num > 40:
                    raise serializers.ValidationError(f"Question number {key} must be between 1-40")
            except ValueError:
                raise serializers.ValidationError(f"Question number {key} must be an integer")
        
        # Validate that values are strings (answer choices)
        for answer in value.values():
            if not isinstance(answer, str):
                raise serializers.ValidationError("All answers must be strings")
                
        return value
    
    
    def to_representation(self, instance):
        """DB JSON string → dict"""
        data = super().to_representation(instance)
        try:
            data["answer_sheet"] = json.loads(instance.answer_sheet or "{}")
        except json.JSONDecodeError:
            data["answer_sheet"] = {}
        return data

    def update(self, instance, validated_data):
        """dict → JSON string before saving"""
        answer_sheet = validated_data.get("answer_sheet")
        if isinstance(answer_sheet, dict):
            instance.answer_sheet = json.dumps(answer_sheet)
        elif isinstance(answer_sheet, str):
            instance.answer_sheet = answer_sheet
        instance.save()
        return instance


class ListeningSerializer(serializers.ModelSerializer):
    parts = ListeningPartsSerializer(read_only=True, many=True)
    answer_sheet = serializers.JSONField(write_only=True, required=False)
    test = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = Listening
        fields = "__all__"

    def validate_answer_sheet(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Answer sheet must be a dictionary")
        
        # Validate that keys are integers between 1-40
        for key in value.keys():
            try:
                q_num = int(key)
                if q_num < 1 or q_num > 40:
                    raise serializers.ValidationError(f"Question number {key} must be between 1-40")
            except ValueError:
                raise serializers.ValidationError(f"Question number {key} must be an integer")
        
        # Validate that values are strings (answer choices)
        for answer in value.values():
            if not isinstance(answer, str):
                raise serializers.ValidationError("All answers must be strings")
                
        return value
    
    
    def to_representation(self, instance):
        """DB JSON string → dict"""
        data = super().to_representation(instance)
        try:
            data["answer_sheet"] = json.loads(instance.answer_sheet or "{}")
        except json.JSONDecodeError:
            data["answer_sheet"] = {}
        return data

    def update(self, instance, validated_data):
        """dict → JSON string before saving"""
        answer_sheet = validated_data.get("answer_sheet")
        if isinstance(answer_sheet, dict):
            instance.answer_sheet = json.dumps(answer_sheet)
        elif isinstance(answer_sheet, str):
            instance.answer_sheet = answer_sheet
        instance.save()
        return instance

class WritingSerializer(serializers.ModelSerializer):
    tasks = WritingTasksSerializer(read_only=True, many=True)
    class Meta:
        model = Writing
        fields = "__all__"


class SpeakingQuestionSerializer(serializers.ModelSerializer):
    question_audio = serializers.FileField(required=False, allow_null=True)
    
    class Meta:
        model = SpeakingQuestion
        fields = "__all__"
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.question_audio:
            data["question_audio"] = instance.question_audio.url
        return data

    def update(self, instance, validated_data):
        new_audio = validated_data.get("question_audio", None)
        if new_audio and instance.question_audio and instance.question_audio != new_audio:
            old_path = instance.question_audio.path
            if os.path.isfile(old_path):
                os.remove(old_path)

        return super().update(instance, validated_data)


class SpeakingPartSerializer(serializers.ModelSerializer):
    questions = SpeakingQuestionSerializer(read_only=True, many=True)
    
    class Meta:
        model = SpeakingPart
        fields = "__all__"


class SpeakingSerializer(serializers.ModelSerializer):
    parts = SpeakingPartSerializer(read_only=True, many=True)
    test = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = Speaking
        fields = "__all__"
     
        
class TestSerializer(serializers.ModelSerializer):
    reading = ReadingSerializer(read_only=True)
    listening = ListeningSerializer(read_only=True)
    writing = WritingSerializer(read_only=True)
    speaking = SpeakingSerializer(read_only=True)
    
    class Meta:
        model = Test
        fields = "__all__"
        read_only_fields = ["test_id", "date_time"]



        