import json
import os
import re
import time
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, text
from sqlalchemy.orm import Session as DbSession

from .database import Base, engine, get_db
from .models import (
    AssessmentSession,
    BehaviouralIndicators,
    Concept,
    ConceptPrerequisite,
    CourseConceptMapping,
    DataDeletionRequest,
    Feedback,
    GapProfile,
    LearningResource,
    Question,
    QuestionConcept,
    QuestionnaireItem,
    QuestionnaireResponse,
    ProgressSnapshot,
    Recommendation,
    ResourceConcept,
    Response,
    ScreeningResult,
    TeacherAssignment,
    Topic,
    UniversityCourse,
    User,
    WorkingMemoryResult,
)
from .security import create_access_token, decode_token, hash_password, verify_password

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
configured_origins = os.getenv("CORS_ORIGINS", "")
CORS_ORIGINS = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
if APP_ENV == "production":
    if not CORS_ORIGINS:
        raise RuntimeError("CORS_ORIGINS must be configured in production")
    if "*" in CORS_ORIGINS:
        raise RuntimeError("Wildcard CORS origins are not allowed in production")
elif not CORS_ORIGINS:
    CORS_ORIGINS = ["http://localhost:3000"]

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Math Anxiety Platform API", version="0.1.0")

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
bearer = HTTPBearer(auto_error=False)

EDUCATIONAL_NOTE = (
    "Educational screening only — this is not a clinical diagnosis."
)


# ---------- schemas ----------
CLASS_LEVELS = {f"Class {level}" for level in range(8, 13)}
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class RegisterIn(BaseModel):
    name: str = Field(max_length=120)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    role: str = "student"
    academic_level: str | None = None  # e.g. "Class 9"
    institution: str | None = Field(default=None, max_length=160)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name cannot be empty")
        return value.strip()

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address")
        return value

    @field_validator("academic_level")
    @classmethod
    def known_class(cls, value: str | None) -> str | None:
        if value is not None and value not in CLASS_LEVELS:
            raise ValueError("Class must be between 8 and 12")
        return value


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    academic_level: str | None = None
    institution: str | None = None


class ProfileUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    academic_level: str | None = Field(default=None, max_length=60)
    institution: str | None = Field(default=None, max_length=160)


class TopicIn(BaseModel):
    name: str
    description: str | None = None
    sort_order: int = 0


class ConceptIn(BaseModel):
    topic_id: str
    name: str
    description: str | None = None


class QuestionIn(BaseModel):
    question_text: str
    class_level: int = Field(ge=8, le=12)
    question_type: str = "mcq"
    options: list[str] | None = None
    correct_answer: str
    difficulty: str = "medium"
    error_category: str | None = None
    concept_ids: list[str] = []


class QuestionnaireItemIn(BaseModel):
    item_text: str
    is_reverse_scored: bool = False
    sort_order: int = 0


class ResourceIn(BaseModel):
    title: str
    resource_type: str  # video | textbook | course | practice | revision | interactive
    url: str | None = None
    cost_type: str = "free"  # free | paid — must always be labelled
    difficulty: str = "medium"
    concept_ids: list[str] = []


class CourseIn(BaseModel):
    course_code: str
    title: str
    university: str | None = None
    programme: str | None = None


class CourseMappingIn(BaseModel):
    concept_id: str
    is_foundational: bool = False


# ---------- auth helpers ----------
def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: DbSession = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        payload = decode_token(creds.credentials)
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    user = db.get(User, payload.get("sub"))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user


def require_role(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return user

    return checker


# ---------- endpoints ----------
@app.get("/health")
def health(db: DbSession = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "note": EDUCATIONAL_NOTE}


@app.post("/api/v1/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: DbSession = Depends(get_db)):
    if body.role == "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Admin accounts must be created with backend/create_admin.py",
        )
    if body.role not in ("student", "teacher"):
        raise HTTPException(400, "Invalid role")
    if db.query(User).filter(func.lower(User.email) == body.email).first():
        raise HTTPException(400, "Email already registered")
    user = User(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role=body.role,
        academic_level=body.academic_level,
        institution=body.institution,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# Failed-login throttle. In memory, so per process and reset on restart.
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 15 * 60
failed_logins: dict[tuple[str, str], list[float]] = {}


@app.post("/api/v1/auth/login")
def login(body: LoginIn, request: Request, db: DbSession = Depends(get_db)):
    email = body.email.strip().lower()
    key = (request.client.host if request.client else "", email)
    now = time.monotonic()
    recent = [t for t in failed_logins.get(key, []) if now - t < LOCKOUT_SECONDS]
    if len(recent) >= MAX_FAILED_LOGINS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed attempts. Please try again in 15 minutes.",
        )
    user = db.query(User).filter(func.lower(User.email) == email).first()
    if user is None or not verify_password(body.password, user.password_hash):
        failed_logins[key] = recent + [now]
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    failed_logins.pop(key, None)
    return {"access_token": create_access_token(user.id, user.role), "token_type": "bearer"}


@app.get("/api/v1/users/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@app.patch("/api/v1/users/me", response_model=UserOut)
def update_me(
    body: ProfileUpdateIn,
    db: DbSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    fields = body.model_fields_set
    if not fields:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No profile fields were provided")

    if "name" in fields:
        name = (body.name or "").strip()
        if not name:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Name cannot be empty")
        user.name = name

    if "institution" in fields:
        institution = body.institution.strip() if body.institution else ""
        user.institution = institution or None

    if "academic_level" in fields:
        if user.role != "student":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Only students can update academic level")
        if body.academic_level is not None and body.academic_level not in {
            f"Class {level}" for level in range(8, 13)
        }:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid academic level")
        user.academic_level = body.academic_level

    db.commit()
    db.refresh(user)
    return user


@app.get("/api/v1/users/me/deletion-request")
def get_my_deletion_request(
    db: DbSession = Depends(get_db),
    user: User = Depends(require_role("student")),
):
    request = db.query(DataDeletionRequest).filter(
        DataDeletionRequest.student_id == user.id,
        DataDeletionRequest.status == "pending",
    ).first()
    return {
        "request": {
            "id": request.id,
            "status": request.status,
            "created_at": request.created_at.isoformat(),
        } if request else None
    }


@app.post("/api/v1/users/me/deletion-request", status_code=201)
def create_my_deletion_request(
    db: DbSession = Depends(get_db),
    user: User = Depends(require_role("student")),
):
    existing = db.query(DataDeletionRequest).filter(
        DataDeletionRequest.student_id == user.id,
        DataDeletionRequest.status == "pending",
    ).first()
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "A deletion request is already pending")
    request = DataDeletionRequest(student_id=user.id)
    db.add(request)
    db.commit()
    db.refresh(request)
    return {
        "id": request.id,
        "status": request.status,
        "created_at": request.created_at.isoformat(),
        "message": "Your request is pending administrator verification.",
    }


@app.post("/api/v1/users/me/deletion-request/cancel")
def cancel_my_deletion_request(
    db: DbSession = Depends(get_db),
    user: User = Depends(require_role("student")),
):
    request = db.query(DataDeletionRequest).filter(
        DataDeletionRequest.student_id == user.id,
        DataDeletionRequest.status == "pending",
    ).first()
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No pending deletion request")
    db.delete(request)
    db.commit()
    return {"cancelled": True}


class FulfillDeletionIn(BaseModel):
    confirmation: str
    approval_verified: bool


@app.get("/api/v1/admin/data-deletion-requests")
def list_data_deletion_requests(
    db: DbSession = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    requests = db.query(DataDeletionRequest, User).join(
        User, User.id == DataDeletionRequest.student_id
    ).filter(DataDeletionRequest.status == "pending").order_by(
        DataDeletionRequest.created_at
    ).all()
    return [{
        "id": request.id,
        "student_id": student.id,
        "student_name": student.name,
        "student_email": student.email,
        "academic_level": student.academic_level,
        "created_at": request.created_at.isoformat(),
    } for request, student in requests]


@app.post("/api/v1/admin/data-deletion-requests/{request_id}/fulfill")
def fulfill_data_deletion_request(
    request_id: str,
    body: FulfillDeletionIn,
    db: DbSession = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    if body.confirmation != "DELETE" or not body.approval_verified:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Type DELETE and verify the approved request before proceeding",
        )

    request = db.query(DataDeletionRequest).filter(
        DataDeletionRequest.id == request_id,
        DataDeletionRequest.status == "pending",
    ).with_for_update().first()
    if request is None or request.student_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pending deletion request not found")

    student = db.get(User, request.student_id)
    if student is None or student.role != "student":
        raise HTTPException(status.HTTP_409_CONFLICT, "Request does not belong to an active student")

    session_ids = [
        row[0] for row in db.query(AssessmentSession.id).filter(
            AssessmentSession.student_id == student.id
        ).all()
    ]

    request.student_id = None
    request.status = "completed"
    request.processed_at = datetime.now(timezone.utc)
    request.processed_by = user.id
    db.flush()

    if session_ids:
        db.query(Response).filter(Response.session_id.in_(session_ids)).delete(
            synchronize_session=False
        )
        db.query(QuestionnaireResponse).filter(
            QuestionnaireResponse.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(WorkingMemoryResult).filter(
            WorkingMemoryResult.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(ScreeningResult).filter(
            ScreeningResult.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(GapProfile).filter(
            GapProfile.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(BehaviouralIndicators).filter(
            BehaviouralIndicators.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(Recommendation).filter(
            Recommendation.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(ProgressSnapshot).filter(
            ProgressSnapshot.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(Feedback).filter(
            Feedback.session_id.in_(session_ids)
        ).delete(synchronize_session=False)

    db.query(Recommendation).filter(
        Recommendation.student_id == student.id
    ).delete(synchronize_session=False)
    db.query(ProgressSnapshot).filter(
        ProgressSnapshot.student_id == student.id
    ).delete(synchronize_session=False)
    db.query(Feedback).filter(
        Feedback.author_id == student.id
    ).delete(synchronize_session=False)
    db.query(TeacherAssignment).filter(
        TeacherAssignment.student_id == student.id
    ).delete(synchronize_session=False)
    if session_ids:
        db.query(AssessmentSession).filter(
            AssessmentSession.id.in_(session_ids)
        ).delete(synchronize_session=False)

    db.delete(student)
    db.commit()
    return {
        "completed": True,
        "request_id": request.id,
        "message": "Student account and linked assessment data were deleted.",
    }


@app.get("/api/v1/admin/topics")
def list_topics(db: DbSession = Depends(get_db), _: User = Depends(require_role("admin", "teacher"))):
    return [{"id": t.id, "name": t.name, "description": t.description} for t in db.query(Topic).all()]


@app.post("/api/v1/admin/topics", status_code=201)
def create_topic(body: TopicIn, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    topic = Topic(name=body.name, description=body.description, sort_order=body.sort_order)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return {"id": topic.id, "name": topic.name, "description": topic.description}


@app.get("/api/v1/admin/concepts")
def list_concepts(db: DbSession = Depends(get_db), _: User = Depends(require_role("admin", "teacher"))):
    return [{"id": c.id, "topic_id": c.topic_id, "name": c.name, "description": c.description}
            for c in db.query(Concept).all()]


@app.get("/api/v1/admin/users")
def list_users(role: str | None = None, db: DbSession = Depends(get_db),
               _: User = Depends(require_role("admin"))):
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role)
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role,
             "academic_level": u.academic_level, "institution": u.institution}
            for u in query.all()]


@app.post("/api/v1/admin/concepts", status_code=201)
def create_concept(body: ConceptIn, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    if db.get(Topic, body.topic_id) is None:
        raise HTTPException(400, "Topic not found")
    concept = Concept(topic_id=body.topic_id, name=body.name, description=body.description)
    db.add(concept)
    db.commit()
    db.refresh(concept)
    return {"id": concept.id, "topic_id": concept.topic_id, "name": concept.name}


# ---------- admin: questions / questionnaire / resources / courses ----------
@app.post("/api/v1/admin/questions", status_code=201)
def create_question(body: QuestionIn, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    if body.question_type not in ("mcq", "numeric", "fluency"):
        raise HTTPException(400, "Invalid question_type")
    for cid in body.concept_ids:
        if db.get(Concept, cid) is None:
            raise HTTPException(400, f"Concept not found: {cid}")
    q = Question(
        question_text=body.question_text,
        class_level=body.class_level,
        question_type=body.question_type,
        options=json.dumps(body.options) if body.options else None,
        correct_answer=body.correct_answer,
        difficulty=body.difficulty,
        error_category=body.error_category,
    )
    db.add(q)
    db.flush()
    for cid in body.concept_ids:
        db.add(QuestionConcept(question_id=q.id, concept_id=cid))
    db.commit()
    db.refresh(q)
    return {"id": q.id, "question_text": q.question_text, "class_level": q.class_level,
            "question_type": q.question_type, "concept_ids": body.concept_ids}


@app.get("/api/v1/admin/questions")
def list_questions(class_level: int | None = None, concept_id: str | None = None,
                   db: DbSession = Depends(get_db), _: User = Depends(require_role("admin", "teacher"))):
    query = db.query(Question)
    if class_level is not None:
        query = query.filter(Question.class_level == class_level)
    if concept_id is not None:
        query = query.join(QuestionConcept, QuestionConcept.question_id == Question.id).filter(
            QuestionConcept.concept_id == concept_id)
    out = []
    for q in query.all():
        cids = [qc.concept_id for qc in db.query(QuestionConcept).filter(QuestionConcept.question_id == q.id).all()]
        out.append({"id": q.id, "question_text": q.question_text, "class_level": q.class_level,
                    "question_type": q.question_type, "difficulty": q.difficulty,
                    "options": json.loads(q.options) if q.options else None, "concept_ids": cids})
    return out


@app.delete("/api/v1/admin/questions/{question_id}")
def deactivate_question(question_id: str, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    q = db.get(Question, question_id)
    if q is None:
        raise HTTPException(404, "Question not found")
    q.is_active = False
    db.commit()
    return {"id": q.id, "is_active": False}


@app.post("/api/v1/admin/concepts/{concept_id}/prerequisites", status_code=201)
def add_prerequisite(concept_id: str, prerequisite_concept_id: str,
                       db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    if db.get(Concept, concept_id) is None or db.get(Concept, prerequisite_concept_id) is None:
        raise HTTPException(400, "Concept not found")
    if concept_id == prerequisite_concept_id:
        raise HTTPException(400, "A concept cannot be its own prerequisite")
    db.add(ConceptPrerequisite(concept_id=concept_id, prerequisite_concept_id=prerequisite_concept_id))
    db.commit()
    return {"concept_id": concept_id, "prerequisite_concept_id": prerequisite_concept_id}


@app.post("/api/v1/admin/questionnaire-items", status_code=201)
def create_questionnaire_item(body: QuestionnaireItemIn, db: DbSession = Depends(get_db),
                              _: User = Depends(require_role("admin"))):
    item = QuestionnaireItem(item_text=body.item_text, is_reverse_scored=body.is_reverse_scored,
                             sort_order=body.sort_order)
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "item_text": item.item_text, "sort_order": item.sort_order}


@app.get("/api/v1/questionnaire-items")
def list_questionnaire_items(db: DbSession = Depends(get_db), _: User = Depends(get_current_user)):
    items = db.query(QuestionnaireItem).filter(QuestionnaireItem.is_active == True).order_by(
        QuestionnaireItem.sort_order).all()
    return [{"id": i.id, "item_text": i.item_text, "sort_order": i.sort_order,
             "is_reverse_scored": i.is_reverse_scored} for i in items]


@app.post("/api/v1/admin/resources", status_code=201)
def create_resource(body: ResourceIn, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    if body.cost_type not in ("free", "paid"):
        raise HTTPException(400, "cost_type must be free or paid")
    for cid in body.concept_ids:
        if db.get(Concept, cid) is None:
            raise HTTPException(400, f"Concept not found: {cid}")
    r = LearningResource(title=body.title, resource_type=body.resource_type, url=body.url,
                         cost_type=body.cost_type, difficulty=body.difficulty)
    db.add(r)
    db.flush()
    for cid in body.concept_ids:
        db.add(ResourceConcept(resource_id=r.id, concept_id=cid))
    db.commit()
    db.refresh(r)
    return {"id": r.id, "title": r.title, "cost_type": r.cost_type, "concept_ids": body.concept_ids}


@app.get("/api/v1/resources")
def list_resources(concept_id: str | None = None, db: DbSession = Depends(get_db),
                   _: User = Depends(get_current_user)):
    query = db.query(LearningResource).filter(LearningResource.is_active == True)
    if concept_id is not None:
        query = query.join(ResourceConcept, ResourceConcept.resource_id == LearningResource.id).filter(
            ResourceConcept.concept_id == concept_id)
    return [{"id": r.id, "title": r.title, "resource_type": r.resource_type, "url": r.url,
             "cost_type": r.cost_type, "difficulty": r.difficulty} for r in query.all()]


@app.post("/api/v1/admin/courses", status_code=201)
def create_course(body: CourseIn, db: DbSession = Depends(get_db), _: User = Depends(require_role("admin"))):
    c = UniversityCourse(course_code=body.course_code, title=body.title,
                         university=body.university, programme=body.programme)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "course_code": c.course_code, "title": c.title}


@app.post("/api/v1/admin/courses/{course_id}/concept-mappings", status_code=201)
def map_course_concept(course_id: str, body: CourseMappingIn, db: DbSession = Depends(get_db),
                       _: User = Depends(require_role("admin"))):
    if db.get(UniversityCourse, course_id) is None or db.get(Concept, body.concept_id) is None:
        raise HTTPException(400, "Course or concept not found")
    db.add(CourseConceptMapping(course_id=course_id, concept_id=body.concept_id,
                                is_foundational=body.is_foundational))
    db.commit()
    return {"course_id": course_id, "concept_id": body.concept_id, "is_foundational": body.is_foundational}


# ---------- assessment engine ----------
class SessionIn(BaseModel):
    mode: str = "mixed"  # timed | untimed | mixed
    webcam_consent: bool = False


class QuestionnaireAnswerIn(BaseModel):
    item_id: str
    likert_value: int = Field(ge=1, le=5)


class QuestionnaireSubmitIn(BaseModel):
    answers: list[QuestionnaireAnswerIn]


class ResponseIn(BaseModel):
    question_id: str
    given_answer: str | None = None
    response_time_ms: int | None = None
    answer_changes: int = 0
    deletions: int = 0
    pause_ms: int | None = None


class ResponsesSubmitIn(BaseModel):
    responses: list[ResponseIn]


class WorkingMemoryIn(BaseModel):
    max_span: int
    correct_trials: int
    total_trials: int
    score: float


def _norm(answer: str | None) -> str:
    return (answer or "").strip().lower()


def _get_owned_session(session_id: str, user: User, db: DbSession) -> AssessmentSession:
    session = db.get(AssessmentSession, session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    if user.role == "student" and session.student_id != user.id:
        raise HTTPException(403, "This is not your session")
    if user.role == "teacher" and not _teacher_assigned(db, user.id, session.student_id):
        raise HTTPException(403, "This student is not assigned to you")
    return session


def _teacher_assigned(db: DbSession, teacher_id: str, student_id: str) -> bool:
    from .models import TeacherAssignment
    return db.query(TeacherAssignment).filter(
        TeacherAssignment.teacher_id == teacher_id,
        TeacherAssignment.student_id == student_id).first() is not None


def _student_class_level(user: User) -> int | None:
    if user.academic_level:
        digits = "".join(ch for ch in user.academic_level if ch.isdigit())
        if digits:
            lvl = int(digits)
            if 8 <= lvl <= 12:
                return lvl
    return None


@app.post("/api/v1/sessions", status_code=201)
def create_session(body: SessionIn, db: DbSession = Depends(get_db),
                   user: User = Depends(require_role("student"))):
    if body.mode not in ("timed", "untimed", "mixed"):
        raise HTTPException(400, "mode must be timed, untimed or mixed")
    session = AssessmentSession(student_id=user.id, mode=body.mode, webcam_consent=body.webcam_consent)
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": session.id, "mode": session.mode, "status": session.status,
            "webcam_consent": session.webcam_consent, "educational_only": True,
            "note": EDUCATIONAL_NOTE}


@app.get("/api/v1/sessions/{session_id}")
def get_session(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    return {
        "id": session.id, "mode": session.mode, "status": session.status,
        "questionnaire_answers": db.query(QuestionnaireResponse).filter(
            QuestionnaireResponse.session_id == session.id).count(),
        "test_responses": db.query(Response).filter(Response.session_id == session.id).count(),
        "has_working_memory": db.query(WorkingMemoryResult).filter(
            WorkingMemoryResult.session_id == session.id).first() is not None,
    }


@app.post("/api/v1/sessions/{session_id}/questionnaire-responses")
def submit_questionnaire(session_id: str, body: QuestionnaireSubmitIn,
                         db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    if session.status != "in_progress":
        raise HTTPException(400, "Session is not in progress")
    active_items = db.query(QuestionnaireItem).filter(QuestionnaireItem.is_active == True).all()
    active_ids = {i.id for i in active_items}
    answered_ids = {a.item_id for a in body.answers}
    if answered_ids != active_ids:
        missing = active_ids - answered_ids
        extra = answered_ids - active_ids
        raise HTTPException(400, f"All questionnaire items must be answered. missing={len(missing)} unknown={len(extra)}")
    db.query(QuestionnaireResponse).filter(QuestionnaireResponse.session_id == session.id).delete()
    for a in body.answers:
        db.add(QuestionnaireResponse(session_id=session.id, item_id=a.item_id, likert_value=a.likert_value))
    db.commit()
    return {"session_id": session.id, "answers_saved": len(body.answers)}


PREREQ_QUESTIONS_PER_CONCEPT = 3  # = MIN_EVIDENCE, so a prerequisite can actually be judged


@app.get("/api/v1/sessions/{session_id}/test")
def get_test(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    level = _student_class_level(user) if user.role == "student" else None
    query = db.query(Question).filter(Question.is_active == True)
    if level is not None:
        query = query.filter(Question.class_level == level)
    questions = query.all()

    def q_dict(q, is_prereq: bool) -> dict:
        cids = [qc.concept_id for qc in db.query(QuestionConcept).filter(
            QuestionConcept.question_id == q.id).all()]
        return {
            "id": q.id, "question_text": q.question_text, "class_level": q.class_level,
            "question_type": q.question_type,
            "options": json.loads(q.options) if q.options else None,
            "difficulty": q.difficulty, "concept_ids": cids,
            "is_prerequisite": is_prereq,
            # timed mode: suggested per-question limit; untimed: no pressure (report: timed vs untimed comparison)
            "time_limit_sec": 90 if session.mode == "timed" else None,
        }

    out = [q_dict(q, False) for q in questions]
    prereq_concepts: list[dict] = []

    if level is not None:
        # Prerequisite testing (plan rule): also test direct prerequisites of
        # this level's concepts, using questions from earlier classes — up to
        # PREREQ_QUESTIONS_PER_CONCEPT per prerequisite concept. These feed the
        # gap profile only; headline scores stay own-level (see analysis.py).
        from .models import ConceptPrerequisite
        own_concept_ids = {cid for q in out for cid in q["concept_ids"]}
        own_qids = {q["id"] for q in out}
        prereq_ids: list[str] = []
        for cid in own_concept_ids:
            for p in db.query(ConceptPrerequisite).filter(
                    ConceptPrerequisite.concept_id == cid).all():
                if p.prerequisite_concept_id not in prereq_ids:
                    prereq_ids.append(p.prerequisite_concept_id)
        for pcid in prereq_ids:
            candidates = (
                db.query(Question)
                .join(QuestionConcept, QuestionConcept.question_id == Question.id)
                .filter(QuestionConcept.concept_id == pcid,
                        Question.is_active == True,
                        Question.class_level < level)
                .order_by(Question.class_level.desc())
                .all())
            picked = [q for q in candidates if q.id not in own_qids][:PREREQ_QUESTIONS_PER_CONCEPT]
            if picked:
                concept = db.get(Concept, pcid)
                prereq_concepts.append({"concept_id": pcid,
                                        "concept_name": concept.name if concept else pcid})
                out.extend(q_dict(q, True) for q in picked)

    return {"session_id": session.id, "mode": session.mode, "class_level": level,
            "prerequisite_concepts": prereq_concepts, "questions": out}


@app.post("/api/v1/sessions/{session_id}/responses")
def submit_responses(session_id: str, body: ResponsesSubmitIn,
                     db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    if session.status != "in_progress":
        raise HTTPException(400, "Session is not in progress")
    saved = 0
    for r in body.responses:
        q = db.get(Question, r.question_id)
        if q is None or not q.is_active:
            raise HTTPException(400, f"Question not found: {r.question_id}")
        existing = db.query(Response).filter(Response.session_id == session.id,
                                             Response.question_id == q.id).first()
        is_correct = _norm(r.given_answer) == _norm(q.correct_answer) if r.given_answer is not None else False
        if existing is None:
            db.add(Response(session_id=session.id, question_id=q.id, given_answer=r.given_answer,
                            is_correct=is_correct, response_time_ms=r.response_time_ms,
                            answer_changes=r.answer_changes, deletions=r.deletions, pause_ms=r.pause_ms))
        else:
            existing.given_answer = r.given_answer
            existing.is_correct = is_correct
            existing.response_time_ms = r.response_time_ms
            existing.answer_changes = r.answer_changes
            existing.deletions = r.deletions
            existing.pause_ms = r.pause_ms
        saved += 1
    db.commit()
    return {"session_id": session.id, "responses_saved": saved}


@app.post("/api/v1/sessions/{session_id}/working-memory")
def submit_working_memory(session_id: str, body: WorkingMemoryIn,
                          db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    existing = db.query(WorkingMemoryResult).filter(WorkingMemoryResult.session_id == session.id).first()
    if existing is None:
        db.add(WorkingMemoryResult(session_id=session.id, max_span=body.max_span,
                                   correct_trials=body.correct_trials, total_trials=body.total_trials,
                                   score=body.score))
    else:
        existing.max_span = body.max_span
        existing.correct_trials = body.correct_trials
        existing.total_trials = body.total_trials
        existing.score = body.score
    db.commit()
    # Working memory is a SEPARATE construct (report rule) — stored and returned separately, never an anxiety score.
    return {"session_id": session.id, "working_memory_saved": True, "stored_separately": True}


@app.post("/api/v1/sessions/{session_id}/complete")
def complete_session(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    session = _get_owned_session(session_id, user, db)
    from datetime import datetime, timezone
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)
    db.flush()
    # Analysis runs on completion: gaps + screening + recommendations + progress
    from .analysis import analyse_gaps, analyse_session, create_progress_snapshot, generate_recommendations
    gaps, _insufficient = analyse_gaps(db, session)
    analyse_session(db, session)
    generate_recommendations(db, session, gaps)
    create_progress_snapshot(db, session)
    db.commit()
    return {"session_id": session.id, "status": "completed", "analysis_done": True}


@app.get("/api/v1/sessions/{session_id}/recommendations")
def get_recommendations(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    from .models import Concept as ConceptModel, LearningResource, Recommendation
    session = _get_owned_session(session_id, user, db)
    recs = db.query(Recommendation).filter(Recommendation.session_id == session.id).order_by(
        Recommendation.priority).all()
    out = []
    for r in recs:
        concept = db.get(ConceptModel, r.concept_id)
        resource = db.get(LearningResource, r.resource_id) if r.resource_id else None
        out.append({
            "id": r.id, "concept_id": r.concept_id,
            "concept_name": concept.name if concept else r.concept_id,
            "reason": r.reason, "priority": r.priority, "status": r.status,
            "resource": ({"id": resource.id, "title": resource.title,
                          "resource_type": resource.resource_type, "url": resource.url,
                          "cost_type": resource.cost_type, "difficulty": resource.difficulty}
                         if resource else None),
        })
    return {"session_id": session.id, "recommendations": out}


@app.patch("/api/v1/recommendations/{recommendation_id}")
def update_recommendation(recommendation_id: str, body: dict, db: DbSession = Depends(get_db),
                          user: User = Depends(require_role("student"))):
    from .models import Recommendation
    rec = db.get(Recommendation, recommendation_id)
    if rec is None:
        raise HTTPException(404, "Recommendation not found")
    if rec.student_id != user.id:
        raise HTTPException(403, "This is not your recommendation")
    new_status = (body or {}).get("status")
    if new_status not in ("viewed", "completed", "dismissed", "pending"):
        raise HTTPException(400, "Invalid status")
    rec.status = new_status
    db.commit()
    return {"id": rec.id, "status": rec.status}


@app.get("/api/v1/students/me/progress")
def my_progress(db: DbSession = Depends(get_db), user: User = Depends(require_role("student"))):
    from .models import ProgressSnapshot
    snaps = db.query(ProgressSnapshot).filter(ProgressSnapshot.student_id == user.id).order_by(
        ProgressSnapshot.sequence_no).all()
    out = [{"sequence_no": s.sequence_no, "session_id": s.session_id,
            "overall_score": float(s.overall_score) if s.overall_score is not None else None,
            "anxiety_level": s.anxiety_level,
            "created_at": s.created_at.isoformat() if s.created_at else None} for s in snaps]
    comparison = None
    if len(out) >= 2:
        first, latest = out[0], out[-1]
        if first["overall_score"] is not None and latest["overall_score"] is not None:
            comparison = {
                "first_score": first["overall_score"], "latest_score": latest["overall_score"],
                "score_change": round(latest["overall_score"] - first["overall_score"], 2),
                "first_anxiety_level": first["anxiety_level"],
                "latest_anxiety_level": latest["anxiety_level"],
            }
    return {"snapshots": out, "comparison": comparison}


@app.get("/api/v1/sessions/{session_id}/report")
def get_report(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    # Report = result + gaps + recommendations (REQ-86-93), with limitations statement.
    result = get_result(session_id, db=db, user=user)
    gaps = get_gaps(session_id, db=db, user=user)
    recs = get_recommendations(session_id, db=db, user=user)
    return {
        "report_title": "Mathematics Assessment Report",
        "educational_purpose": ("This report is for educational screening and learning support. "
                                "It is not a clinical or psychological diagnosis, and must not be "
                                "used alone for high-stakes academic decisions."),
        "result": result,
        "knowledge_gaps": gaps,
        "recommendations": recs,
        "limitations": ("Screening is rule-based (v1) and has not yet been validated on a research "
                        "dataset. Working memory is reported separately. Behavioural signals are "
                        "supplementary evidence only."),
    }


@app.get("/api/v1/sessions/{session_id}/result")
def get_result(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    from .models import BehaviouralIndicators, ScreeningResult, WorkingMemoryResult as WMR
    session = _get_owned_session(session_id, user, db)
    sr = db.query(ScreeningResult).filter(ScreeningResult.session_id == session.id).first()
    if sr is None:
        raise HTTPException(404, "Result not available yet — complete the assessment first")
    wm = db.query(WMR).filter(WMR.session_id == session.id).first()
    bi = db.query(BehaviouralIndicators).filter(BehaviouralIndicators.session_id == session.id).first()
    return {
        "session_id": session.id,
        "mode": session.mode,
        "scores": {
            "questionnaire": float(sr.questionnaire_score) if sr.questionnaire_score is not None else None,
            "diagnostic": float(sr.diagnostic_score) if sr.diagnostic_score is not None else None,
            "fluency": float(sr.fluency_score) if sr.fluency_score is not None else None,
            "timed_untimed_gap": float(sr.timed_untimed_gap) if sr.timed_untimed_gap is not None else None,
        },
        # Working memory is a separate construct — always its own section, never merged into the level.
        "working_memory": ({"max_span": wm.max_span, "score": float(wm.score) if wm.score is not None else None}
                           if wm else None),
        "behavioural_supplementary": ({"avg_response_time_ms": bi.avg_response_time_ms,
                                       "answer_changes": bi.answer_change_count,
                                       "deletions": bi.deletion_count,
                                       "hesitations": bi.hesitation_count} if bi else None),
        "screening": {
            "level": sr.fused_level,
            "method": sr.method,
            "educational_only": True,
            "note": EDUCATIONAL_NOTE,
            "uncertainty": sr.uncertainty_note,
        },
    }


@app.get("/api/v1/sessions/{session_id}/gaps")
def get_gaps(session_id: str, db: DbSession = Depends(get_db), user: User = Depends(get_current_user)):
    from .analysis import MIN_EVIDENCE, gap_dict
    from .models import GapProfile, QuestionConcept, Response as Resp
    session = _get_owned_session(session_id, user, db)
    gaps = db.query(GapProfile).filter(GapProfile.session_id == session.id).all()
    gap_concept_ids = {g.concept_id for g in gaps}
    # concepts seen in this session but below the evidence threshold
    seen: dict[str, int] = {}
    for r in db.query(Resp).filter(Resp.session_id == session.id).all():
        for qc in db.query(QuestionConcept).filter(QuestionConcept.question_id == r.question_id).all():
            seen[qc.concept_id] = seen.get(qc.concept_id, 0) + 1
    insufficient = []
    from .models import Concept as ConceptModel
    for cid, count in seen.items():
        if cid not in gap_concept_ids and count < MIN_EVIDENCE:
            c = db.get(ConceptModel, cid)
            insufficient.append({"concept_id": cid, "concept_name": c.name if c else cid,
                                 "evidence_count": count, "min_evidence_required": MIN_EVIDENCE})
    return {
        "session_id": session.id,
        "gaps": [gap_dict(db, g) for g in sorted(gaps, key=lambda g: float(g.score_percent))],
        "insufficient_evidence": insufficient,
        "note": "A concept is only judged when enough questions were answered (report rule: never from a single wrong answer).",
    }


@app.get("/api/v1/users/me/history")
def my_history(db: DbSession = Depends(get_db), user: User = Depends(require_role("student"))):
    sessions = db.query(AssessmentSession).filter(AssessmentSession.student_id == user.id).order_by(
        AssessmentSession.started_at.desc()).all()
    return [{"id": s.id, "mode": s.mode, "status": s.status,
             "started_at": s.started_at.isoformat() if s.started_at else None} for s in sessions]


# ---------- teacher (API spec §5: FR-16/17, human oversight) ----------
class TeacherAssignmentIn(BaseModel):
    teacher_id: str
    student_id: str


class FeedbackIn(BaseModel):
    content: str
    session_id: str | None = None


@app.post("/api/v1/admin/teacher-assignments", status_code=201)
def create_teacher_assignment(body: TeacherAssignmentIn, db: DbSession = Depends(get_db),
                              user: User = Depends(require_role("admin"))):
    from .models import TeacherAssignment
    teacher = db.get(User, body.teacher_id)
    student = db.get(User, body.student_id)
    if teacher is None or teacher.role != "teacher":
        raise HTTPException(400, "teacher_id must be an existing teacher")
    if student is None or student.role != "student":
        raise HTTPException(400, "student_id must be an existing student")
    existing = db.query(TeacherAssignment).filter(
        TeacherAssignment.teacher_id == teacher.id,
        TeacherAssignment.student_id == student.id).first()
    if existing is None:
        db.add(TeacherAssignment(teacher_id=teacher.id, student_id=student.id))
        db.commit()
    return {"teacher_id": teacher.id, "student_id": student.id}


@app.get("/api/v1/admin/teacher-assignments")
def list_teacher_assignments(db: DbSession = Depends(get_db),
                             user: User = Depends(require_role("admin"))):
    from .models import TeacherAssignment
    return [{"teacher_id": a.teacher_id, "student_id": a.student_id}
            for a in db.query(TeacherAssignment).all()]


def _student_summary(db: DbSession, student: User) -> dict:
    from .models import GapProfile, ProgressSnapshot
    snap = db.query(ProgressSnapshot).filter(
        ProgressSnapshot.student_id == student.id).order_by(
        ProgressSnapshot.sequence_no.desc()).first()
    weak_count = needs_count = 0
    if snap is not None:
        gaps = db.query(GapProfile).filter(GapProfile.session_id == snap.session_id).all()
        weak_count = sum(1 for g in gaps if g.status == "weak")
        needs_count = sum(1 for g in gaps if g.status == "needs_practice")
    sessions = db.query(AssessmentSession).filter(
        AssessmentSession.student_id == student.id).count()
    return {
        "id": student.id, "name": student.name, "email": student.email,
        "academic_level": student.academic_level, "institution": student.institution,
        "sessions_count": sessions,
        "latest_score": float(snap.overall_score) if snap and snap.overall_score is not None else None,
        "latest_anxiety_level": snap.anxiety_level if snap else None,
        "weak_concepts": weak_count, "needs_practice_concepts": needs_count,
    }


@app.get("/api/v1/teacher/students")
def teacher_students(search: str | None = None, level: str | None = None,
                     db: DbSession = Depends(get_db),
                     user: User = Depends(require_role("teacher", "admin"))):
    from .models import TeacherAssignment
    if user.role == "admin":
        students = db.query(User).filter(User.role == "student").all()
    else:
        ids = [a.student_id for a in db.query(TeacherAssignment).filter(
            TeacherAssignment.teacher_id == user.id).all()]
        students = db.query(User).filter(User.id.in_(ids)).all() if ids else []
    out = []
    for s in students:
        if search and search.lower() not in s.name.lower() and search.lower() not in s.email.lower():
            continue
        if level and (s.academic_level or "") != level:
            continue
        out.append(_student_summary(db, s))
    return {"students": out, "educational_only": True, "note": EDUCATIONAL_NOTE}


@app.get("/api/v1/teacher/students/{student_id}")
def teacher_student_detail(student_id: str, db: DbSession = Depends(get_db),
                           user: User = Depends(require_role("teacher", "admin"))):
    from .models import Feedback, ProgressSnapshot
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(404, "Student not found")
    if user.role == "teacher" and not _teacher_assigned(db, user.id, student.id):
        raise HTTPException(403, "This student is not assigned to you")
    sessions = db.query(AssessmentSession).filter(
        AssessmentSession.student_id == student.id).order_by(
        AssessmentSession.started_at.desc()).all()
    latest_completed = next((s for s in sessions if s.status == "completed"), None)
    result = gaps = recs = None
    if latest_completed is not None:
        try:
            result = get_result(latest_completed.id, db=db, user=user)
        except HTTPException:
            result = None
        try:
            gaps = get_gaps(latest_completed.id, db=db, user=user)
        except HTTPException:
            gaps = None
        try:
            recs = get_recommendations(latest_completed.id, db=db, user=user)
        except HTTPException:
            recs = None
    snaps = db.query(ProgressSnapshot).filter(
        ProgressSnapshot.student_id == student.id).order_by(
        ProgressSnapshot.sequence_no).all()
    session_ids = [s.id for s in sessions]
    feedback = []
    if session_ids:
        for f in db.query(Feedback).filter(Feedback.session_id.in_(session_ids)).order_by(
                Feedback.created_at.desc()).all():
            feedback.append({"id": f.id, "author_role": f.author_role,
                             "feedback_type": f.feedback_type, "content": f.content,
                             "session_id": f.session_id,
                             "created_at": f.created_at.isoformat() if f.created_at else None})
    return {
        "student": _student_summary(db, student),
        "latest_result": result, "latest_gaps": gaps, "latest_recommendations": recs,
        "progress": [{"sequence_no": s.sequence_no,
                      "overall_score": float(s.overall_score) if s.overall_score is not None else None,
                      "anxiety_level": s.anxiety_level} for s in snaps],
        "feedback": feedback,
        "educational_only": True, "note": EDUCATIONAL_NOTE,
    }


@app.post("/api/v1/teacher/students/{student_id}/feedback", status_code=201)
def teacher_feedback(student_id: str, body: FeedbackIn, db: DbSession = Depends(get_db),
                     user: User = Depends(require_role("teacher", "admin"))):
    from .models import Feedback
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(404, "Student not found")
    if user.role == "teacher" and not _teacher_assigned(db, user.id, student.id):
        raise HTTPException(403, "This student is not assigned to you")
    session_id = body.session_id
    if session_id is not None:
        sess = db.get(AssessmentSession, session_id)
        if sess is None or sess.student_id != student.id:
            raise HTTPException(400, "session_id must belong to this student")
    else:
        latest = db.query(AssessmentSession).filter(
            AssessmentSession.student_id == student.id,
            AssessmentSession.status == "completed").order_by(
            AssessmentSession.started_at.desc()).first()
        session_id = latest.id if latest else None
    fb = Feedback(session_id=session_id, author_id=user.id, author_role="teacher",
                  feedback_type="review", content=body.content)
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "student_id": student.id, "session_id": fb.session_id,
            "feedback_type": fb.feedback_type, "content": fb.content}
