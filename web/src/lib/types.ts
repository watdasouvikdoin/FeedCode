// Mirrors the FastAPI schemas in app/schemas/. Keep in sync when the API changes.
export type Severity = "critical" | "major" | "minor" | "info";
export type Category = "bug" | "security" | "performance" | "style" | "testing" | "maintainability";
export type SourceType = "snippet" | "diff" | "github_pr";
export type ReviewStatus = "pending" | "completed" | "failed";

export const SEVERITIES: Severity[] = ["critical", "major", "minor", "info"];
export const CATEGORIES: Category[] = ["bug", "security", "performance", "style", "testing", "maintainability"];

export interface User { id: number; email: string; created_at: string }
export interface Token { access_token: string; token_type: string; expires_in: number }
export interface Project { id: number; name: string; created_at: string }

export interface Comment {
  id: number;
  file_path: string | null;
  line_start: number;
  line_end: number;
  severity: Severity;
  category: Category;
  message: string;
  suggestion: string | null;
}

export interface ReviewSummary {
  id: number;
  project_id: number | null;
  source_type: SourceType;
  language: string | null;
  filename: string | null;
  status: ReviewStatus;
  summary: string | null;
  model_name: string | null;
  latency_ms: number | null;
  created_at: string;
  comment_count: number;
  worst_severity: Severity | null;
}

export interface Review extends ReviewSummary {
  source_url: string | null;
  input_text: string;
  input_truncated: boolean;
  error_message: string | null;
  comments: Comment[];
}

export interface ReviewPage { items: ReviewSummary[]; total: number; limit: number; offset: number }

export interface Stats {
  total_reviews: number;
  total_comments: number;
  by_severity: Record<Severity, number>;
  by_category: Record<Category, number>;
  top_categories: { category: Category; count: number }[];
}

export type ReviewInput =
  | { mode: "code"; code: string; language?: string; filename?: string; project_id?: number }
  | { mode: "diff"; diff: string; language?: string; filename?: string; project_id?: number }
  | { mode: "pr"; pr_url: string; project_id?: number };
