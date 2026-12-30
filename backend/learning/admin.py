from django.contrib import admin

from .models import Resource

admin.site.register(Resource, list_display=["title", "type", "topic", "is_free"])
