# Backend — FastAPI

## Run (dev)
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py
.venv/bin/python create_admin.py
.venv/bin/uvicorn app.main:app --reload --port 8000
```
Docs: http://localhost:8000/docs — Health: http://localhost:8000/health

Dev database defaults to SQLite (`dev.db`). For PostgreSQL set `DATABASE_URL`
(see app/database.py); the app creates runtime tables from SQLAlchemy models.
`../database/schema.sql` is the report-derived reference schema, not a runtime
initializer.
In production, configure `APP_ENV=production`, PostgreSQL `DATABASE_URL`,
`SECRET_KEY` (at least 32 characters), and explicit `CORS_ORIGINS`.

## Test
```bash
.venv/bin/pip install httpx
.venv/bin/python test_api.py
```

## Implemented so far (Sprint 1 complete)
- POST /api/v1/auth/register (duplicate email rejected, PBKDF2 password hashing)
- Public registration supports students and teachers only; create admins with
  `create_admin.py` so an unauthenticated caller cannot grant themselves admin access.
- POST /api/v1/auth/login (JWT)
- GET /api/v1/users/me
- POST /api/v1/users/me/deletion-request — student requests administrator-verified permanent deletion
- POST /api/v1/users/me/deletion-request/cancel — cancel a pending request
- GET /api/v1/admin/data-deletion-requests — admin lists pending requests
- POST /api/v1/admin/data-deletion-requests/{id}/fulfill — admin verifies and deletes linked student data
- Admin (role-checked): topics, concepts, concept prerequisites, questions
  (class_level validated 8-12, concept mapping, deactivate), questionnaire
  items, learning resources (free/paid labelled, concept-linked), university
  courses + course-concept mappings
- GET /api/v1/questionnaire-items, GET /api/v1/resources?concept_id=

## Seed data
```bash
.venv/bin/python seed.py   # 12 topics, 27 concepts, 27 prerequisite links, 9 questionnaire items (idempotent)
```
Also loads the demo question bank `../data/seed_questions_demo.json`: 135 unique
sample questions (5 per concept, all 27 concepts), stored as 230 rows because
Class 9-10 questions are served at both levels 9 and 10, and Class 11-12 at
both 11 and 12 (the test endpoint filters by exact class_level). Verified
2026-12-07: a Class 10 demo student receives 45 questions and a Class 12
student 50, all concepts judged, screening produced. These are SAMPLE items
only — the team/supervisor must review and replace them with vetted questions
before research or real student use.

## Assessment engine (Sprint 2)
- POST /api/v1/sessions (student; mode timed/untimed/mixed; webcam_consent, default off)
- POST /api/v1/sessions/{id}/questionnaire-responses (all items required)
- GET  /api/v1/sessions/{id}/test (own class level only; correct answers never exposed; timed mode sets 90s/question)
- POST /api/v1/sessions/{id}/responses (server-side correctness; response_time_ms, answer_changes, deletions, pause_ms)
- POST /api/v1/sessions/{id}/working-memory (stored separately — separate construct)
- POST /api/v1/sessions/{id}/complete, GET /api/v1/sessions/{id}, GET /api/v1/users/me/history
- Ownership enforced: a student can only access their own sessions.
Frontend flow: /assessment (start -> questionnaire -> test with live timer -> digit-span -> done).

## Analysis v1 (Sprint 3) — docs: ../docs/ANALYSIS_V1.md
- Runs automatically on POST /api/v1/sessions/{id}/complete
- GET /api/v1/sessions/{id}/result — component scores, working memory (separate
  section), behavioural aggregates, screening {level, method=rule_v1,
  educational_only, uncertainty note listing missing components}
- GET /api/v1/sessions/{id}/gaps — concept statuses (min evidence = 3),
  prerequisites, plus insufficient_evidence list (never judged)

## Recommendations, progress, report (Sprint 4)
- Generated on completion from gap profiles: weak first, prerequisite-first
  notes, resources linked per concept (free/paid labelled), plus an
  anxiety-support suggestion (untimed practice) for moderate/high screening.
- GET /api/v1/sessions/{id}/recommendations; PATCH /api/v1/recommendations/{id}
- GET /api/v1/students/me/progress — snapshots + first-vs-latest comparison
- GET /api/v1/sessions/{id}/report — result + gaps + recommendations +
  educational purpose and limitations statements (REQ-86-93)
- Dashboard (frontend) renders screening, WM (separate), gap map,
  recommendations and progress from these endpoints.
