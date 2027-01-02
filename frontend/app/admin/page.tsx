"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, type UserOut } from "@/lib/api";

const TABS = ["Overview", "Topics", "Concepts", "Questions", "Questionnaire", "Resources", "Assignments", "Deletion Requests"] as const;

const inp: React.CSSProperties = {
  width: "100%", padding: 9, border: "1px solid #e2e8f0", borderRadius: 8, margin: "4px 0 10px",
};

export default function AdminPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const [topics, setTopics] = useState<any[]>([]);
  const [concepts, setConcepts] = useState<any[]>([]);
  const [questions, setQuestions] = useState<any[]>([]);
  const [qClass, setQClass] = useState("");
  const [items, setItems] = useState<any[]>([]);
  const [resources, setResources] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [assignments, setAssignments] = useState<any[]>([]);
  const [deletionRequests, setDeletionRequests] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  // form state
  const [topicName, setTopicName] = useState("");
  const [conceptName, setConceptName] = useState("");
  const [conceptTopic, setConceptTopic] = useState("");
  const [preConcept, setPreConcept] = useState("");
  const [preReq, setPreReq] = useState("");
  const [qText, setQText] = useState("");
  const [qLevel, setQLevel] = useState("9");
  const [qType, setQType] = useState("mcq");
  const [qOptions, setQOptions] = useState("");
  const [qAnswer, setQAnswer] = useState("");
  const [qDiff, setQDiff] = useState("medium");
  const [qConcepts, setQConcepts] = useState<string[]>([]);
  const [itemText, setItemText] = useState("");
  const [itemReverse, setItemReverse] = useState(false);
  const [resTitle, setResTitle] = useState("");
  const [resType, setResType] = useState("video");
  const [resUrl, setResUrl] = useState("");
  const [resCost, setResCost] = useState("free");
  const [resConcepts, setResConcepts] = useState<string[]>([]);
  const [asTeacher, setAsTeacher] = useState("");
  const [asStudent, setAsStudent] = useState("");

  async function loadAll() {
    const [t, c, q, i, r, u, a, d] = await Promise.all([
      apiFetch("/api/v1/admin/topics"),
      apiFetch("/api/v1/admin/concepts"),
      apiFetch(`/api/v1/admin/questions${qClass ? `?class_level=${qClass}` : ""}`),
      apiFetch("/api/v1/questionnaire-items"),
      apiFetch("/api/v1/resources"),
      apiFetch("/api/v1/admin/users"),
      apiFetch("/api/v1/admin/teacher-assignments"),
      apiFetch("/api/v1/admin/data-deletion-requests"),
    ]);
    if (t.ok) setTopics(await t.json());
    if (c.ok) setConcepts(await c.json());
    if (q.ok) setQuestions(await q.json());
    if (i.ok) { const d = await i.json(); setItems(d.items || d || []); }
    if (r.ok) { const d = await r.json(); setResources(d.resources || d || []); }
    if (u.ok) setUsers(await u.json());
    if (a.ok) setAssignments(await a.json());
    if (d.ok) setDeletionRequests(await d.json());
  }

  useEffect(() => {
    (async () => {
      const res = await apiFetch("/api/v1/users/me");
      if (!res.ok) { router.push("/login"); return; }
      const me = await res.json();
      setUser(me);
      if (me.role === "admin") loadAll();
    })().catch(() => setError("Could not load. Is the backend running?"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => { if (user?.role === "admin") loadAll(); /* eslint-disable-next-line */ }, [qClass]);

  async function post(path: string, body: any, okMsg: string) {
    setMsg(""); setError("");
    const res = await apiFetch(path, { method: "POST", body: JSON.stringify(body) });
    if (res.ok) { setMsg(okMsg); loadAll(); }
    else { const d = await res.json().catch(() => ({})); setError(d.detail || `Failed (${res.status})`); }
  }

  async function fulfillDeletion(requestId: string) {
    if (!window.confirm("Verify that the student's identity and approved deletion request have been checked. This permanently deletes the account and linked assessment records.")) {
      return;
    }
    const confirmation = window.prompt("Type DELETE to permanently erase this student's account and linked data.");
    if (confirmation !== "DELETE") return;
    await post(`/api/v1/admin/data-deletion-requests/${requestId}/fulfill`, {
      confirmation,
      approval_verified: true,
    }, "Student account and linked data deleted.");
  }

  function toggle(list: string[], setList: (v: string[]) => void, id: string) {
    setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  }

  function conceptChecks(selected: string[], setSel: (v: string[]) => void) {
    return (
      <div style={{ maxHeight: 130, overflowY: "auto", border: "1px solid #e2e8f0", borderRadius: 8, padding: 8, margin: "4px 0 10px" }}>
        {concepts.map((c) => (
          <label key={c.id} style={{ display: "block", fontSize: 14 }}>
            <input type="checkbox" checked={selected.includes(c.id)}
              onChange={() => toggle(selected, setSel, c.id)} style={{ width: "auto", marginRight: 6 }} />
            {c.name}
          </label>
        ))}
      </div>
    );
  }

  if (!user) return <p>{error || "Loading..."}</p>;
  if (user.role !== "admin") {
    return (
      <div>
        <h1>Admin panel</h1>
        <p>This page is for admins only. {user.role === "teacher"
          ? <>Go to the <a href="/teacher">teacher dashboard</a>.</>
          : <>Go to <a href="/dashboard">your dashboard</a>.</>}</p>
      </div>
    );
  }

  const teachers = users.filter((u) => u.role === "teacher");
  const students = users.filter((u) => u.role === "student");
  const topicName2 = (id: string) => topics.find((t) => t.id === id)?.name || "";
  const userName = (id: string) => users.find((u) => u.id === id)?.name || id;

  return (
    <div>
      <h1>Admin panel</h1>
      <p style={{ color: "#64748b" }}>Manage the question bank, content and teacher assignments.</p>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "12px 0" }}>
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)}
            style={{ padding: "8px 14px", borderRadius: 8, border: "1px solid #e2e8f0", width: "auto",
              background: tab === t ? "#2563eb" : "#fff", color: tab === t ? "#fff" : "#0f172a" }}>
            {t}
          </button>
        ))}
      </div>
      {msg && <p style={{ color: "#15803d" }}>{msg}</p>}
      {error && <p className="error">{error}</p>}

      {tab === "Overview" && (
        <div className="grid">
          {[["Topics", topics.length], ["Concepts", concepts.length], ["Questions", questions.length],
            ["Questionnaire items", items.length], ["Resources", resources.length],
            ["Students", students.length], ["Teachers", teachers.length],
            ["Teacher assignments", assignments.length]].map(([label, n]) => (
            <div className="feature" key={label as string}>
              <div style={{ fontSize: 30, fontWeight: 700 }}>{n as number}</div>
              <p>{label as string}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "Topics" && (
        <div className="card">
          <h3>Topics</h3>
          <ul>{topics.map((t) => <li key={t.id}>{t.name}</li>)}</ul>
          <input style={inp} placeholder="New topic name (e.g. Algebra (Class 9-10))"
            value={topicName} onChange={(e) => setTopicName(e.target.value)} />
          <button className="btn" onClick={() => { post("/api/v1/admin/topics", { name: topicName }, "Topic added."); setTopicName(""); }}>
            Add topic</button>
        </div>
      )}

      {tab === "Concepts" && (
        <div className="card">
          <h3>Concepts</h3>
          <ul>{concepts.map((c) => <li key={c.id}>{c.name} <span style={{ color: "#64748b" }}>({topicName2(c.topic_id)})</span></li>)}</ul>
          <select style={inp} value={conceptTopic} onChange={(e) => setConceptTopic(e.target.value)}>
            <option value="">Select topic…</option>
            {topics.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
          <input style={inp} placeholder="New concept name" value={conceptName} onChange={(e) => setConceptName(e.target.value)} />
          <button className="btn" onClick={() => { post("/api/v1/admin/concepts", { topic_id: conceptTopic, name: conceptName }, "Concept added."); setConceptName(""); }}>
            Add concept</button>
          <h4 style={{ marginTop: 24 }}>Set a prerequisite</h4>
          <select style={inp} value={preConcept} onChange={(e) => setPreConcept(e.target.value)}>
            <option value="">Concept…</option>
            {concepts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select style={inp} value={preReq} onChange={(e) => setPreReq(e.target.value)}>
            <option value="">Prerequisite concept…</option>
            {concepts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button className="btn" onClick={() =>
            post(`/api/v1/admin/concepts/${preConcept}/prerequisites?prerequisite_concept_id=${preReq}`, {}, "Prerequisite set.")}>
            Set prerequisite</button>
        </div>
      )}

      {tab === "Questions" && (
        <div className="card">
          <h3>Questions ({questions.length})</h3>
          <label>Filter by class level{" "}
            <select value={qClass} onChange={(e) => setQClass(e.target.value)} style={{ padding: 6 }}>
              <option value="">All</option>
              {[8, 9, 10, 11, 12].map((n) => <option key={n} value={n}>Class {n}</option>)}
            </select></label>
          <ul style={{ maxHeight: 260, overflowY: "auto" }}>
            {questions.map((q) => (
              <li key={q.id} style={{ marginBottom: 6 }}>
                [Class {q.class_level} · {q.question_type} · {q.difficulty}] {q.question_text}{" "}
                <a href="#" onClick={async (e) => { e.preventDefault();
                  await apiFetch(`/api/v1/admin/questions/${q.id}`, { method: "DELETE" }); loadAll(); }}>
                  deactivate</a>
              </li>
            ))}
          </ul>
          <h4>Add a question</h4>
          <textarea style={inp} rows={2} placeholder="Question text" value={qText} onChange={(e) => setQText(e.target.value)} />
          <div style={{ display: "flex", gap: 8 }}>
            <select style={inp} value={qLevel} onChange={(e) => setQLevel(e.target.value)}>
              {[8, 9, 10, 11, 12].map((n) => <option key={n} value={n}>Class {n}</option>)}
            </select>
            <select style={inp} value={qType} onChange={(e) => setQType(e.target.value)}>
              <option value="mcq">MCQ</option><option value="numeric">Numeric</option><option value="fluency">Fluency</option>
            </select>
            <select style={inp} value={qDiff} onChange={(e) => setQDiff(e.target.value)}>
              <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
            </select>
          </div>
          {qType === "mcq" && (
            <textarea style={inp} rows={3} placeholder="Options — one per line" value={qOptions} onChange={(e) => setQOptions(e.target.value)} />
          )}
          <input style={inp} placeholder="Correct answer (must match an option exactly for MCQ)"
            value={qAnswer} onChange={(e) => setQAnswer(e.target.value)} />
          <label style={{ fontSize: 14 }}>Concepts this question tests:</label>
          {conceptChecks(qConcepts, setQConcepts)}
          <button className="btn" onClick={() => post("/api/v1/admin/questions", {
            question_text: qText, class_level: Number(qLevel), question_type: qType,
            options: qType === "mcq" ? qOptions.split("\n").map((s) => s.trim()).filter(Boolean) : null,
            correct_answer: qAnswer, difficulty: qDiff, concept_ids: qConcepts,
          }, "Question added.")}>Add question</button>
        </div>
      )}

      {tab === "Questionnaire" && (
        <div className="card">
          <h3>Anxiety questionnaire items ({items.length})</h3>
          <ol>{items.map((i: any) => <li key={i.id}>{i.item_text}{i.is_reverse_scored ? " (reverse-scored)" : ""}</li>)}</ol>
          <p style={{ color: "#64748b", fontSize: 13 }}>
            Note: seed items are AMAS-style paraphrases — they need supervisor review before research use.
          </p>
          <input style={inp} placeholder="New item text" value={itemText} onChange={(e) => setItemText(e.target.value)} />
          <label style={{ fontSize: 14, display: "block", marginBottom: 10 }}>
            <input type="checkbox" checked={itemReverse} onChange={(e) => setItemReverse(e.target.checked)}
              style={{ width: "auto", marginRight: 6 }} /> Reverse-scored
          </label>
          <button className="btn" onClick={() => { post("/api/v1/admin/questionnaire-items",
            { item_text: itemText, is_reverse_scored: itemReverse }, "Item added."); setItemText(""); }}>
            Add item</button>
        </div>
      )}

      {tab === "Resources" && (
        <div className="card">
          <h3>Learning resources ({resources.length})</h3>
          <ul>{resources.map((r: any) => (
            <li key={r.id}>{r.title} ({r.resource_type}, {r.cost_type}){r.url ? <> — <a href={r.url} target="_blank" rel="noreferrer">open</a></> : null}</li>
          ))}</ul>
          <input style={inp} placeholder="Title" value={resTitle} onChange={(e) => setResTitle(e.target.value)} />
          <div style={{ display: "flex", gap: 8 }}>
            <select style={inp} value={resType} onChange={(e) => setResType(e.target.value)}>
              {["video", "textbook", "course", "practice", "revision", "interactive"].map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <select style={inp} value={resCost} onChange={(e) => setResCost(e.target.value)}>
              <option value="free">Free</option><option value="paid">Paid</option>
            </select>
          </div>
          <input style={inp} placeholder="URL (optional)" value={resUrl} onChange={(e) => setResUrl(e.target.value)} />
          <label style={{ fontSize: 14 }}>Concepts this resource helps with:</label>
          {conceptChecks(resConcepts, setResConcepts)}
          <button className="btn" onClick={() => post("/api/v1/admin/resources", {
            title: resTitle, resource_type: resType, url: resUrl || null, cost_type: resCost,
            difficulty: "medium", concept_ids: resConcepts,
          }, "Resource added.")}>Add resource</button>
        </div>
      )}

      {tab === "Assignments" && (
        <div className="card">
          <h3>Teacher assignments ({assignments.length})</h3>
          <ul>{assignments.map((a, i) => (
            <li key={i}>{userName(a.teacher_id)} → {userName(a.student_id)}</li>))}</ul>
          <select style={inp} value={asTeacher} onChange={(e) => setAsTeacher(e.target.value)}>
            <option value="">Select teacher…</option>
            {teachers.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.email})</option>)}
          </select>
          <select style={inp} value={asStudent} onChange={(e) => setAsStudent(e.target.value)}>
            <option value="">Select student…</option>
            {students.map((u) => <option key={u.id} value={u.id}>{u.name} — {u.academic_level || ""} ({u.email})</option>)}
          </select>
          <button className="btn" onClick={() =>
            post("/api/v1/admin/teacher-assignments", { teacher_id: asTeacher, student_id: asStudent }, "Student assigned.")}>
            Assign student to teacher</button>
        </div>
      )}

      {tab === "Deletion Requests" && (
        <div className="card">
          <h3>Pending student data deletion requests ({deletionRequests.length})</h3>
          <p>
            Verify the request and institutional approval before completing it.
            Completion permanently deletes the student account and linked assessment data.
          </p>
          {deletionRequests.length ? (
            <ul>
              {deletionRequests.map((request) => (
                <li key={request.id} style={{ marginBottom: 16 }}>
                  <strong>{request.student_name}</strong> ({request.student_email}) —{" "}
                  {request.academic_level || "class not set"} — requested{" "}
                  {new Date(request.created_at).toLocaleString()}
                  <div>
                    <button type="button" onClick={() => fulfillDeletion(request.id)}>
                      Verify and permanently delete
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          ) : <p>No pending deletion requests.</p>}
        </div>
      )}
    </div>
  );
}
