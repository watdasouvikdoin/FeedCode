import { useEffect, useState, type ReactNode } from "react";
import { countBy, fmtDateTime, fmtSeconds, location, pad, plural } from "../lib/format";
import { SEVERITIES, type Comment, type Review, type Severity } from "../lib/types";
import { CodeView } from "./CodeView";
import { cx, Label, Notice, SEV_BG, SEV_LABEL, SeverityBadge, SeveritySquare } from "./ui";

/* ---------- Comment card ---------- */

export function CommentCard({ comment, index, file, active, onSelect }: { comment: Comment; index: number; file: string | null; active: boolean; onSelect?: () => void }) {
  return (
    <li id={`C${comment.id}`} className="card-in scroll-mt-24" style={{ ["--i" as string]: index }}>
      <article
        className={cx(
          "group grid grid-cols-[2.25rem_1fr] sm:grid-cols-[4rem_1fr] border-b border-ink transition-colors duration-100",
          active ? "bg-wash" : "bg-paper hover:bg-wash",
        )}
        aria-current={active || undefined}
      >
        <div className="relative border-r border-ink py-4 flex justify-center">
          <span aria-hidden className={cx("absolute left-0 top-0 bottom-0 w-1", SEV_BG[comment.severity])} />
          <span className="font-mono text-sm tabular-nums text-mute group-hover:text-ink">{pad(index + 1)}</span>
        </div>
        <div className="p-3.5 sm:p-5 flex flex-col gap-3 min-w-0">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <SeverityBadge severity={comment.severity} />
            <Label>{comment.category}</Label>
            <button
              type="button"
              onClick={onSelect}
              className="font-mono text-xs text-sub hover:text-ink underline underline-offset-4 decoration-rule hover:decoration-ink ml-auto"
              aria-label={`Show ${location(comment, file)} in code`}
            >
              {location(comment, file)}
            </button>
          </div>
          <p className="leading-relaxed text-[15px]">{comment.message}</p>
          {comment.suggestion && (
            <div className="border-t border-rule pt-3">
              <Label className="text-mute block mb-2">Suggested fix</Label>
              <pre className="font-mono text-[12.5px] leading-5 bg-wash border-l-2 border-ink px-3 py-2 whitespace-pre-wrap [overflow-wrap:anywhere] sm:[overflow-wrap:break-word]">{comment.suggestion}</pre>
            </div>
          )}
        </div>
      </article>
    </li>
  );
}

/* ---------- Header: count, severity strip, summary, meta ---------- */

export function SeverityStrip({ counts, className }: { counts: Partial<Record<Severity, number>>; className?: string }) {
  return (
    <dl className={cx("grid grid-cols-2 sm:grid-cols-4 border-y border-ink", className)}>
      {SEVERITIES.map((s, i) => (
        <div key={s} className={cx("py-3 px-3 sm:px-4 flex flex-col gap-2", i % 2 === 1 && "border-l border-ink", i >= 2 && "border-t sm:border-t-0 border-ink", i === 2 && "sm:border-l")}>
          <dt className="label flex items-center gap-2">
            <SeveritySquare severity={s} />
            {SEV_LABEL[s]}
          </dt>
          <dd className={cx("font-mono text-2xl sm:text-3xl tabular-nums", !counts[s] && "text-mute")}>{pad(counts[s] ?? 0)}</dd>
        </div>
      ))}
    </dl>
  );
}

export function ReviewHeader({ review, actions }: { review: Review; actions?: ReactNode }) {
  const counts = countBy(review.comments.map((c) => c.severity));
  const n = review.comments.length;
  return (
    <header className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <Label className="text-mute">Review {pad(review.id, 3)}</Label>
        <span className="font-mono text-xs">{review.filename ?? "Untitled input"}</span>
        {review.language && <Label className="text-mute">{review.language}</Label>}
        {review.source_url && (
          <a href={review.source_url} className="label underline underline-offset-4" target="_blank" rel="noreferrer">
            Open pull request ↗
          </a>
        )}
        {actions && <div className="w-full sm:w-auto sm:ml-auto flex gap-6">{actions}</div>}
      </div>
      <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-2 gap-6 lg:gap-12 items-end">
        <h1 className="text-headline font-medium">
          {n === 0 ? "Looks clean." : plural(n, "issue")}
          {n > 0 && <span className="text-mute"> found.</span>}
        </h1>
        <p className="text-sub leading-relaxed max-w-xl">{review.summary}</p>
      </div>
      <SeverityStrip counts={counts} />
      <dl className="flex flex-wrap gap-x-8 gap-y-2">
        {[
          ["Model", review.model_name ?? "—"],
          ["Time", fmtSeconds(review.latency_ms)],
          ["Reviewed", fmtDateTime(review.created_at)],
          ...(review.input_truncated ? [["Note", "Stored copy truncated"]] : []),
        ].map(([k, v]) => (
          <div key={k} className="flex gap-3 items-baseline">
            <dt className="label text-mute">{k}</dt>
            <dd className="font-mono text-sm">{v}</dd>
          </div>
        ))}
      </dl>
    </header>
  );
}

/* ---------- Result: two panels ---------- */

const scrollBehavior = (): ScrollBehavior =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";

export function ReviewResult({ review, actions }: { review: Review; actions?: ReactNode }) {
  const [activeId, setActiveId] = useState<number | null>(review.comments[0]?.id ?? null);

  const select = (c: Comment) => {
    setActiveId(c.id);
    document.getElementById(`L${c.line_start}`)?.scrollIntoView({ block: "center", behavior: scrollBehavior() });
  };
  const selectLine = (line: number) => {
    const hit = review.comments.find((c) => line >= c.line_start && line <= c.line_end);
    if (!hit) return;
    setActiveId(hit.id);
    document.getElementById(`C${hit.id}`)?.scrollIntoView({ block: "nearest", behavior: scrollBehavior() });
  };

  return (
    <div className="flex flex-col gap-10">
      <ReviewHeader review={review} actions={actions} />
      {review.comments.length === 0 ? (
        <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] gap-8 lg:gap-10 items-start">
          <CodeView code={review.input_text} filename={review.filename} />
          <div className="border border-ink p-6 sm:p-8 flex flex-col gap-4">
            <span className="font-mono text-6xl leading-none" aria-hidden>0</span>
            <p className="text-xl font-medium">No findings at any severity.</p>
            <p className="text-sub text-sm leading-relaxed">
              The model checked bugs, security, performance, style, testing and maintainability and flagged nothing. It can still miss things, so treat this as a second opinion, not a guarantee.
            </p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] gap-8 lg:gap-10 items-start">
          <div className="order-2 lg:order-1 lg:sticky lg:top-20">
            <CodeView code={review.input_text} filename={review.filename} comments={review.comments} activeId={activeId} onLineClick={selectLine} />
          </div>
          <section className="order-1 lg:order-2" aria-label="Comments">
            <div className="flex items-baseline justify-between border-b border-ink pb-3">
              <h2 className="label">Comments</h2>
              <span className="label text-mute">Sorted by severity</span>
            </div>
            <ol className="border-l border-r border-ink">
              {review.comments.map((c, i) => (
                <CommentCard key={c.id} comment={c} index={i} file={review.filename} active={c.id === activeId} onSelect={() => select(c)} />
              ))}
            </ol>
          </section>
        </div>
      )}
    </div>
  );
}

/* ---------- Loading: scan readout ---------- */

/**
 * The API reviews synchronously, so there is no real progress to report. The scan moves at the
 * pace of an average review (~3.4 s) and holds on the last line until the response arrives.
 */
export function ReviewLoading({ code, filename, startedAt, fixedLine }: { code: string; filename?: string | null; startedAt?: number; fixedLine?: number }) {
  const total = code.replace(/\n$/, "").split("\n").length;
  const [line, setLine] = useState(fixedLine ?? 1);
  useEffect(() => {
    if (fixedLine) return;
    const start = startedAt ?? performance.now();
    const id = window.setInterval(() => {
      const t = (performance.now() - start) / 3400;
      setLine(Math.min(total, Math.max(1, Math.round(t * total))));
    }, 60);
    return () => window.clearInterval(id);
  }, [fixedLine, startedAt, total]);

  const steps = ["Parse input", "Ask the model", "Validate lines", "Rank findings"];
  // Hold on the last step while waiting for the response.
  const progress = Math.min((line / total) * steps.length, steps.length - 0.01);
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)] gap-8 lg:gap-10 items-start" aria-busy="true">
      <div className="order-2 lg:order-1">
        <CodeView code={code} filename={filename} scanning={{ line }} />
      </div>
      <div className="order-1 lg:order-2 lg:sticky lg:top-20 flex flex-col gap-8">
        <div className="flex flex-col gap-4">
          <p className="flex gap-3 items-baseline"><Label className="text-mute">Reviewing</Label><span className="font-mono text-xs">{filename ?? "input"}</span></p>
          <p className="font-mono text-[clamp(4rem,10vw,9rem)] leading-none tracking-[-0.06em] tabular-nums pb-2" aria-hidden>
            {pad(line)}<span className="text-mute">/{pad(total)}</span>
          </p>
          <p role="status" className="font-mono text-sm">
            analyzing line {line}/{total}
            <span className="inline-block w-2 h-4 bg-ink align-[-2px] ml-1 animate-pulse" aria-hidden />
          </p>
        </div>
        <ol className="border-t border-ink">
          {steps.map((step, i) => {
            const done = progress >= i + 1;
            const current = !done && progress > i;
            return (
              <li key={step} className={cx("grid grid-cols-[3rem_1fr_auto] items-center h-12 border-b border-ink px-3 transition-colors duration-100", current && "bg-ink text-paper")}>
                <span className="font-mono text-xs opacity-70">{pad(i + 1)}</span>
                <span className="label">{step}</span>
                <span className="label">{done ? "Done" : current ? "Now" : ""}</span>
              </li>
            );
          })}
        </ol>
        <p className="text-sm text-sub leading-relaxed max-w-md">Most reviews take 2 to 6 seconds. Keep this tab open; the result is saved to your history either way.</p>
      </div>
    </div>
  );
}

/* ---------- Errors ---------- */

export type ReviewErrorKind = "too_large" | "rate_limited" | "ai_unavailable" | "invalid" | "network";

export function ReviewError({ kind, message, retryAfter, onRetry, onEdit }: { kind: ReviewErrorKind; message?: string; retryAfter?: number | null; onRetry?: () => void; onEdit?: () => void }) {
  const [left, setLeft] = useState(retryAfter ?? 0);
  useEffect(() => {
    if (kind !== "rate_limited" || !retryAfter) return;
    setLeft(retryAfter);
    const id = window.setInterval(() => setLeft((s) => Math.max(0, s - 1)), 1000);
    return () => window.clearInterval(id);
  }, [kind, retryAfter]);

  const edit = onEdit && <button type="button" onClick={onEdit} className="label underline underline-offset-4">Edit input</button>;
  const retry = (disabled = false) =>
    onRetry && (
      <button type="button" onClick={onRetry} disabled={disabled} className="label bg-ink text-paper border border-ink px-4 h-10 hover:bg-paper hover:text-ink transition-colors duration-100 disabled:opacity-40 disabled:cursor-not-allowed">
        Try again
      </button>
    );

  switch (kind) {
    case "too_large":
      return (
        <Notice code="413 · Too large" title="This input is over the review limit." actions={edit}>
          {message ?? "Reviews take up to 500 lines or 40 KB."} Split the file, or paste only the part that changed.
        </Notice>
      );
    case "rate_limited":
      return (
        <Notice
          code="429 · Rate limit"
          title={left > 0 ? `Try again in ${left} seconds.` : "You can try again now."}
          actions={retry(left > 0)}
        >
          Each account gets a few reviews per minute so the free model quota lasts. Your input is still here.
        </Notice>
      );
    case "ai_unavailable":
      return (
        <Notice code="502 · Model down" title="The AI reviewer didn't answer." actions={<>{retry()}{edit}</>}>
          {message ?? "Gemini is busy or unreachable right now."} The attempt is saved as failed in your history, and your input is still here.
        </Notice>
      );
    case "network":
      return (
        <Notice code="Offline" title="Can't reach the FeedCode API." actions={retry()}>
          The free server sleeps when idle and can take about 50 seconds to wake. Wait a moment, then try again.
        </Notice>
      );
    default:
      return <Notice code="422 · Invalid" title={message ?? "This input can't be reviewed."} actions={edit} />;
  }
}
