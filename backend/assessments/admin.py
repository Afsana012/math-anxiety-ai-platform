from django.contrib import admin

from .models import Attempt, Question


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["__str__", "kind", "topic", "is_active"]
    list_filter = ["kind", "topic"]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ["student", "kind", "score", "created_at"]
