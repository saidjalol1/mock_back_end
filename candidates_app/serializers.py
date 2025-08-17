from rest_framework import serializers
from .models import Candidate
from tests_app.models import Test
from tests_app.serializers import TestSerializer


class CandidateSerializer(serializers.ModelSerializer):
    test = TestSerializer(read_only=True)
    test_id = serializers.PrimaryKeyRelatedField(
        queryset=Test.objects.all(), source="test", write_only=True, required=False
    )

    class Meta:
        model = Candidate
        fields = ["id", "full_name", "email", "phone", "status", "date", "test", "test_id"]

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
