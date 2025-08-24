import json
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
    passages = ReadingPassageSerializer(read_only=True, many=True)
    answer_sheet = serializers.JSONField(write_only=True, required=False)
    test = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = Reading
        fields = "__all__"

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
        answer_sheet = validated_data.pop('answer_sheet', None)
        
        if answer_sheet is not None:
            if isinstance(answer_sheet, dict):
                instance.answer_sheet = json.dumps(answer_sheet)
            elif isinstance(answer_sheet, str):
                # Try to parse if it's a JSON string
                try:
                    parsed = json.loads(answer_sheet)
                    instance.answer_sheet = json.dumps(parsed)
                except json.JSONDecodeError:
                    instance.answer_sheet = answer_sheet
        
        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
            
        instance.save()
        return instance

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



        