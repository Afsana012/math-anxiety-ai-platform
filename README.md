# Math Anxiety & Deficiency Platform

React + TypeScript (`frontend/`), Django REST (`backend/`), PostgreSQL ba SQLite.

PostgreSQL chalu korte: `docker compose up -d`, tarpor `backend/.env`-e POSTGRES_* line-gulo uncomment koro.

## Backend

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    python manage.py makemigrations
    python manage.py migrate
    python manage.py seed_demo      # optional demo data
    python manage.py createsuperuser
    python manage.py test
    python manage.py runserver

Question, topic, resource add korte: http://127.0.0.1:8000/admin/

## Frontend (alada terminal-e)

    cd frontend
    npm install
    npm run dev

## Ekhono baki

Working-memory task, timed/untimed comparison, keystroke/pause signal, webcam EAR,
qualitative feedback, recommendation logic, progress chart, teacher dashboard,
report generation, ML model, login rate limit.
