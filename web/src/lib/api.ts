import type { Project, Review, ReviewInput, ReviewPage, Stats, Token, User } from "./types";

const BASE = `${(import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "")}/api/v1`;
const TOKEN_KEY = "feedcode.token";

/** Every API error has the same body: {"error": {"code", "message", "details"}}. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details: Record<string, unknown> | null = null,
  ) {
    super(message);
  }
  get retryAfter(): number | null {
    const v = this.details?.retry_after_seconds;
    return typeof v === "number" ? v : null;
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the FeedCode API. Check your connection and try again.");
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    throw new ApiError(res.status, err?.code ?? "http_error", err?.message ?? `Request failed (${res.status})`, err?.details ?? null);
  }
  return data as T;
}

function query(params: Record<string, string | number | undefined>): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") q.set(k, String(v));
  const s = q.toString();
  return s ? `?${s}` : "";
}

export const api = {
  register: (email: string, password: string) => request<User>("POST", "/auth/register", { email, password }),
  login: (email: string, password: string) => request<Token>("POST", "/auth/login", { email, password }),
  me: () => request<User>("GET", "/auth/me"),

  projects: () => request<Project[]>("GET", "/projects"),
  createProject: (name: string) => request<Project>("POST", "/projects", { name }),
  deleteProject: (id: number) => request<void>("DELETE", `/projects/${id}`),

  createReview: (input: ReviewInput) => {
    if (input.mode === "pr") {
      return request<Review>("POST", "/reviews/github-pr", { pr_url: input.pr_url, project_id: input.project_id });
    }
    const { mode, ...body } = input;
    void mode;
    return request<Review>("POST", "/reviews", body);
  },
  reviews: (f: { project_id?: number; severity?: string; category?: string; limit?: number; offset?: number }) =>
    request<ReviewPage>("GET", `/reviews${query(f)}`),
  review: (id: number) => request<Review>("GET", `/reviews/${id}`),
  deleteReview: (id: number) => request<void>("DELETE", `/reviews/${id}`),

  stats: () => request<Stats>("GET", "/stats"),
};
