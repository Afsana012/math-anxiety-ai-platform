from django.conf import settings
from django.db import models


class Kind(models.TextChoices):
    ANXIETY = "anxiety"
    DIAGNOSTIC = "diagnostic"


class Question(models.Model):
    kind = models.CharField(max_length=12, choices=Kind.choices)
    topic = models.ForeignKey("curriculum.Topic", null=True, blank=True, on_delete=models.PROTECT)
    text = models.TextField()
    correct_answer = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.text[:60]


class Attempt(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    score = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class Response(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="responses")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    answer = models.CharField(max_length=200)
    is_correct = models.BooleanField(null=True)
    response_ms = models.PositiveIntegerField(null=True)
