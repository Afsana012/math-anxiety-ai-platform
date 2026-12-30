export type Kind = "anxiety" | "diagnostic";
export type Question = { id: number; text: string };
export type Gap = { topic: string; correct: number; total: number; status: string };

export async function api<T>(path: string, token?: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Token ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data ? Object.values(data).flat().join(" ") : response.statusText);
  return data as T;
}
