export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setToken(token: string) {
  localStorage.setItem("access_token", token);
  notifyAuthChanged();
}

export function clearToken() {
  localStorage.removeItem("access_token");
  notifyAuthChanged();
}

export function notifyAuthChanged() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("auth-changed"));
  }
}

export async function apiFetch(path: string, options: RequestInit = {}) {
  const token = getToken();
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  return res;
}

// FastAPI sends `detail` as a string, or as a list for validation (422) errors.
export function errorMessage(data: any, fallback: string): string {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => String(d.msg ?? "").replace(/^Value error, /, "")).join(". ");
  }
  return fallback;
}

export interface UserOut {
  id: string;
  name: string;
  email: string;
  role: string;
  academic_level?: string | null;
  institution?: string | null;
}
