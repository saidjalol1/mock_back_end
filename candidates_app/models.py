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
    test = models.ForeignKey(Test, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name
