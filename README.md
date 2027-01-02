# Math Anxiety Platform

**An AI-Powered Platform to Diagnose and Overcome Math Anxiety and Deficiency for STEM Success**
Final Year Design Project — Team4Ever, Department of CSE, United International University (UIU).

For students of **Class 8, 9, 10, 11 and 12** (Bangladesh curriculum): take an anxiety
questionnaire and a diagnostic test, get a concept-level knowledge-gap map
(Strong / Moderate / Needs Practice / Weak), an educational math-anxiety screening
result, personalised recommendations, and progress tracking across reassessments —
so students build a strong foundation before university STEM courses.

> **Educational screening only.** This platform does not provide a clinical or
> psychological diagnosis. Screening v1 is rule-based (`rule_v1`); ML comes in
> Phase 2 only after real student data is collected and evaluated.

## The loop

**Test → Diagnose → Recommend → Re-test → Progress**

- **Test** — AMAS-style anxiety questionnaire, diagnostic + fluency questions
  (timed / untimed / mixed), prerequisite questions from earlier classes,
  digit-span working-memory task (stored and reported separately), response-time
  and behavioural logging. Webcam is consent-only and optional (Phase 3).
- **Diagnose** — gap detection per concept (a concept is judged only with at
  least 3 answered questions — never from a single wrong answer) and rule-based
  screening fusion (questionnaire 0.45, performance 0.20, fluency 0.10,
  timed/untimed gap 0.10, behavioural 0.10, working memory 0.05).
- **Recommend** — weak concepts first, prerequisite-first guidance, linked
  resources labelled free/paid, plus anxiety-support suggestions.
- **Re-test & Progress** — every completed session snapshots score + level;
  students and teachers see first-vs-latest comparison.

## Roles

| Role | Can do |
|---|---|
| Student | Take assessments, see own results/gaps/recommendations/report/progress |
| Teacher | See **assigned** students only, review results/gaps/recommendations, post review feedback (human oversight) |
| Admin | Manage topics, concepts, prerequisites, questions, questionnaire items, resources, university course mappings, teacher assignments |

Correct answers are never sent to the browser — the server scores responses.

## Run locally (development)

Backend (FastAPI, SQLite dev database):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt httpx
.venv/bin/python seed.py            # topics, concepts, questionnaire, demo question bank
.venv/bin/python create_admin.py    # securely bootstrap the first admin account
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Frontend (Next.js):

```bash
cd frontend
npm install
npm run dev                          # http://localhost:3000
```

API docs: http://localhost:8000/docs · Health: http://localhost:8000/health

### Try the demo flow

1. Create the admin account with `backend/create_admin.py`; admin registration
   is intentionally unavailable through the public registration endpoint.
2. Register a student in the website. Create a teacher account through
   `POST /api/v1/auth/register` with `"role": "teacher"`; the teacher can access
   assigned students only.
3. As admin, assign the student to the teacher (Admin → Assignments).
4. As the student (pick Class 8–12), start an assessment from the dashboard,
   complete questionnaire → test (includes prerequisite questions from earlier
   classes, labelled in the UI) → working memory → see results.
5. As the teacher, open **For Teachers** to review the student and add feedback.

## Test

```bash
cd backend
.venv/bin/python test_api.py         # full smoke suite (70+ checks, ends with ALL PASS)
cd ../frontend && npm run build      # production build must pass
```

Note: `test_api.py` recreates `dev.db`; run `seed.py` again afterwards to
restore the demo data.

## Deploy (Docker)

```bash
docker compose config --quiet        # checks that required .env values are set
docker compose up --build -d
docker compose exec backend python create_admin.py
docker compose exec backend python seed.py
docker compose ps
```

First copy `.env.example` to `.env`. Generate a fresh `SECRET_KEY` and
`POSTGRES_PASSWORD` locally (for example, run
`python -c "import secrets; print(secrets.token_hex(32))"` twice); put one
value in each variable. Set `CORS_ORIGINS` to the exact browser origin(s) and
`NEXT_PUBLIC_API_URL` to the API URL reachable by users' browsers. The latter
is embedded at frontend build time, so rebuild after changing it. Never commit
`.env`. The database is not published to the host; expose the web/API ports
only behind the deployment's firewall/reverse proxy and TLS.

This starts PostgreSQL, the API (port 8000) and the website (port 3000).
The backend creates runtime tables from its SQLAlchemy models;
`database/schema.sql` remains the report-derived reference schema and is not
loaded by Compose. PostgreSQL and API health checks gate dependent services.
The backend image includes the seed data and runs as a non-root user. Docker
Compose deployment must still be smoke-tested on the target host before any
pilot.

Existing PostgreSQL volumes are not migrated automatically. If a database was
initialized by an earlier deployment, back it up and prepare a reviewed schema
migration before upgrading; do not delete the volume to force initialization.

## Content status — read before research use

- The 9 questionnaire items are **AMAS-style paraphrases**, not validated AMAS items.
- `data/seed_questions_demo.json` is a **sample/demo bank** (135 questions,
  5 per concept) written to make the platform demonstrable.
- Structural coverage is checked for all Class 8–12 levels, but this does not
  validate curriculum alignment, wording, answers, difficulty, or psychometric
  properties.
- Both must be reviewed/replaced with validated items by the team and
  supervisor before any research data collection or use with real students.
- Obtain institutional/supervisor approval, participant consent, and an
  approved data-handling/retention procedure before collecting real student data.

## Project layout

```
backend/    FastAPI API (app/), seed.py, test_api.py
frontend/   Next.js website: /, role-specific login/register, /profile, /dashboard, /assessment, /teacher, /admin
database/   schema.sql (PostgreSQL DDL)
data/       seed topics/concepts, questionnaire, demo question bank
docs/       DEVELOPMENT_PLAN.md, DATABASE_SCHEMA.md, API_SPEC.md, ANALYSIS_V1.md,
             PHASE_1_5_VALIDATION.md, PILOT_OPERATIONS_CHECKLIST.md,
             PRIVACY_AND_DATA_GOVERNANCE.md, TARGET_HOST_SECURITY_BACKUP_RUNBOOK.md,
             PILOT_FINDINGS_REGISTER.md
```

See `docs/DEVELOPMENT_PLAN.md` for the sprint history and what remains
(Phase 2 ML after data collection; Phase 3 webcam EAR + reflection).
