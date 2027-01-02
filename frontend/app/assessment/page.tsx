"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";

type Step = "start" | "questionnaire" | "test" | "memory" | "done";

interface QItem { id: string; item_text: string; sort_order: number }
interface TQuestion {
  id: string; question_text: string; question_type: string;
  options: string[] | null; time_limit_sec: number | null;
  is_prerequisite?: boolean;
}

export default function AssessmentPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("start");
  const [sessionId, setSessionId] = useState("");
  const [mode, setMode] = useState("timed");
  const [webcamConsent, setWebcamConsent] = useState(false);
  const [error, setError] = useState("");
  const [allowed, setAllowed] = useState(false);

  // questionnaire
  const [items, setItems] = useState<QItem[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});

  // test
  const [questions, setQuestions] = useState<TQuestion[]>([]);
  const [qi, setQi] = useState(0);
  const [selected, setSelected] = useState("");
  const [changes, setChanges] = useState(0);
  const [responses, setResponses] = useState<any[]>([]);
  const qStart = useRef<number>(Date.now());
  const [elapsed, setElapsed] = useState(0);

  // working memory (digit span)
  const [sequence, setSequence] = useState("");
  const [showSeq, setShowSeq] = useState(false);
  const [recall, setRecall] = useState("");
  const [trial, setTrial] = useState(0);
  const [correctTrials, setCorrectTrials] = useState(0);
  const [maxSpan, setMaxSpan] = useState(0);
  const TRIALS = 3;

  // Only signed-in students may open this page
  useEffect(() => {
    apiFetch("/api/v1/users/me")
      .then(async (res) => {
        if (!res.ok) { router.replace("/student/login"); return; }
        const me = await res.json();
        if (me.role !== "student") { router.replace(me.role === "admin" ? "/admin" : "/teacher"); return; }
        setAllowed(true);
      })
      .catch(() => setError("Could not connect to the server. Please try again."));
  }, [router]);

  useEffect(() => {
    if (step !== "test") return;
    qStart.current = Date.now();
    setElapsed(0);
    const t = setInterval(() => setElapsed(Math.floor((Date.now() - qStart.current) / 1000)), 500);
    return () => clearInterval(t);
  }, [step, qi]);

  async function startSession() {
    setError("");
    const res = await apiFetch("/api/v1/sessions", {
      method: "POST",
      body: JSON.stringify({ mode, webcam_consent: webcamConsent }),
    });
    if (!res.ok) { router.push("/login"); return; }
    const data = await res.json();
    setSessionId(data.id);
    const ires = await apiFetch("/api/v1/questionnaire-items");
    if (ires.ok) setItems(await ires.json());
    setStep("questionnaire");
  }

  async function submitQuestionnaire() {
    if (Object.keys(answers).length !== items.length) {
      setError("Please answer all questions.");
      return;
    }
    const res = await apiFetch(`/api/v1/sessions/${sessionId}/questionnaire-responses`, {
      method: "POST",
      body: JSON.stringify({
        answers: items.map((i) => ({ item_id: i.id, likert_value: answers[i.id] })),
      }),
    });
    if (!res.ok) { setError("Could not save questionnaire answers."); return; }
    const tres = await apiFetch(`/api/v1/sessions/${sessionId}/test`);
    if (!tres.ok) { setError("Could not load the test."); return; }
    const tdata = await tres.json();
    setQuestions(tdata.questions);
    setQi(0); setSelected(""); setChanges(0);
    setStep("test");
  }

  function pickAnswer(v: string) {
    if (selected && selected !== v) setChanges((c) => c + 1);
    setSelected(v);
  }

  async function nextQuestion() {
    const q = questions[qi];
    const rt = Date.now() - qStart.current;
    const newResponses = [...responses, {
      question_id: q.id, given_answer: selected || null,
      response_time_ms: rt, answer_changes: changes, deletions: 0, pause_ms: 0,
    }];
    setResponses(newResponses);
    if (qi + 1 < questions.length) {
      setQi(qi + 1); setSelected(""); setChanges(0);
    } else {
      const res = await apiFetch(`/api/v1/sessions/${sessionId}/responses`, {
        method: "POST", body: JSON.stringify({ responses: newResponses }),
      });
      if (!res.ok) { setError("Could not save your answers."); return; }
      startMemoryTrial(0, 0, 0);
      setStep("memory");
    }
  }

  function startMemoryTrial(t: number, _c: number, _m: number) {
    const len = 4 + t; // spans 4, 5, 6
    const seq = Array.from({ length: len }, () => Math.floor(Math.random() * 10)).join("");
    setSequence(seq);
    setRecall("");
    setShowSeq(true);
    setTimeout(() => setShowSeq(false), len * 700);
  }

  async function submitRecall() {
    const ok = recall.trim() === sequence;
    const c = correctTrials + (ok ? 1 : 0);
    const m = Math.max(maxSpan, ok ? sequence.length : 0);
    setCorrectTrials(c); setMaxSpan(m);
    if (trial + 1 < TRIALS) {
      setTrial(trial + 1);
      startMemoryTrial(trial + 1, c, m);
    } else {
      const score = Math.round((c / TRIALS) * 100);
      await apiFetch(`/api/v1/sessions/${sessionId}/working-memory`, {
        method: "POST",
        body: JSON.stringify({ max_span: m, correct_trials: c, total_trials: TRIALS, score }),
      });
      await apiFetch(`/api/v1/sessions/${sessionId}/complete`, { method: "POST" });
      setStep("done");
    }
  }

  if (!allowed) return <p>{error || "Loading..."}</p>;

  if (step === "start") return (
    <div style={{ maxWidth: 520 }}>
      <h1>Start assessment</h1>
      <label>Mode</label>
      <select value={mode} onChange={(e) => setMode(e.target.value)}>
        <option value="timed">Timed (90 seconds per question)</option>
        <option value="untimed">Untimed (no time pressure)</option>
        <option value="mixed">Mixed</option>
      </select>
      <label style={{ display: "block", margin: "12px 0" }}>
        <input type="checkbox" checked={webcamConsent} onChange={(e) => setWebcamConsent(e.target.checked)}
          style={{ width: "auto", marginRight: 8 }} />
        Optional webcam analysis is planned but is not currently active.
        This choice is saved as a consent preference; the app does not access your camera.
        The assessment works fully without webcam analysis.
      </label>
      {error && <p className="error">{error}</p>}
      <button onClick={startSession}>Begin</button>
    </div>
  );

  if (step === "questionnaire") return (
    <div>
      <h1>How do you feel about mathematics?</h1>
      <p>1 = strongly disagree, 5 = strongly agree. There are no right or wrong answers.</p>
      {items.map((i) => (
        <div className="card" key={i.id}>
          <p>{i.item_text}</p>
          {[1, 2, 3, 4, 5].map((v) => (
            <label key={v} style={{ marginRight: 14 }}>
              <input type="radio" name={i.id} checked={answers[i.id] === v}
                onChange={() => setAnswers({ ...answers, [i.id]: v })} style={{ width: "auto" }} /> {v}
            </label>
          ))}
        </div>
      ))}
      {error && <p className="error">{error}</p>}
      <button onClick={submitQuestionnaire} style={{ maxWidth: 240 }}>Continue to the test</button>
    </div>
  );

  if (step === "test") {
    if (questions.length === 0) return (
      <div>
        <h1>No questions available yet</h1>
        <p>Questions for your class have not been added by the admin yet.</p>
        <button onClick={() => { startMemoryTrial(0, 0, 0); setStep("memory"); }} style={{ maxWidth: 240 }}>
          Continue to working-memory task
        </button>
      </div>
    );
    const q = questions[qi];
    return (
      <div>
        <h1>Question {qi + 1} of {questions.length}</h1>
        {q.time_limit_sec
          ? <p>Time: {elapsed}s / {q.time_limit_sec}s</p>
          : <p>Time taken so far: {elapsed}s (untimed — take your time)</p>}
        <div className="card">
          {q.is_prerequisite && (
            <p style={{ margin: "0 0 8px" }}>
              <span className="pill">Prerequisite check — from an earlier class</span>
            </p>
          )}
          <p style={{ fontSize: 18 }}>{q.question_text}</p>
          {q.options ? q.options.map((o) => (
            <label key={o} style={{ display: "block", margin: "8px 0" }}>
              <input type="radio" name="ans" checked={selected === o} onChange={() => pickAnswer(o)}
                style={{ width: "auto", marginRight: 8 }} /> {o}
            </label>
          )) : (
            <input value={selected} onChange={(e) => setSelected(e.target.value)} placeholder="Type your answer" />
          )}
        </div>
        {error && <p className="error">{error}</p>}
        <button onClick={nextQuestion} style={{ maxWidth: 240 }}>
          {qi + 1 < questions.length ? "Next question" : "Finish test"}
        </button>
      </div>
    );
  }

  if (step === "memory") return (
    <div style={{ maxWidth: 520 }}>
      <h1>Working memory — digit span ({trial + 1} of {TRIALS})</h1>
      <p>Memorise the number, then type it after it disappears. This result is recorded separately.</p>
      {showSeq
        ? <div className="card" style={{ fontSize: 32, letterSpacing: 8, textAlign: "center" }}>{sequence}</div>
        : <>
            <input value={recall} onChange={(e) => setRecall(e.target.value)} placeholder="Type the number you saw" />
            <button onClick={submitRecall}>Submit</button>
          </>}
    </div>
  );

  return (
    <div>
      <h1>Assessment complete 🎉</h1>
      <p>Your answers, response times and working-memory result have been saved and analysed.
         Your screening result, knowledge-gap map, recommendations and progress are now on your dashboard.</p>
      <p><a href="/dashboard">Go to dashboard</a></p>
    </div>
  );
}
