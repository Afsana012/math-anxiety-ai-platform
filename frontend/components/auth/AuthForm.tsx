"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, clearToken, errorMessage, setToken, type UserOut } from "@/lib/api";

export type AuthRole = "student" | "teacher" | "admin";
export type AuthMode = "login" | "register";

const CLASSES = ["Class 8", "Class 9", "Class 10", "Class 11", "Class 12"];

const ROLE_DETAILS: Record<AuthRole, { title: string; description: string; icon: string }> = {
  student: {
    title: "Student",
    description: "A supportive space to understand your math learning journey.",
    icon: "✳",
  },
  teacher: {
    title: "Teacher",
    description: "Tools to guide learners and follow their progress.",
    icon: "▤",
  },
  admin: {
    title: "Administrator",
    description: "Manage learning content, accounts, and platform settings.",
    icon: "⚙",
  },
};

const ROLE_LOGIN_PATH: Record<AuthRole, string> = {
  student: "/student/login",
  teacher: "/teacher/login",
  admin: "/admin/login",
};

export default function AuthForm({
  role,
  mode,
}: {
  role: AuthRole;
  mode: AuthMode;
}) {
  const router = useRouter();
  const details = ROLE_DETAILS[role];
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [academicLevel, setAcademicLevel] = useState(CLASSES[1]);
  const [institution, setInstitution] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const isRegister = mode === "register";

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSubmitting(true);
    let tokenStored = false;

    try {
      if (isRegister) {
        const res = await apiFetch("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({
            name,
            email,
            password,
            role,
            ...(role === "student" ? { academic_level: academicLevel } : {}),
            institution: institution || null,
          }),
        });
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          setError(errorMessage(data, "Registration failed. Please try again."));
          return;
        }
        setPassword("");
        setSuccess(`Your ${role} account was created successfully. Your details are saved.`);
        return;
      }

      const res = await apiFetch("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      if (!res.ok) {
        setError(res.status === 429
          ? "Too many failed attempts. Please try again in 15 minutes."
          : "Invalid email or password.");
        return;
      }

      const data: { access_token?: string } = await res.json();
      if (!data.access_token) {
        setError("Login failed: the server did not return an access token.");
        return;
      }

      setToken(data.access_token);
      tokenStored = true;
      const profileResponse = await apiFetch("/api/v1/users/me");
      if (!profileResponse.ok) {
        clearToken();
        setError("Could not verify this account. Please try again.");
        return;
      }

      const user: UserOut = await profileResponse.json();
      if (user.role !== role) {
        clearToken();
        setError(`This account is for ${user.role}s. Please use the ${user.role} login page.`);
        return;
      }

      router.push(role === "admin" ? "/admin" : role === "teacher" ? "/teacher" : "/dashboard");
    } catch {
      if (tokenStored) clearToken();
      setError("Could not connect to the server. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className={`auth-screen auth-${role}`}>
      <aside className="auth-intro">
        <a className="auth-back" href="/">← Back to home</a>
        <div className="auth-role-icon" aria-hidden="true">{details.icon}</div>
        <p className="auth-eyebrow">{details.title} portal</p>
        <h1>{isRegister ? `Join as a ${role}` : `${details.title} sign in`}</h1>
        <p>{details.description}</p>
        <div className="auth-role-note">
          <strong>{details.title} access only</strong>
          <span>This page is for {role} accounts. Other account types should use their own portal.</span>
        </div>
      </aside>

      <div className="auth-card">
        <p className="auth-card-kicker">{isRegister ? "GET STARTED" : "WELCOME BACK"}</p>
        <h2>{isRegister ? "Create your account" : "Sign in to continue"}</h2>
        <p className="auth-card-copy">
          {isRegister ? `Register a new ${role} account.` : `Use your ${role} account credentials.`}
        </p>
        <form onSubmit={onSubmit}>
          {isRegister && (
            <>
              <label htmlFor="auth-name">Full name</label>
              <input id="auth-name" autoComplete="name" required value={name} onChange={(e) => setName(e.target.value)} />
            </>
          )}
          <label htmlFor="auth-email">Email</label>
          <input id="auth-email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <label htmlFor="auth-password">Password</label>
          <input id="auth-password" type="password" autoComplete={isRegister ? "new-password" : "current-password"} required minLength={isRegister ? 8 : undefined} value={password} onChange={(e) => setPassword(e.target.value)} />

          {isRegister && <small className="profile-field-hint">At least 8 characters.</small>}

          {isRegister && role === "student" && (
            <>
              <label htmlFor="auth-class">Your class</label>
              <select id="auth-class" value={academicLevel} onChange={(e) => setAcademicLevel(e.target.value)}>
                {CLASSES.map((className) => <option key={className} value={className}>{className}</option>)}
              </select>
            </>
          )}
          {isRegister && role !== "admin" && (
            <>
              <label htmlFor="auth-institution">{role === "student" ? "School / College" : "School / Institution"} <span>(optional)</span></label>
              <input id="auth-institution" value={institution} onChange={(e) => setInstitution(e.target.value)} />
            </>
          )}

          {error && <p className="error" role="alert">{error}</p>}
          <button type="submit" disabled={submitting || Boolean(success)}>
            {submitting ? "Please wait..." : success ? "Account created" : isRegister ? `Create ${role} account` : `Sign in as ${role}`}
          </button>
        </form>

        <p className="auth-switch">
          {success ? (
            <>
              <span className="success" role="status">{success}</span>{" "}
              <a href={ROLE_LOGIN_PATH[role]}>Continue to sign in</a>
            </>
          ) : (
            <>
              {isRegister ? "Already have an account?" : "Need an account?"}{" "}
              {isRegister
                ? <a href={ROLE_LOGIN_PATH[role]}>Sign in</a>
                : role === "admin"
                  ? <span>Admin accounts are created by the platform administrator.</span>
                  : <a href={`/${role}/register`}>Register as a {role}</a>}
            </>
          )}
        </p>
      </div>
    </section>
  );
}
