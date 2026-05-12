import json
from rest_framework import serializers
from .models import Candidate, CandidateAnswers
from tests_app.models import Test
from tests_app.serializers import TestSerializer


class TestMinimalSerializer(serializers.ModelSerializer):
    """Lightweight serializer for embedding test info inside candidate lists."""
    reading_answer_sheet = serializers.SerializerMethodField()
    listening_answer_sheet = serializers.SerializerMethodField()
    writing = serializers.SerializerMethodField()

    class Meta:
        model = Test
        fields = ["id", "name", "test_type", "scheduled_time", "venue",
                  "max_seats", "registered_seats", "status",
                  "reading_answer_sheet", "listening_answer_sheet", "writing"]

    def get_reading_answer_sheet(self, obj):
        reading = getattr(obj, 'reading', None)
        if not reading:
            return {}
        try:
            import json
            return json.loads(reading.answer_sheet) if reading.answer_sheet else {}
        except Exception:
            return {}

    def get_listening_answer_sheet(self, obj):
        listening = getattr(obj, 'listening', None)
        if not listening:
            return {}
        try:
            import json
            return json.loads(listening.answer_sheet) if listening.answer_sheet else {}
        except Exception:
            return {}

    def get_writing(self, obj):
        writing = getattr(obj, 'writing', None)
        if not writing:
            return None
        tasks = writing.tasks.all()
        return {
            "tasks": [{"id": t.id, "task_number": t.task_number, "task": t.task} for t in tasks]
        }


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
        for field in ['reading_answer', 'listening_answer', 'writing_task_1', 'writing_task_2']:
            value = getattr(instance, field)
            try:
                ret[field] = json.loads(value) if value else {}
            except (json.JSONDecodeError, TypeError):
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
    # Full test detail (used for candidate self-service / detail view)
    test = TestSerializer(read_only=True)
    test_id = serializers.PrimaryKeyRelatedField(
        queryset=Test.objects.only("id"),
        source="test",
        write_only=True,
        required=False,
    )
    answer = CandidateAnswerSerializer(read_only=True)

    class Meta:
        model = Candidate
        fields = [
            "id", "full_name", "email", "phone", "status", "date",
            "test", "answer", "test_id",
            "test_listening", "test_reading", "test_writing",
            "allowed_sections",
        ]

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


class CandidateListSerializer(serializers.ModelSerializer):
    """Minimal serializer for list views — avoids loading full test content."""
    test = TestMinimalSerializer(read_only=True)
    answer = CandidateAnswerSerializer(read_only=True)

    class Meta:
        model = Candidate
        fields = [
            "id", "full_name", "email", "phone", "status", "date",
            "test", "answer",
            "test_listening", "test_reading", "test_writing",
            "allowed_sections",
        ]
