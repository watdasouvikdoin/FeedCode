import { Fragment, useMemo, type ReactNode } from "react";
import { worst } from "../lib/format";
import type { Comment, Severity } from "../lib/types";
import { cx, SEV_BG, SEV_TINT } from "./ui";

/*
 * Monochrome code view in the style of a printed diff. Lines a comment points at get a
 * severity tint and a 4px gutter marker; the active comment's lines get an ink outline.
 */

const KEYWORDS = new Set(
  ("def class return if elif else for while in not and or import from as try except finally raise with " +
    "lambda yield async await pass break continue None True False is " +
    "function const let var new this public private protected static void final throws interface extends implements null undefined true false export default")
    .split(" "),
);

const TOKEN = /(#.*$|\/\/.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`)|(\b[A-Za-z_][A-Za-z0-9_]*\b)|(\b\d+(?:\.\d+)?\b)/g;

function highlight(line: string): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of line.matchAll(TOKEN)) {
    const i = m.index ?? 0;
    if (i > last) out.push(line.slice(last, i));
    const [text, comment, str, word, num] = m;
    if (comment) out.push(<span key={i} className="text-mute italic">{text}</span>);
    else if (str) out.push(<span key={i} className="text-sub">{text}</span>);
    else if (word && KEYWORDS.has(word)) out.push(<span key={i} className="font-medium">{text}</span>);
    else if (num) out.push(<span key={i} className="text-sub">{text}</span>);
    else out.push(text);
    last = i + text.length;
  }
  if (last < line.length) out.push(line.slice(last));
  return out;
}

export function lineSeverities(comments: Comment[]): Map<number, Severity> {
  const byLine = new Map<number, Severity[]>();
  for (const c of comments) {
    for (let n = c.line_start; n <= c.line_end; n++) byLine.set(n, [...(byLine.get(n) ?? []), c.severity]);
  }
  const out = new Map<number, Severity>();
  for (const [n, list] of byLine) out.set(n, worst(list)!);
  return out;
}

interface Props {
  code: string;
  filename?: string | null;
  comments?: Comment[];
  activeId?: number | null;
  onLineClick?: (line: number) => void;
  /** Loading mode: a scanning rule moves down and the readout counts lines. */
  scanning?: { line: number } | null;
  /** Number of the first line, for excerpts. */
  firstLine?: number;
  className?: string;
}

export function CodeView({ code, filename, comments = [], activeId = null, onLineClick, scanning = null, firstLine = 1, className }: Props) {
  const lines = useMemo(() => code.replace(/\n$/, "").split("\n"), [code]);
  const marks = useMemo(() => lineSeverities(comments), [comments]);
  const active = comments.find((c) => c.id === activeId) ?? null;
  const width = String(lines.length + firstLine - 1).length;

  return (
    <figure className={cx("border border-ink bg-paper", className)}>
      <figcaption className="flex items-center justify-between gap-4 border-b border-ink px-4 h-10">
        <span className="font-mono text-xs truncate">{filename ?? "input"}</span>
        <span className="label text-mute shrink-0">
          {scanning ? "Scanning" : firstLine > 1 ? `Lines ${firstLine}–${firstLine + lines.length - 1}` : `${lines.length} lines`}
        </span>
      </figcaption>
      <div className="relative overflow-x-auto" tabIndex={0} role="region" aria-label={`Code of ${filename ?? "input"}, scrolls sideways`}>
        <pre className="font-mono text-[13px] leading-6 py-3 min-w-max" aria-label={`Source of ${filename ?? "input"}`}>
          {lines.map((text, idx) => {
            const n = idx + firstLine;
            const sev = marks.get(n);
            const scanned = scanning && n <= scanning.line;
            return (
              <Fragment key={n}>
                <div
                  id={`L${n}`}
                  data-line={n}
                  onClick={onLineClick && sev ? () => onLineClick(n) : undefined}
                  className={cx(
                    "grid grid-cols-[4px_auto_1fr] scroll-mt-24",
                    sev && SEV_TINT[sev],
                    sev && onLineClick && "cursor-pointer",
                    scanning && !scanned && "text-mute",
                  )}
                >
                  <span aria-hidden className={cx("h-full", sev ? SEV_BG[sev] : "")} />
                  <span aria-hidden className={cx("select-none text-right pr-4 tabular-nums", sev ? "text-ink" : "text-mute")} style={{ width: `calc(${width}ch + 1.75rem)` }}>
                    {n}
                  </span>
                  <span className="pr-6 whitespace-pre">{text ? highlight(text) : " "}</span>
                </div>
              </Fragment>
            );
          })}
        </pre>
        {active && !scanning && active.line_end >= firstLine && active.line_start < firstLine + lines.length && (
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 border-2 border-ink"
            style={{
              top: `calc(0.75rem + ${(Math.max(active.line_start, firstLine) - firstLine) * 24}px)`,
              height: `${(Math.min(active.line_end, firstLine + lines.length - 1) - Math.max(active.line_start, firstLine) + 1) * 24}px`,
            }}
          />
        )}
        {scanning && (
          <div
            aria-hidden
            className="scan-line pointer-events-none absolute inset-x-0 top-3 h-6 border-y border-ink bg-ink/5 transition-transform duration-100 ease-linear"
            style={{ transform: `translateY(${(scanning.line - 1) * 24}px)` }}
          />
        )}
      </div>
    </figure>
  );
}
