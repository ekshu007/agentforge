export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "agentforge_token";

export type RunSummary = { id: string; status: string; created_at: string };
export type Step = { node: string; data: Record<string, unknown>; at?: string };
export type RunDetail = RunSummary & {
  spec: string;
  result: Record<string, unknown> | null;
  error: string | null;
  steps: Step[];
};

export class AuthError extends Error {}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
  } catch {
    /* storage unavailable: user will need to log in again */
  }
}

export function clearToken(): void {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* ignore */
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_URL}${path}`, { ...init, headers });

  if (res.status === 401 && !path.startsWith("/auth")) {
    clearToken();
    throw new AuthError("Please log in again");
  }
  if (!res.ok) {
    let message = res.statusText;
    try {
      const body = await res.json();
      message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep statusText */
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

type TokenResponse = { access_token: string };

export const api = {
  register: (email: string, password: string) =>
    request<TokenResponse>("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  listRuns: () => request<RunSummary[]>("/runs"),
  getRun: (id: string) => request<RunDetail>(`/runs/${id}`),
  createRun: (spec: string) =>
    request<{ id: string; status: string }>("/runs", { method: "POST", body: JSON.stringify({ spec }) }),
  approve: (id: string, approve: boolean) =>
    request<{ id: string; status: string }>(`/runs/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ approve }),
    }),
};
