from django.db import models


class Topic(models.Model):
    name = models.CharField(max_length=100, unique=True)
    prerequisites = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="unlocks")

    def __str__(self):
        return self.name
