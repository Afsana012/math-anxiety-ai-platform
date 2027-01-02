import { describe, expect, it } from "vitest";

const API_URL = process.env.RUNTIME_API_URL || "http://127.0.0.1:8000";

describe("runtime flow: authentication failure", () => {
  it("rejects missing credentials and wrong passwords", async () => {
    const missing = await fetch(`${API_URL}/api/v1/users/me`);
    expect(missing.status).toBe(401);

    const wrongPassword = await fetch(`${API_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: "missing-runtime-user@test.local",
        password: "DefinitelyWrong123!",
      }),
    });
    expect(wrongPassword.status).toBe(401);
  });
});
