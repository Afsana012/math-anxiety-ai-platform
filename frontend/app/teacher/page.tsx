"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, type UserOut } from "@/lib/api";

const STATUS_LABEL: Record<string, string> = {
  strong: "Strong", moderate: "Moderate",
  needs_practice: "Needs Practice", weak: "Weak",
};
const STATUS_COLOR: Record<string, string> = {
  strong: "#15803d", moderate: "#2563eb",
  needs_practice: "#d97706", weak: "#b91c1c",
};
const LEVEL_COLOR: Record<string, string> = {
  low: "#15803d", moderate: "#d97706", high: "#b91c1c",
};

export default function TeacherPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [students, setStudents] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<any>(null);
  const [feedback, setFeedback] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function loadStudents(q = "") {
    const res = await apiFetch(`/api/v1/teacher/students${q ? `?search=${encodeURIComponent(q)}` : ""}`);
    if (res.ok) setStudents((await res.json()).students || []);
  }

  useEffect(() => {
    (async () => {
      const res = await apiFetch("/api/v1/users/me");
      if (!res.ok) { router.push("/login"); return; }
      const me = await res.json();
      setUser(me);
      if (me.role === "teacher" || me.role === "admin") loadStudents();
    })().catch(() => setError("Could not load. Is the backend running?"));
  }, [router]);

  async function openStudent(id: string) {
    const res = await apiFetch(`/api/v1/teacher/students/${id}`);
    if (res.ok) { setSelected(await res.json()); setNotice(""); }
  }

  async function submitFeedback() {
    if (!selected || !feedback.trim()) return;
    const res = await apiFetch(`/api/v1/teacher/students/${selected.student.id}/feedback`, {
      method: "POST", body: JSON.stringify({ content: feedback.trim() }),
    });
    if (res.ok) {
      setFeedback("");
      setNotice("Feedback saved. It is shown to support the student — it does not change the screening result.");
      openStudent(selected.student.id);
    }
  }

  if (!user) return <p>{error || "Loading..."}</p>;

  if (user.role === "student") {
    return (
      <div>
        <h1>Teacher dashboard</h1>
        <p>This page is for teachers. Go to <a href="/dashboard">your dashboard</a> instead.</p>
      </div>
    );
  }

  return (
    <div>
      <h1>Teacher dashboard</h1>
      <p style={{ color: "#64748b" }}>
        Review your assigned students&apos; screening results, knowledge gaps and recommendations.
        Screening is educational only — not a clinical diagnosis.
      </p>

      {!selected && (
        <>
          <input
            placeholder="Search students by name or email…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); loadStudents(e.target.value); }}
            style={{ width: "100%", padding: 10, border: "1px solid #e2e8f0", borderRadius: 8, margin: "10px 0" }}
          />
          {students.length === 0 ? (
            <div className="card"><p>No assigned students yet. An admin can assign students to you.</p></div>
          ) : students.map((s) => (
            <div className="card" key={s.id} style={{ cursor: "pointer" }} onClick={() => openStudent(s.id)}>
              <strong>{s.name}</strong> — {s.academic_level || ""} · {s.sessions_count} session(s)
              <br />
              Latest score: {s.latest_score ?? "—"}% · Anxiety screening:{" "}
              {s.latest_anxiety_level
                ? <strong style={{ color: LEVEL_COLOR[s.latest_anxiety_level] }}>{s.latest_anxiety_level.toUpperCase()}</strong>
                : "—"}
              {" "}· Weak concepts: {s.weak_concepts} · Needs practice: {s.needs_practice_concepts}
            </div>
          ))}
        </>
      )}

      {selected && (
        <>
          <p><a href="#" onClick={(e) => { e.preventDefault(); setSelected(null); }}>← Back to my students</a></p>
          <h2>{selected.student.name} ({selected.student.academic_level || ""})</h2>

          <div className="card">
            <h3>Latest screening</h3>
            {selected.latest_result ? (
              <p>
                Level: <strong style={{ color: LEVEL_COLOR[selected.latest_result.screening.level] }}>
                  {selected.latest_result.screening.level.toUpperCase()}</strong>
                {" "}· Questionnaire: {selected.latest_result.scores.questionnaire ?? "—"}%
                · Diagnostic: {selected.latest_result.scores.diagnostic ?? "—"}%
                · Fluency: {selected.latest_result.scores.fluency ?? "—"}%
                <br />Working memory (separate): span {selected.latest_result.working_memory?.max_span ?? "—"},
                score {selected.latest_result.working_memory?.score ?? "—"}%
              </p>
            ) : <p>No completed assessment yet.</p>}
          </div>

          <div className="card">
            <h3>Knowledge gaps</h3>
            {selected.latest_gaps?.gaps?.length ? (
              <ul>
                {selected.latest_gaps.gaps.map((g: any) => (
                  <li key={g.concept_id}>
                    <strong>{g.concept_name}</strong>: {g.score_percent}% —{" "}
                    <span style={{ color: STATUS_COLOR[g.status], fontWeight: 600 }}>{STATUS_LABEL[g.status]}</span>
                    {" "}({g.evidence_count} questions)
                  </li>
                ))}
              </ul>
            ) : <p>No gaps judged yet.</p>}
          </div>

          <div className="card">
            <h3>Recommendations to review</h3>
            {selected.latest_recommendations?.recommendations?.length ? (
              <ul>
                {selected.latest_recommendations.recommendations.map((r: any) => (
                  <li key={r.id} style={{ marginBottom: 8 }}>
                    <strong>{r.concept_name}</strong> — {r.reason} <em>[{r.status}]</em>
                  </li>
                ))}
              </ul>
            ) : <p>No recommendations yet.</p>}
          </div>

          <div className="card">
            <h3>Progress</h3>
            {selected.progress?.length ? (
              <p>{selected.progress.map((p: any) =>
                `#${p.sequence_no}: ${p.overall_score ?? "—"}% (${p.anxiety_level ?? "—"})`).join("  →  ")}</p>
            ) : <p>No snapshots yet.</p>}
          </div>

          <div className="card">
            <h3>Teacher feedback (human oversight)</h3>
            {selected.feedback?.length ? (
              <ul>
                {selected.feedback.map((f: any) => (
                  <li key={f.id}>{f.content} <span style={{ color: "#64748b", fontSize: 13 }}>
                    — {f.author_role}, {f.feedback_type}</span></li>
                ))}
              </ul>
            ) : <p>No feedback yet.</p>}
            <textarea
              placeholder="Write a review comment on this student's results or recommendations…"
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              rows={3}
              style={{ width: "100%", padding: 10, border: "1px solid #e2e8f0", borderRadius: 8 }}
            />
            <button className="btn" onClick={submitFeedback} style={{ marginTop: 8 }}>Save feedback</button>
            {notice && <p style={{ color: "#15803d" }}>{notice}</p>}
          </div>
        </>
      )}
    </div>
  );
}
