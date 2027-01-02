# Frontend — Next.js

## Run (dev)
```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```
Backend must be running on http://localhost:8000 (see ../backend/README.md).
Override with NEXT_PUBLIC_API_URL if needed.

## Pages so far
- `/` landing — how it works (Class 8–12, varsity readiness)
- `/register` — student registration with class selector (Class 8–12)
- `/login` — JWT login, token stored in localStorage
- `/dashboard` — profile + placeholder sections matching SRS dashboard spec
  (assessment status, screening, gap profile, recommendations, progress)

## Verify
```bash
npm run build
```
