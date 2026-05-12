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
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="on creation", db_index=True)
        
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


class Speaking(models.Model):
    test = models.OneToOneField(Test, on_delete=models.CASCADE, related_name="speaking")
    time_limit = models.IntegerField(default=900)  # 15 minutes in seconds
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    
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


class SpeakingPart(models.Model):
    PART_TYPES = [
        (1, "Part 1 - Introduction and Interview"),
        (2, "Part 2 - Long Turn"),
        (3, "Part 3 - Discussion"),
    ]
    
    speaking_test = models.ForeignKey(Speaking, on_delete=models.CASCADE, related_name="parts", null=True)
    part_number = models.IntegerField(choices=PART_TYPES)
    title = models.CharField(max_length=255)
    instructions = models.TextField()
    time_limit = models.IntegerField()  # Time limit in seconds
    preparation_time = models.IntegerField(default=0)  # Preparation time for Part 2
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['part_number']


class SpeakingQuestion(models.Model):
    speaking_part = models.ForeignKey(SpeakingPart, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()  # Text version for admin reference
    question_audio = models.FileField(upload_to="speaking_questions/", null=True, blank=True)  # Audio file of the question
    question_order = models.IntegerField()
    time_limit = models.IntegerField()  # Time limit for this specific question in seconds
    is_cue_card = models.BooleanField(default=False)  # True for Part 2 cue card
    cue_card_points = models.TextField(blank=True, null=True)  # Bullet points for Part 2
    
    class Meta:
        ordering = ['question_order']

