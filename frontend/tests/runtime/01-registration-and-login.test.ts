import { describe, expect, it } from "vitest";

const API_URL = process.env.RUNTIME_API_URL || "http://127.0.0.1:8000";

describe("runtime flow: student registration and login", () => {
  it("registers, logs in, and verifies the registered profile", async () => {
    const suffix = crypto.randomUUID();
    const email = `runtime-student-${suffix}@test.local`;
    const password = "RuntimePass123!";

    const registration = await fetch(`${API_URL}/api/v1/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: "Runtime Student",
        email,
        password,
        role: "student",
        academic_level: "Class 9",
      }),
    });
    expect(registration.status).toBe(201);

    const login = await fetch(`${API_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    expect(login.status).toBe(200);
    const { access_token: token } = await login.json();
    expect(token).toBeTruthy();

    const profile = await fetch(`${API_URL}/api/v1/users/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(profile.status).toBe(200);
    const body = await profile.json();
    expect(body.email).toBe(email);
    expect(body.role).toBe("student");
  });
});
