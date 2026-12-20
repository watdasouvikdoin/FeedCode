import { useEffect, useState, type ReactNode } from "react";
import { Page, PageTitle } from "../components/Shell";
import { ButtonLink, cx, EmptyState, SectionHead, SEV_BG, SEV_LABEL } from "../components/ui";
import { api } from "../lib/api";
import { pad } from "../lib/format";
import { CATEGORIES, SEVERITIES, type Category, type Stats } from "../lib/types";

/** What each category usually means in practice, for the "most common" list. */
const CATEGORY_NOTE: Record<Category, string> = {
  bug: "Wrong results, crashes, unhandled edge cases",
  security: "Injection, secrets in code, unsafe input handling",
  performance: "Repeated queries, wasted loops, needless allocations",
  style: "Naming, formatting and readability",
  testing: "Untested branches and missing assertions",
  maintainability: "Hard-coded values, duplication, tangled code",
};

function pct(n: number, total: number) {
  return total ? Math.round((n / total) * 100) : 0;
}

/** Hand-drawn horizontal bar: label, track, mono value. No chart library. */
function Bar({ label, value, max, total, fill }: { label: ReactNode; value: number; max: number; total: number; fill: string }) {
  const w = max ? (value / max) * 100 : 0;
  return (
    <div className="grid grid-cols-[7.5rem_1fr_4.5rem] sm:grid-cols-[9rem_1fr_6rem] items-center gap-4 py-3 border-b border-rule last:border-0">
      <span className="label flex items-center gap-2">{label}</span>
      <div className="h-6 relative" role="presentation">
        <div className="absolute inset-y-0 left-0 border-r border-dashed border-rule w-full" />
        <div className={cx("absolute inset-y-0 left-0", fill)} style={{ width: `${Math.max(w, value ? 1.5 : 0)}%` }} />
      </div>
      <span className="font-mono text-sm tabular-nums text-right">
        {pad(value)} <span className="text-mute">· {pct(value, total)}%</span>
      </span>
    </div>
  );
}

export function StatsView({ stats }: { stats: Stats }) {
  if (stats.total_reviews === 0) {
    return (
      <>
        <PageTitle index="05 / Stats" title="No numbers yet." />
        <EmptyState
          mark="0.0"
          title="Stats start with your first review."
          body="Counts by severity and category, and the problems that come up most, appear here once you have reviewed some code."
          action={<ButtonLink to="/app/review">Run a review →</ButtonLink>}
        />
      </>
    );
  }

  const sevMax = Math.max(...SEVERITIES.map((s) => stats.by_severity[s] ?? 0));
  const catMax = Math.max(...CATEGORIES.map((c) => stats.by_category[c] ?? 0));
  const perReview = stats.total_comments / stats.total_reviews;
  const blocking = (stats.by_severity.critical ?? 0) + (stats.by_severity.major ?? 0);

  return (
    <>
      <PageTitle index="05 / Stats" title={<>What your code<span className="text-mute"> keeps getting wrong.</span></>} />

      <dl className="grid grid-cols-2 lg:grid-cols-4 border-y border-ink mb-16">
        {[
          ["Reviews", pad(stats.total_reviews)],
          ["Issues found", pad(stats.total_comments)],
          ["Per review", perReview.toFixed(1)],
          ["Critical + major", `${pct(blocking, stats.total_comments)}%`],
        ].map(([k, v], i) => (
          <div key={k} className={cx("py-6 pr-4 flex flex-col gap-4", i % 2 === 1 && "border-l border-ink pl-4 sm:pl-6", i >= 2 && "border-t lg:border-t-0 border-ink", i === 2 && "lg:border-l lg:pl-6")}>
            <dt className="label text-mute">{k}</dt>
            <dd className="font-mono text-[clamp(2.5rem,6vw,5rem)] leading-none tracking-tight tabular-nums">{v}</dd>
          </div>
        ))}
      </dl>

      <div className="grid lg:grid-cols-2 gap-x-16 gap-y-14 mb-16">
        <section>
          <SectionHead index="A" title="Issues by severity" aside={`${stats.total_comments} total`} />
          <div className="mt-4">
            {SEVERITIES.map((s) => (
              <Bar
                key={s}
                label={<><span aria-hidden className={cx("size-2.5 inline-block", SEV_BG[s])} />{SEV_LABEL[s]}</>}
                value={stats.by_severity[s] ?? 0}
                max={sevMax}
                total={stats.total_comments}
                fill={SEV_BG[s]}
              />
            ))}
          </div>
        </section>
        <section>
          <SectionHead index="B" title="Issues by category" aside={`${stats.total_comments} total`} />
          <div className="mt-4">
            {[...CATEGORIES]
              .sort((a, b) => (stats.by_category[b] ?? 0) - (stats.by_category[a] ?? 0))
              .map((c) => (
                <Bar key={c} label={c} value={stats.by_category[c] ?? 0} max={catMax} total={stats.total_comments} fill="bg-ink" />
              ))}
          </div>
        </section>
      </div>

      <section>
        <SectionHead index="C" title="Most common problem types" />
        <ol className="mt-2">
          {stats.top_categories.map((t, i) => (
            <li key={t.category} className="grid grid-cols-[3rem_1fr_auto] sm:grid-cols-[5rem_1fr_1.5fr_auto] items-baseline gap-4 py-5 border-b border-ink">
              <span className="font-mono text-mute tabular-nums">{pad(i + 1)}</span>
              <span className="text-2xl sm:text-4xl font-medium tracking-tight capitalize">{t.category}</span>
              <span className="hidden sm:block text-sub text-sm">{CATEGORY_NOTE[t.category]}</span>
              <span className="font-mono text-lg tabular-nums">{pad(t.count)}</span>
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}

export function StatsScreen() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api.stats().then(setStats).catch(() => setFailed(true));
  }, []);
  return (
    <Page>
      {stats ? <StatsView stats={stats} /> : <p className="label text-mute" role="status">{failed ? "Couldn't load stats. Refresh to try again." : "Loading stats…"}</p>}
    </Page>
  );
}
