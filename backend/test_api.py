"""Smoke test for scaffold endpoints. Run: .venv/bin/python test_api.py"""
import os

os.path.exists("dev.db") and os.remove("dev.db")

from fastapi.testclient import TestClient

from app.main import CORS_ORIGINS, app
from app.database import SessionLocal
from app.models import (
    AssessmentSession,
    BehaviouralIndicators,
    DataDeletionRequest,
    Feedback,
    GapProfile,
    ProgressSnapshot,
    QuestionnaireResponse,
    Recommendation,
    Response,
    ScreeningResult,
    TeacherAssignment,
    WorkingMemoryResult,
)
from create_admin import create_admin

client = TestClient(app)
failures = []


def check(name, cond, extra=""):
    print(("PASS" if cond else "FAIL"), name, extra)
    if not cond:
        failures.append(name)


r = client.get("/health")
check("health", r.status_code == 200 and r.json()["status"] == "ok")

allowed_origin = CORS_ORIGINS[0]
r = client.options("/api/v1/auth/login", headers={
    "Origin": allowed_origin,
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "content-type",
})
check("CORS allows configured origin and method",
      r.status_code == 200
      and r.headers.get("access-control-allow-origin") == allowed_origin
      and "POST" in r.headers.get("access-control-allow-methods", "")
      and "*" not in r.headers.get("access-control-allow-methods", "")
      and "*" not in r.headers.get("access-control-allow-headers", "")
      and "access-control-allow-credentials" not in r.headers)
r = client.options("/api/v1/auth/login", headers={
    "Origin": "https://untrusted.invalid",
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "content-type",
})
check("CORS rejects unconfigured origin",
      "access-control-allow-origin" not in r.headers)

admin_email = create_admin("Test Admin", "admin@test.local", "admin-password-123")
check("bootstrap admin", admin_email == "admin@test.local")
r = client.post("/api/v1/auth/register", json={
    "name": "Attacker", "email": "attacker@test.local", "password": "secret123", "role": "admin"})
check("public admin registration rejected", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/auth/register", json={
    "name": "Test Student", "email": "student@test.local", "password": "secret123",
    "role": "student", "academic_level": "Class 9"})
check("register student", r.status_code == 201, str(r.status_code))
primary_student_id = r.json()["id"]

r = client.post("/api/v1/auth/register", json={
    "name": "Dup", "email": "student@test.local", "password": "secret123"})
check("duplicate email rejected", r.status_code == 400, str(r.status_code))

r = client.post("/api/v1/auth/login", json={"email": "student@test.local", "password": "wrong"})
check("wrong password rejected", r.status_code == 401, str(r.status_code))

r = client.post("/api/v1/auth/login", json={"email": "student@test.local", "password": "secret123"})
check("student login", r.status_code == 200, str(r.status_code))
stoken = r.json()["access_token"]

r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {stoken}"})
check("student /me", r.status_code == 200 and r.json()["academic_level"] == "Class 9")

r = client.patch("/api/v1/users/me", headers={"Authorization": f"Bearer {stoken}"},
                 json={"institution": "Test School"})
check("student updates own profile", r.status_code == 200 and r.json()["institution"] == "Test School")
r = client.patch("/api/v1/users/me", headers={"Authorization": f"Bearer {stoken}"},
                 json={"institution": None})
check("student clears optional institution", r.status_code == 200 and r.json()["institution"] is None)
r = client.patch("/api/v1/users/me", json={"name": "Unauthorized"})
check("profile update requires authentication", r.status_code == 401, str(r.status_code))

r = client.get("/api/v1/users/me")
check("no token rejected", r.status_code == 401, str(r.status_code))

r = client.post("/api/v1/admin/topics", headers={"Authorization": f"Bearer {stoken}"},
                json={"name": "Algebra (Class 9-10)"})
check("student cannot create topic (403)", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/auth/login", json={
    "email": "admin@test.local", "password": "admin-password-123"})
atoken = r.json()["access_token"]
r = client.post("/api/v1/admin/topics", headers={"Authorization": f"Bearer {atoken}"},
                json={"name": "Algebra (Class 9-10)"})
check("admin creates topic", r.status_code == 201, str(r.status_code))
tid = r.json()["id"]

r = client.post("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {atoken}"},
                json={"topic_id": tid, "name": "Quadratic Equations"})
check("admin creates concept", r.status_code == 201, str(r.status_code))
cid = r.json()["id"]

r = client.post("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {atoken}"},
                json={"topic_id": tid, "name": "Linear Equations in One Variable"})
pre_id = r.json()["id"]
r = client.post(f"/api/v1/admin/concepts/{cid}/prerequisites?prerequisite_concept_id={pre_id}",
                headers={"Authorization": f"Bearer {atoken}"})
check("admin sets prerequisite", r.status_code == 201, str(r.status_code))

r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {stoken}"},
                json={"question_text": "x?", "class_level": 9, "correct_answer": "1"})
check("student cannot create question (403)", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                json={"question_text": "If x^2 = 49, x = ?", "class_level": 9, "question_type": "mcq",
                      "options": ["5", "6", "7", "8"], "correct_answer": "7",
                      "difficulty": "easy", "concept_ids": [cid]})
check("admin creates question", r.status_code == 201, str(r.status_code))
qid = r.json()["id"]

r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                json={"question_text": "bad level", "class_level": 7, "correct_answer": "1"})
check("class_level below 8 rejected", r.status_code == 422, str(r.status_code))

r = client.get("/api/v1/admin/questions?class_level=9", headers={"Authorization": f"Bearer {atoken}"})
check("list questions by class", r.status_code == 200 and len(r.json()) == 1 and r.json()[0]["id"] == qid)

r = client.post("/api/v1/admin/questionnaire-items", headers={"Authorization": f"Bearer {atoken}"},
                json={"item_text": "I feel nervous in math class.", "sort_order": 1})
check("admin creates questionnaire item", r.status_code == 201, str(r.status_code))

r = client.get("/api/v1/questionnaire-items", headers={"Authorization": f"Bearer {stoken}"})
check("student lists questionnaire items", r.status_code == 200 and len(r.json()) == 1)

r = client.post("/api/v1/admin/resources", headers={"Authorization": f"Bearer {atoken}"},
                json={"title": "Quadratic Equations - video lesson", "resource_type": "video",
                      "url": "https://example.org/video", "cost_type": "free", "concept_ids": [cid]})
check("admin creates resource", r.status_code == 201, str(r.status_code))

r = client.get(f"/api/v1/resources?concept_id={cid}", headers={"Authorization": f"Bearer {stoken}"})
check("student lists resources by concept", r.status_code == 200 and len(r.json()) == 1
      and r.json()[0]["cost_type"] == "free")

r = client.post("/api/v1/admin/courses", headers={"Authorization": f"Bearer {atoken}"},
                json={"course_code": "MATH 1101", "title": "Calculus I", "university": "UIU"})
check("admin creates course", r.status_code == 201, str(r.status_code))
course_id = r.json()["id"]

r = client.post(f"/api/v1/admin/courses/{course_id}/concept-mappings",
                headers={"Authorization": f"Bearer {atoken}"},
                json={"concept_id": cid, "is_foundational": True})
check("admin maps course to concept", r.status_code == 201, str(r.status_code))

r = client.delete(f"/api/v1/admin/questions/{qid}", headers={"Authorization": f"Bearer {atoken}"})
check("admin deactivates question", r.status_code == 200 and r.json()["is_active"] is False)

# ---------- assessment engine ----------
r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                json={"question_text": "25% of 200 = ?", "class_level": 9, "question_type": "fluency",
                      "correct_answer": "50", "difficulty": "easy", "concept_ids": [cid]})
check("admin creates fluency question", r.status_code == 201, str(r.status_code))
fqid = r.json()["id"]

# reactivate the first question (it was deactivated above) by creating a fresh one
r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                json={"question_text": "If x^2 = 49, x = ?", "class_level": 9, "question_type": "mcq",
                      "options": ["5", "6", "7", "8"], "correct_answer": "7",
                      "difficulty": "easy", "concept_ids": [cid]})
qid2 = r.json()["id"]

r = client.post("/api/v1/sessions", headers={"Authorization": f"Bearer {atoken}"}, json={"mode": "timed"})
check("admin cannot start a student session (403)", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/sessions", headers={"Authorization": f"Bearer {stoken}"},
                json={"mode": "timed", "webcam_consent": False})
check("student starts session", r.status_code == 201, str(r.status_code))
sid = r.json()["id"]

r = client.get("/api/v1/questionnaire-items", headers={"Authorization": f"Bearer {stoken}"})
item_id = r.json()[0]["id"]
r = client.post(f"/api/v1/sessions/{sid}/questionnaire-responses",
                headers={"Authorization": f"Bearer {stoken}"}, json={"answers": []})
check("incomplete questionnaire rejected", r.status_code == 400, str(r.status_code))
r = client.post(f"/api/v1/sessions/{sid}/questionnaire-responses",
                headers={"Authorization": f"Bearer {stoken}"},
                json={"answers": [{"item_id": item_id, "likert_value": 4}]})
check("questionnaire submitted", r.status_code == 200 and r.json()["answers_saved"] == 1)

r = client.get(f"/api/v1/sessions/{sid}/test", headers={"Authorization": f"Bearer {stoken}"})
qs = r.json()["questions"]
check("test returns class-9 questions without answers",
      r.status_code == 200 and len(qs) == 2 and all("correct_answer" not in q for q in qs)
      and all(q["time_limit_sec"] == 90 for q in qs), str(len(qs)))

r = client.post(f"/api/v1/sessions/{sid}/responses", headers={"Authorization": f"Bearer {stoken}"},
                json={"responses": [
                    {"question_id": qid2, "given_answer": "7", "response_time_ms": 5200,
                     "answer_changes": 1, "deletions": 0, "pause_ms": 300},
                    {"question_id": fqid, "given_answer": "40", "response_time_ms": 9100,
                     "answer_changes": 0, "deletions": 2, "pause_ms": 800},
                ]})
check("responses submitted with timing", r.status_code == 200 and r.json()["responses_saved"] == 2)

r = client.post(f"/api/v1/sessions/{sid}/working-memory", headers={"Authorization": f"Bearer {stoken}"},
                json={"max_span": 6, "correct_trials": 8, "total_trials": 10, "score": 80.0})
check("working memory saved separately", r.status_code == 200 and r.json()["stored_separately"] is True)

r = client.get(f"/api/v1/sessions/{sid}", headers={"Authorization": f"Bearer {stoken}"})
check("session summary counts", r.status_code == 200 and r.json()["test_responses"] == 2
      and r.json()["questionnaire_answers"] == 1 and r.json()["has_working_memory"] is True)

# another student cannot touch this session
r = client.post("/api/v1/auth/register", json={
    "name": "Other", "email": "other@test.local", "password": "secret123", "role": "student"})
r = client.post("/api/v1/auth/login", json={"email": "other@test.local", "password": "secret123"})
otoken = r.json()["access_token"]
r = client.get(f"/api/v1/sessions/{sid}", headers={"Authorization": f"Bearer {otoken}"})
check("other student blocked from session (403)", r.status_code == 403, str(r.status_code))

r = client.post(f"/api/v1/sessions/{sid}/complete", headers={"Authorization": f"Bearer {stoken}"})
check("session completed", r.status_code == 200 and r.json()["status"] == "completed")

r = client.get("/api/v1/users/me/history", headers={"Authorization": f"Bearer {stoken}"})
check("history lists the session", r.status_code == 200 and len(r.json()) == 1
      and r.json()[0]["status"] == "completed")

# ---------- analysis: scoring, gaps, screening ----------
r = client.post("/api/v1/admin/topics", headers={"Authorization": f"Bearer {atoken}"},
                json={"name": "Geometry (Class 9-10)"})
gtid = r.json()["id"]
r = client.post("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {atoken}"},
                json={"topic_id": gtid, "name": "Circles"})
gap_cid = r.json()["id"]
r = client.post("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {atoken}"},
                json={"topic_id": gtid, "name": "Thin Concept"})
thin_cid = r.json()["id"]

gap_qids = []
for i in range(5):
    r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                    json={"question_text": f"Circle question {i+1}: answer 10", "class_level": 9,
                          "question_type": "numeric", "correct_answer": "10",
                          "difficulty": "medium", "concept_ids": [gap_cid]})
    gap_qids.append(r.json()["id"])
thin_qids = []
for i in range(2):
    r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                    json={"question_text": f"Thin question {i+1}: answer 3", "class_level": 9,
                          "question_type": "numeric", "correct_answer": "3",
                          "difficulty": "easy", "concept_ids": [thin_cid]})
    thin_qids.append(r.json()["id"])

r = client.post("/api/v1/admin/resources", headers={"Authorization": f"Bearer {atoken}"},
                json={"title": "Circles - practice exercises", "resource_type": "practice",
                      "url": "https://example.org/circles", "cost_type": "free", "concept_ids": [gap_cid]})
check("resource for Circles created", r.status_code == 201, str(r.status_code))

r = client.post("/api/v1/sessions", headers={"Authorization": f"Bearer {stoken}"}, json={"mode": "timed"})
sid2 = r.json()["id"]
r = client.get(f"/api/v1/sessions/{sid2}/result", headers={"Authorization": f"Bearer {stoken}"})
check("result before completion is 404", r.status_code == 404, str(r.status_code))

r = client.post(f"/api/v1/sessions/{sid2}/questionnaire-responses",
                headers={"Authorization": f"Bearer {stoken}"},
                json={"answers": [{"item_id": item_id, "likert_value": 5}]})
check("questionnaire (max anxiety) submitted", r.status_code == 200)

responses = [{"question_id": gap_qids[0], "given_answer": "10", "response_time_ms": 4000,
              "answer_changes": 0, "deletions": 0, "pause_ms": 0}]
for qid in gap_qids[1:]:
    responses.append({"question_id": qid, "given_answer": "9", "response_time_ms": 6000,
                      "answer_changes": 0, "deletions": 0, "pause_ms": 0})
for qid in thin_qids:
    responses.append({"question_id": qid, "given_answer": "3", "response_time_ms": 3000,
                      "answer_changes": 0, "deletions": 0, "pause_ms": 0})
r = client.post(f"/api/v1/sessions/{sid2}/responses", headers={"Authorization": f"Bearer {stoken}"},
                json={"responses": responses})
check("analysis session responses saved", r.status_code == 200 and r.json()["responses_saved"] == 7)

r = client.post(f"/api/v1/sessions/{sid2}/working-memory", headers={"Authorization": f"Bearer {stoken}"},
                json={"max_span": 4, "correct_trials": 4, "total_trials": 10, "score": 40.0})
check("analysis session WM saved", r.status_code == 200)

r = client.post(f"/api/v1/sessions/{sid2}/complete", headers={"Authorization": f"Bearer {stoken}"})
check("complete triggers analysis", r.status_code == 200 and r.json()["analysis_done"] is True)

r = client.get(f"/api/v1/sessions/{sid2}/gaps", headers={"Authorization": f"Bearer {stoken}"})
gaps = r.json()["gaps"]
insufficient = r.json()["insufficient_evidence"]
check("gap: Circles weak at 20% with 5 evidence",
      len([g for g in gaps if g["concept_name"] == "Circles"]) == 1
      and [g for g in gaps if g["concept_name"] == "Circles"][0]["status"] == "weak"
      and [g for g in gaps if g["concept_name"] == "Circles"][0]["score_percent"] == 20.0
      and [g for g in gaps if g["concept_name"] == "Circles"][0]["evidence_count"] == 5,
      str(gaps))
check("thin concept is insufficient evidence, not judged",
      any(i["concept_name"] == "Thin Concept" and i["evidence_count"] == 2 for i in insufficient)
      and not any(g["concept_name"] == "Thin Concept" for g in gaps), str(insufficient))

r = client.get(f"/api/v1/sessions/{sid2}/result", headers={"Authorization": f"Bearer {stoken}"})
res = r.json()
check("result scores", r.status_code == 200 and res["scores"]["questionnaire"] == 100.0
      and res["scores"]["diagnostic"] == 42.86 and res["scores"]["fluency"] is None, str(res["scores"]))
check("working memory separate in result",
      res["working_memory"]["score"] == 40.0 and res["working_memory"]["max_span"] == 4)
check("screening high, rule_v1, educational only",
      res["screening"]["level"] == "high" and res["screening"]["method"] == "rule_v1"
      and res["screening"]["educational_only"] is True, str(res["screening"]))

# ---------- recommendations, progress, report ----------
r = client.get(f"/api/v1/sessions/{sid2}/recommendations", headers={"Authorization": f"Bearer {stoken}"})
recs = r.json()["recommendations"]
circle_recs = [x for x in recs if x["concept_name"] == "Circles" and x["resource"] is not None]
check("recommendation for weak Circles with free resource",
      len(circle_recs) == 1 and circle_recs[0]["resource"]["cost_type"] == "free"
      and "Needs extra practice on Circles" in circle_recs[0]["reason"]
      and circle_recs[0]["priority"] == 1, str(recs))
check("anxiety support recommendation present",
      any("untimed" in x["reason"] for x in recs), str([x["reason"][:40] for x in recs]))

rec_id = circle_recs[0]["id"]
r = client.patch(f"/api/v1/recommendations/{rec_id}", headers={"Authorization": f"Bearer {stoken}"},
                 json={"status": "completed"})
check("student marks recommendation completed", r.status_code == 200 and r.json()["status"] == "completed")
r = client.patch(f"/api/v1/recommendations/{rec_id}", headers={"Authorization": f"Bearer {otoken}"},
                 json={"status": "completed"})
check("other student cannot update recommendation (403)", r.status_code == 403, str(r.status_code))

r = client.get("/api/v1/students/me/progress", headers={"Authorization": f"Bearer {stoken}"})
prog = r.json()
check("progress has 2 snapshots with comparison",
      len(prog["snapshots"]) == 2 and prog["comparison"] is not None
      and prog["comparison"]["latest_anxiety_level"] == "high", str(prog))

r = client.get(f"/api/v1/sessions/{sid2}/report", headers={"Authorization": f"Bearer {stoken}"})
rep = r.json()
check("report combines result+gaps+recommendations with limitations",
      r.status_code == 200 and "not a clinical" in rep["educational_purpose"]
      and rep["result"]["screening"]["level"] == "high"
      and len(rep["knowledge_gaps"]["gaps"]) >= 1
      and len(rep["recommendations"]["recommendations"]) >= 2
      and "not yet been validated" in rep["limitations"], str(rep.keys()))

# ---------- teacher dashboard (step 3) ----------
r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {stoken}"})
student_id = r.json()["id"]

r = client.post("/api/v1/auth/register", json={
    "name": "Test Teacher", "email": "teacher@test.local", "password": "secret123", "role": "teacher"})
check("register teacher", r.status_code == 201, str(r.status_code))
teacher_id = r.json()["id"]
r = client.post("/api/v1/auth/login", json={"email": "teacher@test.local", "password": "secret123"})
ttoken = r.json()["access_token"]
r = client.patch("/api/v1/users/me", headers={"Authorization": f"Bearer {ttoken}"},
                 json={"academic_level": "Class 9"})
check("teacher cannot edit student academic level", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/auth/register", json={
    "name": "Other Teacher", "email": "teacher2@test.local", "password": "secret123", "role": "teacher"})
r = client.post("/api/v1/auth/login", json={"email": "teacher2@test.local", "password": "secret123"})
t2token = r.json()["access_token"]

r = client.get("/api/v1/teacher/students", headers={"Authorization": f"Bearer {stoken}"})
check("student cannot use teacher endpoints (403)", r.status_code == 403, str(r.status_code))

r = client.get("/api/v1/teacher/students", headers={"Authorization": f"Bearer {ttoken}"})
check("unassigned teacher sees no students", r.status_code == 200 and r.json()["students"] == [], str(r.json()))

r = client.post("/api/v1/admin/teacher-assignments", headers={"Authorization": f"Bearer {ttoken}"},
                json={"teacher_id": teacher_id, "student_id": student_id})
check("teacher cannot assign (403)", r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/admin/teacher-assignments", headers={"Authorization": f"Bearer {atoken}"},
                json={"teacher_id": teacher_id, "student_id": student_id})
check("admin assigns student to teacher", r.status_code == 201, str(r.status_code))

r = client.get("/api/v1/teacher/students", headers={"Authorization": f"Bearer {ttoken}"})
students = r.json()["students"]
check("teacher lists assigned student with latest summary",
      len(students) == 1 and students[0]["id"] == student_id
      and students[0]["latest_anxiety_level"] == "high"
      and students[0]["weak_concepts"] >= 1, str(students))

r = client.get(f"/api/v1/teacher/students/{student_id}", headers={"Authorization": f"Bearer {t2token}"})
check("unassigned teacher blocked from student detail (403)", r.status_code == 403, str(r.status_code))

r = client.get(f"/api/v1/sessions/{sid2}/result", headers={"Authorization": f"Bearer {t2token}"})
check("unassigned teacher blocked from session result (403)", r.status_code == 403, str(r.status_code))

r = client.get(f"/api/v1/sessions/{sid2}/result", headers={"Authorization": f"Bearer {ttoken}"})
check("assigned teacher can read session result", r.status_code == 200
      and r.json()["screening"]["level"] == "high", str(r.status_code))

r = client.get(f"/api/v1/teacher/students/{student_id}", headers={"Authorization": f"Bearer {ttoken}"})
detail = r.json()
check("teacher detail has gaps, recommendations, progress",
      r.status_code == 200
      and any(g["concept_name"] == "Circles" and g["status"] == "weak"
              for g in detail["latest_gaps"]["gaps"])
      and len(detail["latest_recommendations"]["recommendations"]) >= 1
      and len(detail["progress"]) == 2, str(detail.keys()))

r = client.post(f"/api/v1/teacher/students/{student_id}/feedback",
                headers={"Authorization": f"Bearer {t2token}"},
                json={"content": "Should not be allowed"})
check("unassigned teacher cannot give feedback (403)", r.status_code == 403, str(r.status_code))

r = client.post(f"/api/v1/teacher/students/{student_id}/feedback",
                headers={"Authorization": f"Bearer {ttoken}"},
                json={"content": "Circles recommendation looks right; start with untimed practice."})
check("teacher posts review feedback", r.status_code == 201
      and r.json()["feedback_type"] == "review", str(r.status_code))

r = client.get(f"/api/v1/teacher/students/{student_id}", headers={"Authorization": f"Bearer {ttoken}"})
check("feedback appears in student detail",
      any(f["content"].startswith("Circles recommendation") for f in r.json()["feedback"]),
      str(r.json()["feedback"]))

# ---------- admin panel support (step 4) ----------
r = client.get("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {atoken}"})
check("admin lists concepts", r.status_code == 200 and len(r.json()) >= 2, str(r.status_code))
r = client.get("/api/v1/admin/concepts", headers={"Authorization": f"Bearer {stoken}"})
check("student cannot list admin concepts (403)", r.status_code == 403, str(r.status_code))
r = client.get("/api/v1/admin/users?role=teacher", headers={"Authorization": f"Bearer {atoken}"})
check("admin lists teachers for assignment UI",
      r.status_code == 200 and len(r.json()) == 2
      and all(u["role"] == "teacher" for u in r.json()), str(r.json()))
r = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {ttoken}"})
check("teacher cannot list admin users (403)", r.status_code == 403, str(r.status_code))

# ---------- prerequisite testing (step 5) ----------
pre_qids = []
for i in range(3):
    r = client.post("/api/v1/admin/questions", headers={"Authorization": f"Bearer {atoken}"},
                    json={"question_text": f"Linear equation {i+1}: answer 5", "class_level": 8,
                          "question_type": "numeric", "correct_answer": "5",
                          "difficulty": "easy", "concept_ids": [pre_id]})
    pre_qids.append(r.json()["id"])

r = client.post("/api/v1/sessions", headers={"Authorization": f"Bearer {stoken}"},
                json={"mode": "untimed", "webcam_consent": False})
sid3 = r.json()["id"]
r = client.get("/api/v1/questionnaire-items", headers={"Authorization": f"Bearer {stoken}"})
answers = [{"item_id": i["id"], "likert_value": 3} for i in r.json()]
r = client.post(f"/api/v1/sessions/{sid3}/questionnaire-responses",
                headers={"Authorization": f"Bearer {stoken}"}, json={"answers": answers})
check("prereq session questionnaire submitted", r.status_code == 200, str(r.status_code))

r = client.get(f"/api/v1/sessions/{sid3}/test", headers={"Authorization": f"Bearer {stoken}"})
tdata = r.json()
pre_in_test = [q for q in tdata["questions"] if q.get("is_prerequisite")]
own_in_test = [q for q in tdata["questions"] if not q.get("is_prerequisite")]
check("test includes 3 prerequisite questions from Class 8, flagged",
      len(pre_in_test) == 3 and all(q["class_level"] == 8 for q in pre_in_test)
      and all(q["id"] in pre_qids for q in pre_in_test), str(len(pre_in_test)))
check("prerequisite concepts named in test response",
      any(c["concept_name"] == "Linear Equations in One Variable"
          for c in tdata["prerequisite_concepts"]), str(tdata["prerequisite_concepts"]))
check("own-level questions not flagged as prerequisite",
      len(own_in_test) >= 2 and all(q["class_level"] == 9 for q in own_in_test), str(len(own_in_test)))

responses = [{"question_id": qid, "given_answer": "99", "response_time_ms": 3000,
              "answer_changes": 0, "deletions": 0, "pause_ms": 0} for qid in pre_qids]
responses.append({"question_id": qid2, "given_answer": "7", "response_time_ms": 3000,
                  "answer_changes": 0, "deletions": 0, "pause_ms": 0})
responses.append({"question_id": fqid, "given_answer": "50", "response_time_ms": 2000,
                  "answer_changes": 0, "deletions": 0, "pause_ms": 0})
r = client.post(f"/api/v1/sessions/{sid3}/responses", headers={"Authorization": f"Bearer {stoken}"},
                json={"responses": responses})
check("prereq session responses saved", r.status_code == 200 and r.json()["responses_saved"] == 5)

r = client.post(f"/api/v1/sessions/{sid3}/complete", headers={"Authorization": f"Bearer {stoken}"})
check("prereq session completed", r.status_code == 200 and r.json()["analysis_done"] is True)

r = client.get(f"/api/v1/sessions/{sid3}/result", headers={"Authorization": f"Bearer {stoken}"})
res3 = r.json()
check("headline diagnostic/fluency count own level only (100/100, prereq excluded)",
      res3["scores"]["diagnostic"] == 100.0 and res3["scores"]["fluency"] == 100.0,
      str(res3["scores"]))

r = client.get(f"/api/v1/sessions/{sid3}/gaps", headers={"Authorization": f"Bearer {stoken}"})
gaps3 = r.json()["gaps"]
check("prerequisite concept judged weak from its own evidence (0%, 3 questions)",
      any(g["concept_name"] == "Linear Equations in One Variable" and g["status"] == "weak"
          and g["score_percent"] == 0.0 and g["evidence_count"] == 3 for g in gaps3), str(gaps3))
check("own concept with 1 answer stays insufficient, not judged",
      not any(g["concept_name"] == "Quadratic Equations" for g in gaps3)
      and any(i["concept_name"] == "Quadratic Equations" for i in r.json()["insufficient_evidence"]),
      str(r.json()["insufficient_evidence"]))

# ---------- student data deletion request and verified fulfillment ----------
r = client.post("/api/v1/users/me/deletion-request",
                headers={"Authorization": f"Bearer {ttoken}"})
check("teacher cannot submit student deletion request (403)",
      r.status_code == 403, str(r.status_code))

r = client.post("/api/v1/users/me/deletion-request",
                headers={"Authorization": f"Bearer {otoken}"})
check("second student requests deletion", r.status_code == 201, str(r.status_code))
r = client.post("/api/v1/users/me/deletion-request/cancel",
                headers={"Authorization": f"Bearer {otoken}"})
check("student cancels pending deletion request", r.status_code == 200 and r.json()["cancelled"])

r = client.post("/api/v1/users/me/deletion-request",
                headers={"Authorization": f"Bearer {stoken}"})
deletion_request_id = r.json().get("id")
check("student submits data deletion request",
      r.status_code == 201 and r.json()["status"] == "pending", str(r.status_code))
r = client.get("/api/v1/users/me/deletion-request",
               headers={"Authorization": f"Bearer {stoken}"})
check("student can view pending deletion request",
      r.status_code == 200 and r.json()["request"]["id"] == deletion_request_id)
r = client.post("/api/v1/users/me/deletion-request",
                headers={"Authorization": f"Bearer {stoken}"})
check("duplicate pending deletion request rejected",
      r.status_code == 409, str(r.status_code))
r = client.get("/api/v1/admin/data-deletion-requests",
               headers={"Authorization": f"Bearer {atoken}"})
check("admin lists pending deletion request",
      r.status_code == 200 and any(x["id"] == deletion_request_id for x in r.json()))
r = client.get("/api/v1/admin/data-deletion-requests",
               headers={"Authorization": f"Bearer {ttoken}"})
check("teacher cannot view deletion requests (403)",
      r.status_code == 403, str(r.status_code))
r = client.post(f"/api/v1/admin/data-deletion-requests/{deletion_request_id}/fulfill",
                headers={"Authorization": f"Bearer {ttoken}"},
                json={"confirmation": "DELETE", "approval_verified": True})
check("teacher cannot fulfill deletion request (403)",
      r.status_code == 403, str(r.status_code))
r = client.post(f"/api/v1/admin/data-deletion-requests/{deletion_request_id}/fulfill",
                headers={"Authorization": f"Bearer {atoken}"},
                json={"confirmation": "DELETE", "approval_verified": False})
check("deletion requires explicit approval verification",
      r.status_code == 400, str(r.status_code))
r = client.post(f"/api/v1/admin/data-deletion-requests/{deletion_request_id}/fulfill",
                headers={"Authorization": f"Bearer {atoken}"},
                json={"confirmation": "DELETE", "approval_verified": True})
check("admin fulfills verified deletion request",
      r.status_code == 200 and r.json()["completed"], str(r.status_code))
r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {stoken}"})
check("deleted student token no longer authenticates", r.status_code == 401, str(r.status_code))
r = client.get(f"/api/v1/sessions/{sid3}", headers={"Authorization": f"Bearer {atoken}"})
check("deleted student's assessment session is removed", r.status_code == 404, str(r.status_code))
r = client.get("/api/v1/admin/users?role=student", headers={"Authorization": f"Bearer {atoken}"})
check("deleted student no longer appears in user list",
      r.status_code == 200 and all(s["id"] != primary_student_id for s in r.json()))
r = client.get("/api/v1/admin/teacher-assignments", headers={"Authorization": f"Bearer {atoken}"})
check("deleted student's teacher assignment is removed",
      r.status_code == 200 and all(a["student_id"] != primary_student_id for a in r.json()))

deleted_session_ids = [sid, sid2, sid3]
with SessionLocal() as db:
    remaining_student_data = sum([
        db.query(AssessmentSession).filter(
            AssessmentSession.student_id == primary_student_id).count(),
        db.query(Response).filter(Response.session_id.in_(deleted_session_ids)).count(),
        db.query(QuestionnaireResponse).filter(
            QuestionnaireResponse.session_id.in_(deleted_session_ids)).count(),
        db.query(WorkingMemoryResult).filter(
            WorkingMemoryResult.session_id.in_(deleted_session_ids)).count(),
        db.query(ScreeningResult).filter(
            ScreeningResult.session_id.in_(deleted_session_ids)).count(),
        db.query(GapProfile).filter(GapProfile.session_id.in_(deleted_session_ids)).count(),
        db.query(BehaviouralIndicators).filter(
            BehaviouralIndicators.session_id.in_(deleted_session_ids)).count(),
        db.query(Recommendation).filter(
            Recommendation.student_id == primary_student_id).count(),
        db.query(ProgressSnapshot).filter(
            ProgressSnapshot.student_id == primary_student_id).count(),
        db.query(Feedback).filter(
            (Feedback.author_id == primary_student_id)
            | Feedback.session_id.in_(deleted_session_ids)).count(),
        db.query(TeacherAssignment).filter(
            TeacherAssignment.student_id == primary_student_id).count(),
    ])
    completed_request = db.query(DataDeletionRequest).filter(
        DataDeletionRequest.id == deletion_request_id,
        DataDeletionRequest.status == "completed",
        DataDeletionRequest.student_id.is_(None),
    ).first()
check("all linked student data removed and only de-identified completion record remains",
      remaining_student_data == 0 and completed_request is not None,
      f"remaining_rows={remaining_student_data}")

print("\nRESULT:", "ALL PASS" if not failures else f"FAILURES: {failures}")
raise SystemExit(1 if failures else 0)
