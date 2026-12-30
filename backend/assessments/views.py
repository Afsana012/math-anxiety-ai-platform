from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.response import Response as ApiResponse
from rest_framework.views import APIView

from .models import Attempt, Kind, Question, Response
from .scoring import anxiety_score, topic_status


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ["id", "kind", "text"]  # correct_answer kokhono pathabe na


class QuestionListView(generics.ListAPIView):
    serializer_class = QuestionSerializer

    def get_queryset(self):
        return Question.objects.filter(kind=self.kwargs["kind"], is_active=True).order_by("id")


class AnswerSerializer(serializers.Serializer):
    question = serializers.IntegerField()
    answer = serializers.CharField(max_length=200)
    response_ms = serializers.IntegerField(min_value=0, required=False)


class AttemptSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Kind.choices)
    answers = AnswerSerializer(many=True, allow_empty=False)


class SubmitAttemptView(APIView):
    def post(self, request):
        payload = AttemptSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        kind, answers = payload.validated_data["kind"], payload.validated_data["answers"]
        questions = {q.id: q for q in Question.objects.filter(kind=kind, is_active=True)}

        # BR-03: shob question-er answer ekbar kore thakte hobe
        if sorted(a["question"] for a in answers) != sorted(questions):
            raise serializers.ValidationError("Answer every question exactly once.")

        rows = []
        for item in answers:
            question, answer = questions[item["question"]], item["answer"].strip()
            correct = None
            if kind == Kind.DIAGNOSTIC:
                correct = answer.casefold() == question.correct_answer.strip().casefold()
            rows.append(Response(question=question, answer=answer, is_correct=correct,
                                 response_ms=item.get("response_ms")))

        if kind == Kind.ANXIETY:
            try:
                score = anxiety_score([int(r.answer) for r in rows])
            except ValueError:
                raise serializers.ValidationError("Ratings must be whole numbers from 1 to 5.")
        else:
            score = sum(r.is_correct for r in rows)

        with transaction.atomic():
            attempt = Attempt.objects.create(student=request.user, kind=kind, score=score)
            for row in rows:
                row.attempt = attempt
            Response.objects.bulk_create(rows)
        return ApiResponse({"id": attempt.id, "score": score}, status=status.HTTP_201_CREATED)


class KnowledgeGapView(APIView):
    def get(self, request):
        attempt = (Attempt.objects.filter(student=request.user, kind=Kind.DIAGNOSTIC)
                   .order_by("-created_at").first())
        if not attempt:
            return ApiResponse([])
        totals = {}
        for row in attempt.responses.select_related("question__topic"):
            topic = row.question.topic
            if topic:
                counts = totals.setdefault(topic.name, [0, 0])
                counts[0] += bool(row.is_correct)
                counts[1] += 1
        return ApiResponse([
            {"topic": name, "correct": c, "total": t, "status": topic_status(c, t)}
            for name, (c, t) in sorted(totals.items())
        ])
