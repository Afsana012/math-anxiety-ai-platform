"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, clearToken, errorMessage, getToken, notifyAuthChanged, type UserOut } from "@/lib/api";

const CLASSES = ["Class 8", "Class 9", "Class 10", "Class 11", "Class 12"];

export default function ProfilePage() {
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [name, setName] = useState("");
  const [institution, setInstitution] = useState("");
  const [academicLevel, setAcademicLevel] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [saving, setSaving] = useState(false);
  const [deletionRequest, setDeletionRequest] = useState<{ id: string; status: string } | null>(null);
  const [deletionBusy, setDeletionBusy] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }

    apiFetch("/api/v1/users/me")
      .then(async (response) => {
        if (response.status === 401) {
          clearToken();
          router.replace("/login");
          return;
        }
        if (!response.ok) {
          setError("Could not load your profile. Please try again.");
          return;
        }
        const profile: UserOut = await response.json();
        setUser(profile);
        setName(profile.name);
        setInstitution(profile.institution || "");
        setAcademicLevel(profile.academic_level || CLASSES[1]);
        if (profile.role === "student") {
          const deletionResponse = await apiFetch("/api/v1/users/me/deletion-request");
          if (!deletionResponse.ok) {
            setError("Could not load your data deletion request status.");
            return;
          }
          const deletionData = await deletionResponse.json();
          setDeletionRequest(deletionData.request);
        }
      })
      .catch(() => setError("Could not connect to the server. Please try again."));
  }, [router]);

  async function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const response = await apiFetch("/api/v1/users/me", {
        method: "PATCH",
        body: JSON.stringify({
          name,
          institution: institution || null,
          ...(user?.role === "student" ? { academic_level: academicLevel } : {}),
        }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        setError(errorMessage(data, "Could not save your profile."));
        return;
      }

      const updatedProfile: UserOut = await response.json();
      setUser(updatedProfile);
      setName(updatedProfile.name);
      setInstitution(updatedProfile.institution || "");
      setAcademicLevel(updatedProfile.academic_level || CLASSES[1]);
      setSuccess("Your profile has been updated.");
      notifyAuthChanged();
    } catch {
      setError("Could not connect to the server. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  async function requestDataDeletion() {
    if (!window.confirm("Send a request to permanently delete your account and all assessment data? An administrator must verify it first.")) {
      return;
    }
    setError("");
    setSuccess("");
    setDeletionBusy(true);
    try {
      const response = await apiFetch("/api/v1/users/me/deletion-request", { method: "POST" });
      const data = await response.json();
      if (!response.ok) {
        setError(data.detail || "Could not submit the deletion request.");
        return;
      }
      setDeletionRequest(data);
      setSuccess("Your deletion request was submitted for administrator verification.");
    } catch {
      setError("Could not connect to the server. Please try again.");
    } finally {
      setDeletionBusy(false);
    }
  }

  async function cancelDataDeletion() {
    setError("");
    setSuccess("");
    setDeletionBusy(true);
    try {
      const response = await apiFetch("/api/v1/users/me/deletion-request/cancel", { method: "POST" });
      const data = await response.json();
      if (!response.ok) {
        setError(data.detail || "Could not cancel the deletion request.");
        return;
      }
      setDeletionRequest(null);
      setSuccess("Your deletion request was cancelled.");
    } catch {
      setError("Could not connect to the server. Please try again.");
    } finally {
      setDeletionBusy(false);
    }
  }

  if (!user) return <div className="profile-page"><p>{error || "Loading profile..."}</p></div>;

  return (
    <section className="profile-page">
      <div className="profile-card">
        <p className="auth-card-kicker">ACCOUNT SETTINGS</p>
        <h1>Edit profile</h1>
        <p className="auth-card-copy">Update the details shown on your account.</p>
        <form onSubmit={saveProfile}>
          <label htmlFor="profile-name">Full name</label>
          <input id="profile-name" required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} />

          <label htmlFor="profile-email">Email</label>
          <input id="profile-email" type="email" value={user.email} readOnly />
          <small className="profile-field-hint">Email address cannot be changed here.</small>

          {user.role === "student" && (
            <>
              <label htmlFor="profile-class">Your class</label>
              <select id="profile-class" value={academicLevel} onChange={(event) => setAcademicLevel(event.target.value)}>
                {CLASSES.map((className) => <option key={className} value={className}>{className}</option>)}
              </select>
            </>
          )}

          <label htmlFor="profile-institution">School / Institution <span>(optional)</span></label>
          <input id="profile-institution" maxLength={160} value={institution} onChange={(event) => setInstitution(event.target.value)} />

          {error && <p className="error" role="alert">{error}</p>}
          {success && <p className="success" role="status">{success}</p>}
          <button type="submit" disabled={saving}>{saving ? "Saving..." : "Save changes"}</button>
        </form>
        {user.role === "student" && (
          <div className="card" style={{ marginTop: 24 }}>
            <h2>Delete account and learning data</h2>
            <p>
              You can request permanent deletion of your account and linked assessment data.
              An administrator must verify the request before deletion. You may cancel while it is pending.
            </p>
            {deletionRequest ? (
              <>
                <p role="status">A deletion request is pending administrator verification.</p>
                <button type="button" disabled={deletionBusy} onClick={cancelDataDeletion}>
                  {deletionBusy ? "Please wait..." : "Cancel deletion request"}
                </button>
              </>
            ) : (
              <button type="button" disabled={deletionBusy} onClick={requestDataDeletion}>
                {deletionBusy ? "Please wait..." : "Request account and data deletion"}
              </button>
            )}
          </div>
        )}
        <a className="profile-back-link" href={user.role === "admin" ? "/admin" : user.role === "teacher" ? "/teacher" : "/dashboard"}>
          Back to {user.role === "student" ? "dashboard" : `${user.role} page`}
        </a>
      </div>
    </section>
  );
}
