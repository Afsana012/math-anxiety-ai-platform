import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def new_id() -> str:
    return str(uuid.uuid4())


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), default="student")  # student | teacher | admin
    academic_level: Mapped[str | None] = mapped_column(String(60))  # e.g. "Class 9"
    institution: Mapped[str | None] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Topic(Base):
    __tablename__ = "topics"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Concept(Base):
    __tablename__ = "concepts"
    __table_args__ = (UniqueConstraint("topic_id", "name"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id"))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    question_text: Mapped[str] = mapped_column(Text)
    class_level: Mapped[int] = mapped_column(Integer)  # 8-12
    question_type: Mapped[str] = mapped_column(String(20), default="mcq")  # mcq | numeric | fluency
    options: Mapped[str | None] = mapped_column(Text)  # JSON string for MCQ options
    correct_answer: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(10), default="medium")
    error_category: Mapped[str | None] = mapped_column(String(80))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class QuestionConcept(Base):
    __tablename__ = "question_concepts"
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)


class QuestionnaireItem(Base):
    __tablename__ = "questionnaire_items"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    item_text: Mapped[str] = mapped_column(Text)
    is_reverse_scored: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    mode: Mapped[str] = mapped_column(String(20), default="mixed")  # timed | untimed | mixed
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    webcam_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Response(Base):
    __tablename__ = "responses"
    __table_args__ = (UniqueConstraint("session_id", "question_id"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"))
    given_answer: Mapped[str | None] = mapped_column(Text)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    response_time_ms: Mapped[int | None] = mapped_column(Integer)
    answer_changes: Mapped[int] = mapped_column(Integer, default=0)
    deletions: Mapped[int] = mapped_column(Integer, default=0)
    pause_ms: Mapped[int | None] = mapped_column(Integer)


class QuestionnaireResponse(Base):
    __tablename__ = "questionnaire_responses"
    __table_args__ = (UniqueConstraint("session_id", "item_id"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), index=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("questionnaire_items.id"))
    likert_value: Mapped[int] = mapped_column(Integer)  # 1-5


class WorkingMemoryResult(Base):
    __tablename__ = "working_memory_results"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), unique=True)
    max_span: Mapped[int | None] = mapped_column(Integer)
    correct_trials: Mapped[int | None] = mapped_column(Integer)
    total_trials: Mapped[int | None] = mapped_column(Integer)
    score: Mapped[float | None] = mapped_column(Numeric(5, 2))


class ScreeningResult(Base):
    __tablename__ = "screening_results"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), unique=True)
    questionnaire_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    diagnostic_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    fluency_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    timed_untimed_gap: Mapped[float | None] = mapped_column(Numeric(5, 2))
    working_memory_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    fused_level: Mapped[str | None] = mapped_column(String(10))  # low | moderate | high
    method: Mapped[str] = mapped_column(String(60), default="rule_v1")
    uncertainty_note: Mapped[str | None] = mapped_column(Text)
    is_educational_only: Mapped[bool] = mapped_column(Boolean, default=True)


class GapProfile(Base):
    __tablename__ = "gap_profiles"
    __table_args__ = (UniqueConstraint("session_id", "concept_id"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), index=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    score_percent: Mapped[float] = mapped_column(Numeric(5, 2))
    evidence_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))  # strong | moderate | needs_practice | weak


class LearningResource(Base):
    __tablename__ = "learning_resources"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(String(240))
    resource_type: Mapped[str] = mapped_column(String(20))
    url: Mapped[str | None] = mapped_column(Text)
    cost_type: Mapped[str] = mapped_column(String(10), default="free")
    difficulty: Mapped[str] = mapped_column(String(10), default="medium")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Recommendation(Base):
    __tablename__ = "recommendations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"))
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    resource_id: Mapped[str | None] = mapped_column(ForeignKey("learning_resources.id"))
    reason: Mapped[str] = mapped_column(Text)
    priority: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="pending")


class ConceptPrerequisite(Base):
    __tablename__ = "concept_prerequisites"
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)
    prerequisite_concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)


class ResourceConcept(Base):
    __tablename__ = "resource_concepts"
    resource_id: Mapped[str] = mapped_column(ForeignKey("learning_resources.id"), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)
    relevance: Mapped[float] = mapped_column(Numeric(3, 2), default=1.0)


class UniversityCourse(Base):
    __tablename__ = "university_courses"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    course_code: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    university: Mapped[str | None] = mapped_column(String(160))
    programme: Mapped[str | None] = mapped_column(String(160))


class CourseConceptMapping(Base):
    __tablename__ = "course_concept_mappings"
    course_id: Mapped[str] = mapped_column(ForeignKey("university_courses.id"), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)
    is_foundational: Mapped[bool] = mapped_column(Boolean, default=False)


class BehaviouralIndicators(Base):
    __tablename__ = "behavioural_indicators"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), unique=True)
    avg_response_time_ms: Mapped[int | None] = mapped_column(Integer)
    hesitation_count: Mapped[int] = mapped_column(Integer, default=0)
    answer_change_count: Mapped[int] = mapped_column(Integer, default=0)
    deletion_count: Mapped[int] = mapped_column(Integer, default=0)
    is_supplementary: Mapped[bool] = mapped_column(Boolean, default=True)


class TeacherAssignment(Base):
    __tablename__ = "teacher_assignments"
    teacher_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("assessment_sessions.id"))
    author_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    author_role: Mapped[str] = mapped_column(String(20))  # student | teacher | parent
    feedback_type: Mapped[str] = mapped_column(String(20))  # reflection | support | review
    content: Mapped[str] = mapped_column(Text)
    # Reflection/feedback is context for humans, never direct anxiety evidence.
    is_context_only: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ProgressSnapshot(Base):
    __tablename__ = "progress_snapshots"
    __table_args__ = (UniqueConstraint("student_id", "sequence_no"),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("assessment_sessions.id"), unique=True)
    sequence_no: Mapped[int] = mapped_column(Integer)
    overall_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    anxiety_level: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DataDeletionRequest(Base):
    __tablename__ = "data_deletion_requests"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), unique=True, index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
