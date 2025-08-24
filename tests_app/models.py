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
    answer_sheet = models.TextField(default='{}')
    
class Listening(models.Model):
    test = models.OneToOneField(Test,on_delete=models.CASCADE,related_name="listening")
    answer_sheet = models.TextField(default='{}')
    
class Writing(models.Model):
    test = models.OneToOneField(Test,on_delete=models.CASCADE,related_name="writing")
    
    
class ReadingPassage(models.Model):
    reading_test = models.ForeignKey(Reading, on_delete=models.CASCADE, related_name="passages", null=True)
    passage_number = models.IntegerField(default=1)
    passage = models.TextField(null=True, blank=True)
    questions = models.TextField(null=True, blank=True)
    

class ListenigParts(models.Model):
    listening_test = models.ForeignKey(Listening, on_delete=models.CASCADE, related_name="parts", null=True)
    part_number = models.IntegerField(default=1)
    audio = models.FileField(upload_to="listening_parts/", null=True, blank=True)
    questions = models.TextField(null=True, blank=True)
    

class WritingTasks(models.Model):
    writing_test = models.ForeignKey(Writing, on_delete=models.CASCADE, related_name="tasks", null=True)
    task_number = models.IntegerField(default=1)
    task = models.TextField(null=True, blank=True)
    task_image = models.ImageField()