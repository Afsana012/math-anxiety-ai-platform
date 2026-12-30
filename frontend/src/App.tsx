import { FormEvent, useState } from "react";
import { api, Gap, Kind } from "./api";
import Assessment from "./Assessment";

export default function App() {
  const [token, setToken] = useState("");
  const [isNew, setIsNew] = useState(false);
  const [kind, setKind] = useState<Kind | null>(null);
  const [gaps, setGaps] = useState<Gap[]>([]);
  const [message, setMessage] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).toLowerCase();
    const password = String(form.get("password"));
    try {
      if (isNew) await api("register/", undefined, { email, password });
      const result = await api<{ token: string }>("login/", undefined, { username: email, password });
      setGaps(await api<Gap[]>("knowledge-gap/", result.token));
      setToken(result.token);
      setMessage("");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  async function finish() {
    setKind(null);
    setMessage("Submitted.");
    try {
      setGaps(await api<Gap[]>("knowledge-gap/", token));
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  if (!token)
    return (
      <form onSubmit={signIn}>
        <h1>{isNew ? "Create account" : "Log in"}</h1>
        <input name="email" type="email" placeholder="Email" required />
        <input name="password" type="password" placeholder="Password" required />
        <button>{isNew ? "Register" : "Log in"}</button>
        <button type="button" onClick={() => setIsNew(!isNew)}>
          {isNew ? "I already have an account" : "Create an account"}
        </button>
        <p role="alert">{message}</p>
      </form>
    );

  if (kind) return <Assessment kind={kind} token={token} onDone={finish} />;

  return (
    <main>
      <h1>Dashboard</h1>
      <button onClick={() => setKind("anxiety")}>Anxiety screening</button>{" "}
      <button onClick={() => setKind("diagnostic")}>Diagnostic test</button>
      <p>{message}</p>
      <h2>Knowledge gaps</h2>
      {gaps.length === 0 && <p>Take the diagnostic test to see your results.</p>}
      <ul>
        {gaps.map((g) => (
          <li key={g.topic}>
            {g.topic}: {g.status} ({g.correct}/{g.total})
          </li>
        ))}
      </ul>
    </main>
  );
}
