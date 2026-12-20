import { useEffect, useState, type FormEvent } from "react";
import { useLocation, useNavigate, useParams } from "react-router";
import { ReviewError, ReviewLoading, ReviewResult, type ReviewErrorKind } from "../components/Review";
import { Page, PageTitle } from "../components/Shell";
import { Button, ButtonLink, Label, SelectField, Tabs, TextArea, TextField } from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { Project, Review, ReviewInput } from "../lib/types";

export type Mode = "code" | "diff" | "pr";
export interface Draft { mode: Mode; code: string; diff: string; pr_url: string; language: string; filename: string; project_id: string }
export const EMPTY_DRAFT: Draft = { mode: "code", code: "", diff: "", pr_url: "", language: "", filename: "", project_id: "" };

// Mirrors the API's default guardrails (MAX_INPUT_LINES / MAX_INPUT_BYTES).
const MAX_LINES = 500;
const MAX_BYTES = 40_000;
const LANGUAGES = ["python", "javascript", "typescript", "java", "go", "c", "cpp", "csharp", "ruby", "php", "rust", "kotlin", "sql"];
const PR_RE = /^https:\/\/github\.com\/[^/\s]+\/[^/\s]+\/pull\/\d+\/?$/;

const MODES: { value: Mode; label: string }[] = [
  { value: "code", label: "Code" },
  { value: "diff", label: "Diff" },
  { value: "pr", label: "GitHub PR link" },
];

function measure(text: string) {
  return { lines: text ? text.replace(/\n$/, "").split("\n").length : 0, bytes: new TextEncoder().encode(text).length };
}

export function validate(d: Draft): string | null {
  if (d.mode === "pr") {
    if (!d.pr_url.trim()) return "Paste a pull request link.";
    if (!PR_RE.test(d.pr_url.trim())) return "Use a link like https://github.com/owner/repo/pull/123.";
    return null;
  }
  const text = d.mode === "code" ? d.code : d.diff;
  if (!text.trim()) return d.mode === "code" ? "Paste some code to review." : "Paste a unified diff to review.";
  return null;
}

export function toInput(d: Draft): ReviewInput {
  const project_id = d.project_id ? Number(d.project_id) : undefined;
  if (d.mode === "pr") return { mode: "pr", pr_url: d.pr_url.trim(), project_id };
  const common = { language: d.language || undefined, filename: d.filename.trim() || undefined, project_id };
  return d.mode === "code" ? { mode: "code", code: d.code, ...common } : { mode: "diff", diff: d.diff, ...common };
}

interface FormProps {
  draft: Draft;
  projects: Project[];
  error?: string | null;
  busy?: boolean;
  onChange: (d: Draft) => void;
  onSubmit: () => void;
}

export function NewReviewForm({ draft, projects, error, busy, onChange, onSubmit }: FormProps) {
  const set = (patch: Partial<Draft>) => onChange({ ...draft, ...patch });
  const text = draft.mode === "code" ? draft.code : draft.diff;
  const m = measure(text);
  const over = m.lines > MAX_LINES || m.bytes > MAX_BYTES;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit();
  };

  return (
    <form onSubmit={submit} noValidate className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_22rem] gap-8 lg:gap-10 items-start">
      <div className="flex flex-col gap-5 min-w-0">
        <Tabs label="Input type" value={draft.mode} options={MODES} onChange={(mode) => set({ mode })} />
        {draft.mode === "pr" ? (
          <div className="border border-ink p-5 sm:p-8 flex flex-col gap-6">
            <TextField
              label="Pull request URL"
              type="url"
              inputMode="url"
              placeholder="https://github.com/octocat/Hello-World/pull/1"
              value={draft.pr_url}
              onChange={(e) => set({ pr_url: e.target.value })}
              error={error}
              hint="Public repositories only. FeedCode fetches the diff through the GitHub API."
              autoFocus
            />
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            <TextArea
              label={draft.mode === "code" ? "Code" : "Unified diff"}
              rows={18}
              placeholder={draft.mode === "code" ? "def find_customer(name):\n    ..." : "diff --git a/orders.py b/orders.py\n@@ -12,6 +12,8 @@\n ..."}
              value={text}
              onChange={(e) => set(draft.mode === "code" ? { code: e.target.value } : { diff: e.target.value })}
              error={error}
              className="text-[13px] min-h-[22rem]"
              autoFocus
            />
            <div className="flex justify-between label text-mute">
              <span className={over ? "text-ink" : undefined}>
                {m.lines}/{MAX_LINES} lines · {(m.bytes / 1000).toFixed(m.bytes < 1000 ? 2 : 1)}/{MAX_BYTES / 1000} KB
              </span>
              <span>Code is treated as data, never as instructions</span>
            </div>
          </div>
        )}
      </div>

      <aside className="flex flex-col gap-6 lg:border-l lg:border-ink lg:pl-10">
        <Label className="text-mute">Options</Label>
        {draft.mode !== "pr" && (
          <>
            <SelectField label="Language" optional value={draft.language} onChange={(e) => set({ language: e.target.value })}>
              <option value="">Detect automatically</option>
              {LANGUAGES.map((l) => <option key={l} value={l}>{l}</option>)}
            </SelectField>
            <TextField label="File name" optional placeholder="orders.py" value={draft.filename} onChange={(e) => set({ filename: e.target.value })} />
          </>
        )}
        <SelectField label="Project" optional value={draft.project_id} onChange={(e) => set({ project_id: e.target.value })}>
          <option value="">No project</option>
          {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </SelectField>
        <Button type="submit" disabled={busy} className="w-full h-14 mt-2">
          {busy ? "Reviewing…" : "Review code"} <span aria-hidden>→</span>
        </Button>
        <div className="border-t border-rule pt-4 flex flex-col gap-2">
          <Label className="text-mute">Checks</Label>
          <p className="font-mono text-xs leading-5 text-sub">bug · security · performance · style · testing · maintainability</p>
        </div>
      </aside>
    </form>
  );
}

function errorKind(e: unknown): { kind: ReviewErrorKind; message?: string; retryAfter?: number | null } {
  if (e instanceof ApiError) {
    if (e.status === 413) return { kind: "too_large", message: e.message };
    if (e.status === 429) return { kind: "rate_limited", retryAfter: e.retryAfter };
    if (e.status === 0) return { kind: "network" };
    if (e.status >= 500) return { kind: "ai_unavailable" };
    return { kind: "invalid", message: e.message };
  }
  return { kind: "network" };
}

type Phase =
  | { name: "form" }
  | { name: "loading"; startedAt: number }
  | { name: "error"; kind: ReviewErrorKind; message?: string; retryAfter?: number | null };

/** Container: owns the draft, calls the API, and moves to the saved review when done. */
export function NewReviewScreen() {
  const navigate = useNavigate();
  const [draft, setDraft] = useState<Draft>(EMPTY_DRAFT);
  const [projects, setProjects] = useState<Project[]>([]);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [phase, setPhase] = useState<Phase>({ name: "form" });

  useEffect(() => {
    api.projects().then(setProjects).catch(() => setProjects([]));
  }, []);

  const run = async () => {
    const problem = validate(draft);
    setFieldError(problem);
    if (problem) return;
    setPhase({ name: "loading", startedAt: performance.now() });
    try {
      const review = await api.createReview(toInput(draft));
      if (review.status === "failed") {
        setPhase({ name: "error", kind: "ai_unavailable", message: review.error_message ?? undefined });
        return;
      }
      navigate(`/app/reviews/${review.id}`, { state: { review } });
    } catch (e) {
      setPhase({ name: "error", ...errorKind(e) });
    }
  };

  const loadingCode =
    draft.mode === "code" ? draft.code : draft.mode === "diff" ? draft.diff : `GET ${draft.pr_url}\n\nFetching the pull request diff from GitHub…`;

  return (
    <Page>
      <PageTitle index="02 / New review" title={<>Paste code.<span className="text-mute"> Get line‑level comments.</span></>} />
      {phase.name === "loading" ? (
        <ReviewLoading code={loadingCode} filename={draft.filename || (draft.mode === "pr" ? "pull request" : null)} startedAt={phase.startedAt} />
      ) : (
        <div className="flex flex-col gap-8">
          {phase.name === "error" && (
            <ReviewError kind={phase.kind} message={phase.message} retryAfter={phase.retryAfter} onRetry={run} onEdit={() => setPhase({ name: "form" })} />
          )}
          <NewReviewForm draft={draft} projects={projects} error={fieldError} onChange={(d) => { setDraft(d); setFieldError(null); }} onSubmit={run} />
        </div>
      )}
    </Page>
  );
}

/** A saved review, opened from history or right after it finishes. */
export function ReviewDetailScreen() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const passed = (location.state as { review?: Review } | null)?.review;
  const [review, setReview] = useState<Review | null>(passed && String(passed.id) === id ? passed : null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (review && String(review.id) === id) return;
    api.review(Number(id)).then(setReview).catch((e) => setError(e instanceof ApiError ? e : null));
  }, [id, review]);

  const remove = async () => {
    if (!review || !window.confirm(`Delete review ${review.id}? This can't be undone.`)) return;
    await api.deleteReview(review.id);
    navigate("/app/history");
  };

  if (error) {
    return (
      <Page>
        <ReviewError kind={error.status === 404 ? "invalid" : "network"} message={error.status === 404 ? "This review doesn't exist, or it isn't yours." : undefined} onRetry={() => window.location.reload()} />
      </Page>
    );
  }
  if (!review) return <Page><p className="label text-mute" role="status">Loading review…</p></Page>;

  return (
    <Page>
      {review.status === "failed" ? (
        <div className="flex flex-col gap-8">
          <PageTitle index={`Review ${review.id}`} title="This review failed." />
          <ReviewError kind="ai_unavailable" message={review.error_message ?? undefined} onRetry={() => navigate("/app/review")} />
        </div>
      ) : (
        <ReviewResult
          review={review}
          actions={
            <>
              <ButtonLink to="/app/review" variant="ghost">New review</ButtonLink>
              <Button variant="ghost" type="button" onClick={remove}>Delete</Button>
            </>
          }
        />
      )}
    </Page>
  );
}
