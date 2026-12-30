from django.db import models


class Resource(models.Model):
    class Type(models.TextChoices):
        VIDEO = "video"
        TEXTBOOK = "textbook"
        COURSE = "course"
        PRACTICE = "practice"
        SUPPORT = "support"

    title = models.CharField(max_length=200)
    url = models.URLField(blank=True)
    type = models.CharField(max_length=10, choices=Type.choices)
    topic = models.ForeignKey("curriculum.Topic", null=True, blank=True, on_delete=models.CASCADE)
    is_free = models.BooleanField(default=True)

    def __str__(self):
        return self.title
