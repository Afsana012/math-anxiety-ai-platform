import { FormEvent, useEffect, useRef, useState } from "react";
import { api, Kind, Question } from "./api";

export default function Assessment({ kind, token, onDone }: { kind: Kind; token: string; onDone: () => void }) {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [times, setTimes] = useState<Record<number, number>>({});
  const [message, setMessage] = useState("");
  const last = useRef(performance.now());

  useEffect(() => {
    api<Question[]>(`questions/${kind}/`, token).then(setQuestions).catch((e) => setMessage(e.message));
  }, [kind, token]);

  function change(id: number, value: string) {
    setAnswers((a) => ({ ...a, [id]: value }));
  }

  // Aager question chharar por theke ei question chharar porjonto somoy (approximate)
  function leave(id: number) {
    const now = performance.now();
    const spent = Math.round(now - last.current);
    last.current = now;
    setTimes((t) => ({ ...t, [id]: (t[id] ?? 0) + spent }));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    try {
      await api("attempts/", token, {
        kind,
        answers: questions.map((q) => ({ question: q.id, answer: answers[q.id], response_ms: times[q.id] })),
      });
      onDone();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  return (
    <form onSubmit={submit}>
      <h2>{kind === "anxiety" ? "Math anxiety screening" : "Diagnostic test"}</h2>
      {kind === "anxiety" && <p>1 = not anxious, 5 = very anxious. This is not a clinical diagnosis.</p>}
      {questions.map((q) => (
        <label key={q.id}>
          {q.text}
          <br />
          <input
            required
            type={kind === "anxiety" ? "number" : "text"}
            {...(kind === "anxiety" ? { min: 1, max: 5 } : {})}
            value={answers[q.id] ?? ""}
            onChange={(e) => change(q.id, e.target.value)}
            onBlur={() => leave(q.id)}
          />
        </label>
      ))}
      {questions.length === 0 && <p>No questions yet. Add some in the admin panel.</p>}
      <button disabled={questions.length === 0}>Submit</button>
      <p role="alert">{message}</p>
    </form>
  );
}
