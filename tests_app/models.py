from django.db import models
from django.utils import timezone


class Test(models.Model):
    TEST_TYPES = [
        ("academic", "Academic"),
        ("general", "General"),
    ]

    STATUS_CHOICES = [
        ("on creation", "on creation"),
        ("scheduled", "Scheduled"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    
    name = models.CharField(max_length=255) 
    test_type = models.CharField(max_length=20, choices=TEST_TYPES)
    date_time = models.DateTimeField(default=timezone.now)
    scheduled_time = models.DateTimeField(null=True)
    venue = models.CharField(max_length=250)
    max_seats = models.PositiveIntegerField()
    registered_seats = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="on creation")

    def __str__(self):
        return f"{self.test_id} - {self.name}"
        
    @property
    def is_full(self):
        return self.registered_seats >= self.max_seats


class Reading(models.Model):
    test = models.OneToOneField(Test,on_delete=models.CASCADE,related_name="reading")
    answer_sheet = models.TextField()
    
    
class ReadingPassage(models.Model):
    reading_test = models.ForeignKey(Reading, on_delete=models.CASCADE, related_name="passages", null=True)
    passage = models.TextField(null=True, blank=True)
    questions = models.TextField(null=True, blank=True)