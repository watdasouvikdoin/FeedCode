import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Page, PageTitle } from "../components/Shell";
import { ButtonLink, cx, EmptyState, SelectField, SEV_LABEL, SeveritySquare } from "../components/ui";
import { api } from "../lib/api";
import { fmtDate, fmtSeconds, pad } from "../lib/format";
import { CATEGORIES, SEVERITIES, type Project, type ReviewSummary } from "../lib/types";

export interface HistoryFilters { project_id: string; severity: string; category: string }
export const NO_FILTERS: HistoryFilters = { project_id: "", severity: "", category: "" };

const SOURCE: Record<ReviewSummary["source_type"], string> = { snippet: "Code", diff: "Diff", github_pr: "PR" };

function Worst({ r }: { r: ReviewSummary }) {
  if (r.status === "failed") return <span className="label text-mute">—</span>;
  if (!r.worst_severity) return <span className="label text-mute">Clean</span>;
  return (
    <span className="label inline-flex items-center gap-2">
      <SeveritySquare severity={r.worst_severity} />
      {SEV_LABEL[r.worst_severity]}
    </span>
  );
}

function Status({ r }: { r: ReviewSummary }) {
  return r.status === "failed" ? (
    <span className="label bg-ink text-paper px-1.5 py-1">Failed</span>
  ) : r.status === "pending" ? (
    <span className="label text-mute">Pending</span>
  ) : (
    <span className="label">Done</span>
  );
}

interface Props {
  items: ReviewSummary[];
  total: number;
  projects: Project[];
  filters: HistoryFilters;
  onFilter: (f: HistoryFilters) => void;
  loading?: boolean;
}

export function HistoryView({ items, total, projects, filters, onFilter, loading }: Props) {
  const filtered = Object.values(filters).some(Boolean);
  const projectName = (id: number | null) => projects.find((p) => p.id === id)?.name ?? "—";

  return (
    <>
      <PageTitle
        index="04 / History"
        title={<>Every review,<span className="text-mute"> newest first.</span></>}
        actions={<ButtonLink to="/app/review">New review →</ButtonLink>}
      />
      <div className="grid sm:grid-cols-3 gap-5 border-t border-ink pt-6 mb-8" role="group" aria-label="Filters">
        <SelectField label="Project" value={filters.project_id} onChange={(e) => onFilter({ ...filters, project_id: e.target.value })}>
          <option value="">All projects</option>
          {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </SelectField>
        <SelectField label="Has severity" value={filters.severity} onChange={(e) => onFilter({ ...filters, severity: e.target.value })}>
          <option value="">Any severity</option>
          {SEVERITIES.map((s) => <option key={s} value={s}>{SEV_LABEL[s]}</option>)}
        </SelectField>
        <SelectField label="Has category" value={filters.category} onChange={(e) => onFilter({ ...filters, category: e.target.value })}>
          <option value="">Any category</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </SelectField>
      </div>

      {items.length === 0 && !loading ? (
        filtered ? (
          <EmptyState
            mark="0/0"
            title="Nothing matches these filters."
            body="No saved review has a comment with this combination. Widen a filter or clear them all."
            action={<button type="button" className="label underline underline-offset-4" onClick={() => onFilter(NO_FILTERS)}>Clear filters</button>}
          />
        ) : (
          <EmptyState
            mark="000"
            title="No reviews yet."
            body="Paste a snippet, a diff or a public pull request link. Every review you run is saved here with its comments."
            action={<ButtonLink to="/app/review">Run your first review →</ButtonLink>}
          />
        )
      ) : (
        <>
          <div className="flex justify-between label text-mute mb-3">
            <span aria-live="polite">{loading ? "Loading…" : `${total} ${total === 1 ? "review" : "reviews"}`}</span>
            <span className="hidden sm:inline">Select a row to open it</span>
          </div>
          {/* Desktop: a real table. */}
          <table className="hidden md:table w-full border-collapse border-y border-ink text-left">
            <thead>
              <tr className="border-b border-ink">
                {["#", "File", "Project", "Source", "Date", "Issues", "Worst", "Time", "Status"].map((h, i) => (
                  <th key={h} scope="col" className={cx("label font-normal text-mute py-3 px-3 first:pl-0", (i === 5 || i === 7) && "text-right")}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id} className="border-b border-rule last:border-0 hover:bg-wash transition-colors duration-100 relative">
                  <td className="font-mono text-xs text-mute py-4 px-3 pl-0 tabular-nums">{pad(r.id, 3)}</td>
                  <td className="py-4 px-3 font-mono text-sm">
                    <Link to={`/app/reviews/${r.id}`} className="after:absolute after:inset-0 hover:underline underline-offset-4">
                      {r.filename ?? "Untitled input"}
                    </Link>
                  </td>
                  <td className="py-4 px-3 text-sm text-sub">{projectName(r.project_id)}</td>
                  <td className="py-4 px-3 label">{SOURCE[r.source_type]}</td>
                  <td className="py-4 px-3 font-mono text-xs">{fmtDate(r.created_at)}</td>
                  <td className="py-4 px-3 font-mono text-sm text-right tabular-nums">{r.status === "failed" ? "—" : pad(r.comment_count)}</td>
                  <td className="py-4 px-3"><Worst r={r} /></td>
                  <td className="py-4 px-3 font-mono text-xs text-right text-sub tabular-nums">{fmtSeconds(r.latency_ms)}</td>
                  <td className="py-4 px-3"><Status r={r} /></td>
                </tr>
              ))}
            </tbody>
          </table>
          {/* Mobile: one block per review. */}
          <ul className="md:hidden border-t border-ink">
            {items.map((r) => (
              <li key={r.id} className="border-b border-ink">
                <Link to={`/app/reviews/${r.id}`} className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-3 py-4 hover:bg-wash">
                  <span className="font-mono text-sm truncate">{r.filename ?? "Untitled input"}</span>
                  <Status r={r} />
                  <span className="label text-mute">{fmtDate(r.created_at)} · {SOURCE[r.source_type]} · {projectName(r.project_id)}</span>
                  <span className="font-mono text-sm tabular-nums text-right">{r.status === "failed" ? "—" : pad(r.comment_count)}</span>
                  <span className="col-span-2"><Worst r={r} /></span>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

export function HistoryScreen() {
  const [params] = useSearchParams();
  const [filters, setFilters] = useState<HistoryFilters>({ ...NO_FILTERS, project_id: params.get("project") ?? "" });
  const [projects, setProjects] = useState<Project[]>([]);
  const [page, setPage] = useState<{ items: ReviewSummary[]; total: number } | null>(null);

  useEffect(() => {
    api.projects().then(setProjects).catch(() => setProjects([]));
  }, []);

  useEffect(() => {
    let live = true;
    api
      .reviews({ project_id: filters.project_id ? Number(filters.project_id) : undefined, severity: filters.severity, category: filters.category, limit: 100 })
      .then((p) => live && setPage(p))
      .catch(() => live && setPage({ items: [], total: 0 }));
    return () => { live = false; };
  }, [filters]);

  return (
    <Page>
      <HistoryView items={page?.items ?? []} total={page?.total ?? 0} projects={projects} filters={filters} onFilter={setFilters} loading={!page} />
    </Page>
  );
}
