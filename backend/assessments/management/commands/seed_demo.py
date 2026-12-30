from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from assessments.models import Question
from curriculum.models import Topic

# Shudhu local test-er jonno. Asol question bank ba validated AMAS item na.
DEMO_EMAIL = "demo.student@example.test"
DEMO_PASSWORD = "local-demo-Pass-4821"
DIAGNOSTIC = {
    "Fractions": [("DEMO: 1/2 + 1/4 = ?", "3/4"), ("DEMO: 2/3 of 9 = ?", "6")],
    "Linear Equations": [("DEMO: x + 5 = 12, x = ?", "7"), ("DEMO: 3x = 21, x = ?", "7")],
}
ANXIETY = ["DEMO: How do you feel before a math test?", "DEMO: How do you feel when asked to solve on the board?"]


class Command(BaseCommand):
    help = "Demo topic, question ar student (DEBUG only)"

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo only runs with DJANGO_DEBUG=1")
        for name, items in DIAGNOSTIC.items():
            topic, _ = Topic.objects.get_or_create(name=name)
            for text, answer in items:
                Question.objects.get_or_create(
                    text=text, defaults={"kind": "diagnostic", "topic": topic, "correct_answer": answer})
        for text in ANXIETY:
            Question.objects.get_or_create(text=text, defaults={"kind": "anxiety"})
        if not User.objects.filter(email=DEMO_EMAIL).exists():
            User.objects.create_user(DEMO_EMAIL, DEMO_PASSWORD)
        self.stdout.write("Demo data ready.")
