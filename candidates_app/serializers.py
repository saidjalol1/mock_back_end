import json
from rest_framework import serializers
from .models import Candidate, CandidateAnswers
from tests_app.models import Test
from tests_app.serializers import TestSerializer





class CandidateAnswerSerializer(serializers.ModelSerializer):
    reading_answer = serializers.JSONField(required=False)
    listening_answer = serializers.JSONField(required=False)
    writing_task_1 = serializers.JSONField(required=False)
    writing_task_2 = serializers.JSONField(required=False)
    class Meta:
        model = CandidateAnswers
        fields = "__all__"

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        import json
        for field in ['reading_answer', 'listening_answer', 'writing_task_1', 'writing_task_2']:
            value = getattr(instance, field)
            try:
                ret[field] = json.loads(value) if value else {}
            except:
                ret[field] = value
        return ret

    def to_internal_value(self, data):
        data = data.copy()

        for field in ['reading_answer', 'listening_answer', 'writing_task_1', 'writing_task_2']:
            if field in data:
                value = data[field]
                if isinstance(value, (dict, list)):
                    data[field] = json.dumps(value)
        return super().to_internal_value(data)


class CandidateSerializer(serializers.ModelSerializer):
    test = TestSerializer(read_only=True)
    test_id = serializers.PrimaryKeyRelatedField(
        queryset=Test.objects.all(), source="test", write_only=True, required=False
    )
    answer = CandidateAnswerSerializer(read_only=True)
    class Meta:
        model = Candidate
        fields = ["id", "full_name", "email", "phone", "status", "date", "test","answer","test_id","test_listening", "test_reading","test_writing"]

    def create(self, validated_data):
        phone = validated_data.get("phone")
        candidate = Candidate(**validated_data)
        candidate.is_staff = False
        candidate.is_superuser = False
        candidate.set_password(phone)
        candidate.save()
        return candidate

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if "phone" in validated_data:
            instance.set_password(validated_data["phone"])

        instance.save()
        return instance