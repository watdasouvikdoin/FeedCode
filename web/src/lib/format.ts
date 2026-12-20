import { SEVERITIES, type Comment, type Severity } from "./types";

export const fmtSeconds = (ms: number | null) => (ms == null ? "—" : `${(ms / 1000).toFixed(1)} s`);

export function fmtDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function fmtDateTime(iso: string): string {
  const d = new Date(iso);
  return `${fmtDate(iso)} ${d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`;
}

export const pad = (n: number, width = 2) => String(n).padStart(width, "0");

export function lineRange(c: Pick<Comment, "line_start" | "line_end">): string {
  return c.line_end > c.line_start ? `${c.line_start}–${c.line_end}` : `${c.line_start}`;
}

export function location(c: Comment, fallbackFile: string | null): string {
  const file = c.file_path ?? fallbackFile ?? "input";
  return `${file}:${lineRange(c)}`;
}

/** Highest severity first; used for "worst severity" and for line tints that overlap. */
export function worst(severities: Severity[]): Severity | null {
  for (const s of SEVERITIES) if (severities.includes(s)) return s;
  return null;
}

export function countBy<T extends string>(items: T[]): Record<T, number> {
  const out = {} as Record<T, number>;
  for (const i of items) out[i] = (out[i] ?? 0) + 1;
  return out;
}

export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
