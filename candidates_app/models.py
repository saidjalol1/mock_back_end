from django.db import models
from tests_app.models import Test
from django.contrib.auth import get_user_model

User = get_user_model()

class Candidate(User):
    STATUS_CHOICES = [
        ("registered", "Registered"),
        ("pending", "Pending"),
        ("completed", "Completed"),
    ]

    phone = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    date = models.DateField(auto_now_add=True)
    test = models.ForeignKey(Test, on_delete=models.CASCADE, null=True, blank=True, related_name="candidates", db_index=True)
    test_reading = models.BooleanField(default=False)
    test_listening = models.BooleanField(default=False)
    test_writing = models.BooleanField(default=False)
    test_speaking = models.BooleanField(default=False)

    # Which sections this candidate is allowed to take (comma-separated or JSON list)
    # Empty = all sections allowed
    allowed_sections = models.JSONField(default=list, blank=True)

    def __str__(self):
        return self.full_name or self.email


class CandidateAnswers(models.Model):
    reading_answer = models.TextField(default='{}')
    listening_answer = models.TextField(default='{}')
    writing_task_1 = models.TextField(default='', blank=True)
    writing_task_2 = models.TextField(default='', blank=True)
    
    reading_score = models.FloatField(default=0)
    listening_score = models.FloatField(default=0)
    writing_task_1_score = models.FloatField(default=0)
    writing_task_2_score = models.FloatField(default=0)
    speaking_score = models.FloatField(default=0)
    candidate = models.OneToOneField(Candidate, on_delete=models.CASCADE, related_name="answer")


class SpeakingRecording(models.Model):
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="speaking_recordings")
    part_number = models.IntegerField()  # 1, 2, or 3
    question_id = models.IntegerField()  # Question within the part
    audio_file = models.FileField(upload_to="speaking_recordings/")
    duration = models.FloatField()  # Duration in seconds
    recorded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.IntegerField()  # File size in bytes
    
    class Meta:
        unique_together = ['candidate', 'part_number', 'question_id']
        ordering = ['part_number', 'question_id']