"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, clearToken, type UserOut } from "@/lib/api";

const STATUS_LABEL: Record<string, string> = {
  strong: "Strong", moderate: "Moderate",
  needs_practice: "Needs Practice", weak: "Weak",
};
const STATUS_COLOR: Record<string, string> = {
  strong: "#15803d", moderate: "#2563eb",
  needs_practice: "#d97706", weak: "#b91c1c",
};

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [result, setResult] = useState<any>(null);
  const [gaps, setGaps] = useState<any>(null);
  const [recs, setRecs] = useState<any[]>([]);
  const [progress, setProgress] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      const res = await apiFetch("/api/v1/users/me");
      if (!res.ok) { router.push("/login"); return; }
      setUser(await res.json());

      const hres = await apiFetch("/api/v1/users/me/history");
      if (hres.ok) {
        const history = await hres.json();
        const latest = history.find((s: any) => s.status === "completed");
        if (latest) {
          const [r1, r2, r3] = await Promise.all([
            apiFetch(`/api/v1/sessions/${latest.id}/result`),
            apiFetch(`/api/v1/sessions/${latest.id}/gaps`),
            apiFetch(`/api/v1/sessions/${latest.id}/recommendations`),
          ]);
          if (r1.ok) setResult(await r1.json());
          if (r2.ok) setGaps(await r2.json());
          if (r3.ok) setRecs((await r3.json()).recommendations || []);
        }
      }
      const pres = await apiFetch("/api/v1/students/me/progress");
      if (pres.ok) setProgress(await pres.json());
    })().catch(() => setError("Could not load your dashboard. Is the backend running?"));
  }, [router]);

  function logout() {
    clearToken();
    router.push("/login");
  }

  if (!user) return <p>{error || "Loading..."}</p>;

  return (
    <div>
      <h1>Welcome, {user.name}</h1>
      <p>{user.academic_level || ""} {user.institution ? `— ${user.institution}` : ""} ({user.role})</p>

      <div className="card">
        <h3>Assessment</h3>
        <p><a href="/assessment"><strong>Start a new assessment →</strong></a></p>
      </div>

      <div className="card">
        <h3>Math-anxiety screening {result ? `— ${result.screening.level.toUpperCase()}` : ""}</h3>
        {result ? (
          <>
            <p>Questionnaire: {result.scores.questionnaire ?? "—"}% · Diagnostic: {result.scores.diagnostic ?? "—"}%
               · Fluency: {result.scores.fluency ?? "—"}%</p>
            <p style={{ color: "#666", fontSize: 13 }}>{result.screening.uncertainty}</p>
          </>
        ) : <p>No completed assessment yet. Educational screening only — not a clinical diagnosis.</p>}
      </div>

      <div className="card">
        <h3>Working memory (separate result)</h3>
        {result?.working_memory
          ? <p>Max digit span: {result.working_memory.max_span} · Score: {result.working_memory.score}%</p>
          : <p>Will appear here after an assessment. Working memory is reported separately and never alone decides your screening level.</p>}
      </div>

      <div className="card">
        <h3>Knowledge-gap profile</h3>
        {gaps?.gaps?.length ? (
          <ul>
            {gaps.gaps.map((g: any) => (
              <li key={g.concept_id}>
                <strong>{g.concept_name}</strong>: {g.score_percent}% —{" "}
                <span style={{ color: STATUS_COLOR[g.status], fontWeight: 600 }}>{STATUS_LABEL[g.status]}</span>
                {g.prerequisites?.length ? <> (prerequisite: {g.prerequisites.map((p: any) => p.concept_name).join(", ")})</> : null}
              </li>
            ))}
          </ul>
        ) : <p>No gaps judged yet.</p>}
        {gaps?.insufficient_evidence?.length ? (
          <p style={{ color: "#666", fontSize: 13 }}>
            Not enough questions answered yet to judge: {gaps.insufficient_evidence.map((i: any) => i.concept_name).join(", ")}.
          </p>
        ) : null}
      </div>

      <div className="card">
        <h3>Recommended resources</h3>
        {recs.length ? (
          <ul>
            {recs.map((r: any) => (
              <li key={r.id} style={{ marginBottom: 10 }}>
                <strong>{r.concept_name}</strong> — {r.reason}
                {r.resource ? <> <a href={r.resource.url} target="_blank" rel="noreferrer">{r.resource.title}</a>
                  {" "}({r.resource.resource_type}, {r.resource.cost_type})</> : null}
                {" "}<em>[{r.status}]</em>
              </li>
            ))}
          </ul>
        ) : <p>Personalised recommendations will appear here based on your gaps.</p>}
      </div>

      <div className="card">
        <h3>Progress</h3>
        {progress?.comparison ? (
          <p>Score: {progress.comparison.first_score}% → {progress.comparison.latest_score}%
             ({progress.comparison.score_change >= 0 ? "+" : ""}{progress.comparison.score_change}) ·
             Anxiety level: {progress.comparison.first_anxiety_level} → {progress.comparison.latest_anxiety_level}</p>
        ) : progress?.snapshots?.length === 1 ? (
          <p>One assessment completed. Complete another to see your progress comparison.</p>
        ) : <p>Your reassessment history will appear here.</p>}
      </div>

      <button onClick={logout} style={{ maxWidth: 200 }}>Logout</button>
    </div>
  );
}
