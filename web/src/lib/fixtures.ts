// Realistic fixture data for /states and screenshots. Never shown as real results.
import type { Comment, Project, Review, ReviewSummary, Stats } from "./types";

export const FIXTURE_CODE = "import sqlite3\nimport time\n\nDB_PATH = \"shop.db\"\nTAX_RATE = 0.18\n\n\ndef get_connection():\n    return sqlite3.connect(DB_PATH)\n\n\ndef find_customer(name):\n    conn = get_connection()\n    cursor = conn.execute(\n        f\"SELECT id, email FROM customers WHERE name = '{name}'\"\n    )\n    return cursor.fetchone()\n\n\ndef order_total(order_ids):\n    total = 0\n    for order_id in order_ids:\n        conn = get_connection()\n        row = conn.execute(\n            \"SELECT amount FROM orders WHERE id = ?\", (order_id,)\n        ).fetchone()\n        total += row[0]\n    return total * (1 + TAX_RATE)\n\n\ndef apply_discount(total, code):\n    if code == \"WELCOME10\":\n        return total * 0.9\n    if code == \"STAFF\":\n        return total * 0.5\n    return total\n\n\ndef retry(fn, attempts=3):\n    for _ in range(attempts):\n        try:\n            return fn()\n        except Exception:\n            time.sleep(1)\n";

export const FIXTURE_COMMENTS: Comment[] = [
  {
    id: 1, file_path: "orders.py", line_start: 14, line_end: 15, severity: "critical", category: "security",
    message: "The customer name is formatted straight into the SQL string, so a crafted name can read or drop any table.",
    suggestion: 'conn.execute("SELECT id, email FROM customers WHERE name = ?", (name,))',
  },
  {
    id: 2, file_path: "orders.py", line_start: 22, line_end: 26, severity: "major", category: "performance",
    message: "Opens a new connection and runs one query per order. 500 orders means 500 round trips.",
    suggestion: 'rows = conn.execute(f"SELECT amount FROM orders WHERE id IN ({marks})", order_ids)',
  },
  {
    id: 3, file_path: "orders.py", line_start: 27, line_end: 27, severity: "major", category: "bug",
    message: "fetchone() returns None for an unknown order id, so row[0] raises TypeError mid-total.",
    suggestion: "if row is None:\n    raise KeyError(f\"order {order_id} not found\")",
  },
  {
    id: 4, file_path: "orders.py", line_start: 31, line_end: 36, severity: "minor", category: "testing",
    message: "apply_discount has no tests. The STAFF branch halves the total and nothing checks it.",
    suggestion: '@pytest.mark.parametrize("code, expected", [("WELCOME10", 90), ("STAFF", 50), ("NOPE", 100)])',
  },
  {
    id: 5, file_path: "orders.py", line_start: 43, line_end: 44, severity: "minor", category: "bug",
    message: "Every exception is swallowed. After the last attempt retry() returns None and the caller never learns why.",
    suggestion: "except (TimeoutError, ConnectionError):\n    time.sleep(1)\nraise RuntimeError(\"retry exhausted\")",
  },
  {
    id: 6, file_path: "orders.py", line_start: 5, line_end: 5, severity: "info", category: "maintainability",
    message: "TAX_RATE is hard-coded. Reading it from settings lets the rate change without a deploy.",
    suggestion: 'TAX_RATE = float(os.environ.get("TAX_RATE", "0.18"))',
  },
];

export const FIXTURE_REVIEW: Review = {
  id: 128, project_id: 1, source_type: "snippet", language: "python", filename: "orders.py",
  status: "completed",
  summary: "Found 6 issues: 1 critical, 2 major, 2 minor, 1 info. find_customer is open to SQL injection, and order_total runs one query per order and crashes on unknown ids.",
  model_name: "gemini-3.5-flash-lite", latency_ms: 2870, created_at: "2026-12-21T09:42:00Z", comment_count: 6, worst_severity: "critical",
  source_url: null, input_text: FIXTURE_CODE, input_truncated: false, error_message: null,
  comments: FIXTURE_COMMENTS,
};

export const FIXTURE_CLEAN_REVIEW: Review = {
  ...FIXTURE_REVIEW, id: 129, filename: "slugify.py", comment_count: 0, worst_severity: null, comments: [], latency_ms: 1940,
  summary: "No issues found. The function is small, handles empty input and has a clear name.",
  input_text: "import re\n\n\ndef slugify(title: str) -> str:\n    \"\"\"Lowercase, keep letters and digits, join words with hyphens.\"\"\"\n    words = re.findall(r\"[a-z0-9]+\", title.lower())\n    return \"-\".join(words)\n",
};

export const FIXTURE_PROJECTS: Project[] = [
  { id: 1, name: "payments-service", created_at: "2026-12-14T10:00:00Z" },
  { id: 2, name: "storefront-web", created_at: "2026-12-16T15:20:00Z" },
  { id: 3, name: "data-pipeline", created_at: "2026-12-19T08:05:00Z" },
];

const s = (id: number, filename: string, project_id: number | null, count: number, worst_severity: ReviewSummary["worst_severity"], status: ReviewSummary["status"], created_at: string, source_type: ReviewSummary["source_type"] = "snippet", latency_ms: number | null = 3100): ReviewSummary => ({
  id, filename, project_id, comment_count: count, worst_severity, status, created_at, source_type, latency_ms,
  language: filename.split(".").pop() ?? null, summary: null, model_name: "gemini-3.5-flash-lite",
});

export const FIXTURE_HISTORY: ReviewSummary[] = [
  s(128, "orders.py", 1, 6, "critical", "completed", "2026-12-21T09:42:00Z", "snippet", 2870),
  s(127, "octocat/Hello-World#1", null, 1, "minor", "completed", "2026-12-21T09:10:00Z", "github_pr", 1750),
  s(126, "cart.js", 2, 3, "major", "completed", "2026-12-20T18:31:00Z", "diff", 3920),
  s(125, "ReportExporter.java", 3, 4, "critical", "completed", "2026-12-20T16:02:00Z", "snippet", 5210),
  s(124, "slugify.py", null, 0, null, "completed", "2026-12-20T11:47:00Z", "snippet", 1940),
  s(123, "checkout.ts", 2, 0, null, "failed", "2026-12-19T21:15:00Z", "snippet", null),
  s(122, "etl_jobs.py", 3, 2, "info", "completed", "2026-12-19T09:30:00Z", "diff", 4400),
];


export const FIXTURE_STATS: Stats = {
  total_reviews: 24,
  total_comments: 71,
  by_severity: { critical: 6, major: 19, minor: 31, info: 15 },
  by_category: { bug: 22, security: 9, performance: 11, style: 12, testing: 8, maintainability: 9 },
  top_categories: [
    { category: "bug", count: 22 }, { category: "style", count: 12 }, { category: "performance", count: 11 },
    { category: "security", count: 9 }, { category: "maintainability", count: 9 },
  ],
};
