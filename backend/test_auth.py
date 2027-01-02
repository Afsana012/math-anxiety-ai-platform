"""Part 1 (REQ-01..08) auth/profile tests. Run: .venv/bin/python test_auth.py
Uses a throwaway SQLite database, never dev.db."""
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/auth_test.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from create_admin import create_admin  # noqa: E402

client = TestClient(app)
failures = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name, "" if cond else extra)
    if not cond:
        failures.append(name)


def register(**over):
    body = {"name": "Test Student", "email": "s1@example.com", "password": "Str0ng-pass-1",
            "role": "student", "academic_level": "Class 9"} | over
    return client.post("/api/v1/auth/register", json=body)


def login(email, password="Str0ng-pass-1"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def auth(email):
    return {"Authorization": f"Bearer {login(email).json()['access_token']}"}


r = register()
check("student can register", r.status_code == 201, r.text)
check("password never returned", "password" not in r.text)
check("duplicate email rejected", register().status_code == 400)
check("duplicate email rejected in different case", register(email="S1@Example.com").status_code == 400)
check("login ignores email case and spaces", login("  S1@EXAMPLE.COM ").status_code == 200)
check("invalid email rejected", register(email="not-an-email").status_code == 422)
check("blank name rejected", register(email="b@example.com", name="   ").status_code == 422)
check("7-character password rejected", register(email="p@example.com", password="abc1234").status_code == 422)
check("invalid class rejected", register(email="c@example.com", academic_level="Class 99").status_code == 422)
check("public admin registration rejected", register(email="a@example.com", role="admin").status_code == 403)
check("wrong password rejected", login("s1@example.com", "wrong-password").status_code == 401)
check("unknown email rejected", login("nobody@example.com").status_code == 401)
check("profile needs a token", client.get("/api/v1/users/me").status_code == 401)
check("bad token rejected", client.get("/api/v1/users/me", headers={"Authorization": "Bearer x"}).status_code == 401)

h = auth("s1@example.com")
r = client.patch("/api/v1/users/me", json={"name": "New Name", "academic_level": "Class 10"}, headers=h)
check("profile update saved", r.status_code == 200 and client.get("/api/v1/users/me", headers=h).json()["name"] == "New Name")
r = client.patch("/api/v1/users/me", json={"role": "admin", "name": "Still Student"}, headers=h)
check("role cannot be changed", r.json()["role"] == "student")
check("student blocked from admin API", client.get("/api/v1/admin/users", headers=h).status_code == 403)
check("student blocked from teacher API", client.get("/api/v1/teacher/students", headers=h).status_code == 403)

register(email="t@example.com", role="teacher", academic_level=None)
check("teacher blocked from admin API", client.get("/api/v1/admin/users", headers=auth("t@example.com")).status_code == 403)

create_admin("Admin", "Admin@Example.com", "Str0ng-pass-1234")
check("admin can log in", login("admin@example.com", "Str0ng-pass-1234").status_code == 200)

register(email="victim@example.com")
codes = [login("victim@example.com", "bad-guess-000").status_code for _ in range(6)]
check("repeated wrong passwords get throttled", codes[-1] == 429, codes)
check("throttle does not affect other accounts", login("s1@example.com").status_code == 200)

print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAILED")
raise SystemExit(bool(failures))
