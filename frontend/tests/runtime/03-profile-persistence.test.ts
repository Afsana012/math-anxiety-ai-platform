import { describe, expect, it } from "vitest";

const API_URL = process.env.RUNTIME_API_URL || "http://127.0.0.1:8000";

describe("runtime flow: profile write and read-back", () => {
  it("persists a profile update and reads it back", async () => {
    const suffix = crypto.randomUUID();
    const email = `runtime-profile-${suffix}@test.local`;
    const password = "RuntimePass123!";

    const registration = await fetch(`${API_URL}/api/v1/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: "Before Update",
        email,
        password,
        role: "student",
        academic_level: "Class 8",
        institution: "Old School",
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

    const update = await fetch(`${API_URL}/api/v1/users/me`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        name: "After Update",
        academic_level: "Class 10",
        institution: "Updated College",
      }),
    });
    expect(update.status).toBe(200);

    const readBack = await fetch(`${API_URL}/api/v1/users/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(readBack.status).toBe(200);
    const body = await readBack.json();
    expect(body.name).toBe("After Update");
    expect(body.academic_level).toBe("Class 10");
    expect(body.institution).toBe("Updated College");
  });
});
