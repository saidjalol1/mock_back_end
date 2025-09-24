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
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    date = models.DateField(auto_now_add=True)
    test = models.ForeignKey(Test, on_delete=models.CASCADE, null=True, blank=True, related_name="candidates")
    test_reading = models.BooleanField(default=False)
    test_listening = models.BooleanField(default=False)
    test_writing = models.BooleanField(default=False)
    
    def __str__(self):
        return self.name


class CandidateAnswers(models.Model):
    reading_answer = models.TextField(default='{}')
    listening_answer = models.TextField(default='{}')
    writing_task_1 = models.TextField()
    writing_task_2 = models.TextField()
    
    reading_score = models.FloatField(default=0)
    listening_score = models.FloatField(default=0)
    writing_task_1_score = models.FloatField(default=0)
    writing_task_2_score = models.FloatField(default=0)
    speaking_score = models.FloatField(default=0)
    candidate = models.OneToOneField(Candidate, on_delete=models.CASCADE, related_name="answer")