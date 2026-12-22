import { useId, type AnchorHTMLAttributes, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { Link, type LinkProps } from "react-router";
import type { Severity } from "../lib/types";

const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");
export { cx };

/* ---------- Buttons ---------- */

type Variant = "primary" | "secondary" | "ghost";

const BUTTON_BASE =
  "inline-flex items-center justify-center gap-3 h-12 px-6 border font-mono text-label uppercase tracking-[0.08em] transition-colors duration-100 select-none disabled:cursor-not-allowed disabled:opacity-40";
const BUTTON_VARIANT: Record<Variant, string> = {
  primary: "bg-ink text-paper border-ink hover:bg-paper hover:text-ink",
  secondary: "bg-paper text-ink border-ink hover:bg-ink hover:text-paper",
  ghost: "bg-transparent text-ink border-transparent underline underline-offset-4 decoration-1 hover:decoration-2 px-0 h-auto",
};

export function Button({ variant = "primary", className, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button className={cx(BUTTON_BASE, BUTTON_VARIANT[variant], className)} {...rest} />;
}

export function ButtonLink({ variant = "primary", className, ...rest }: LinkProps & { variant?: Variant }) {
  return <Link className={cx(BUTTON_BASE, BUTTON_VARIANT[variant], className)} {...rest} />;
}

/** A button-styled link to a place on the same page, such as "#pull-requests". */
export function ButtonAnchor({ variant = "primary", className, ...rest }: AnchorHTMLAttributes<HTMLAnchorElement> & { variant?: Variant }) {
  return <a className={cx(BUTTON_BASE, BUTTON_VARIANT[variant], className)} {...rest} />;
}

/** Inline text link: underlined, ink only. */
export function TextLink({ className, ...rest }: LinkProps) {
  return <Link className={cx("underline underline-offset-4 decoration-1 hover:decoration-2", className)} {...rest} />;
}

/* ---------- Type ---------- */

export function Label({ children, className, as: Tag = "span" }: { children: ReactNode; className?: string; as?: "span" | "p" | "h2" | "h3" | "dt" }) {
  return <Tag className={cx("label", className)}>{children}</Tag>;
}

/** Section header: a mono label on a hairline. */
export function SectionHead({ title, aside, className }: { title: string; aside?: ReactNode; className?: string }) {
  return (
    <div className={cx("flex items-baseline justify-between gap-4 border-t border-line pt-3", className)}>
      <h2 className="label">
        {title}
      </h2>
      {aside && <div className="label text-mute">{aside}</div>}
    </div>
  );
}

/* ---------- Form fields ---------- */

const FIELD =
  "w-full bg-paper border border-ink px-3 h-12 font-mono text-sm placeholder:text-mute focus-visible:outline-2 focus-visible:outline-offset-3 aria-[invalid=true]:border-[3px]";

interface FieldShell { label: string; hint?: string; error?: string | null; optional?: boolean }

function Shell({ id, label, hint, error, optional, children }: FieldShell & { id: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="label flex justify-between">
        <span>{label}</span>
        {optional && <span className="text-mute">Optional</span>}
      </label>
      {children}
      {error ? (
        <p id={`${id}-msg`} className="font-mono text-xs">
          <span className="bg-ink text-paper px-1 mr-2">!</span>
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-msg`} className="text-xs text-mute font-mono">{hint}</p>
      ) : null}
    </div>
  );
}

export function TextField({ label, hint, error, optional, className, ...rest }: FieldShell & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <Shell id={id} label={label} hint={hint} error={error} optional={optional}>
      <input id={id} aria-invalid={!!error} aria-describedby={hint || error ? `${id}-msg` : undefined} className={cx(FIELD, className)} {...rest} />
    </Shell>
  );
}

export function SelectField({ label, hint, error, optional, className, children, ...rest }: FieldShell & SelectHTMLAttributes<HTMLSelectElement>) {
  const id = useId();
  return (
    <Shell id={id} label={label} hint={hint} error={error} optional={optional}>
      <div className="relative">
        <select id={id} className={cx(FIELD, "appearance-none pr-10 cursor-pointer", className)} {...rest}>
          {children}
        </select>
        <span aria-hidden className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 font-mono text-xs">▾</span>
      </div>
    </Shell>
  );
}

export function TextArea({ label, hint, error, className, ...rest }: FieldShell & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const id = useId();
  return (
    <Shell id={id} label={label} hint={hint} error={error}>
      <textarea
        id={id}
        spellCheck={false}
        aria-invalid={!!error}
        aria-describedby={hint || error ? `${id}-msg` : undefined}
        className={cx(FIELD, "h-auto py-3 leading-6 resize-y", className)}
        {...rest}
      />
    </Shell>
  );
}

/* ---------- Tabs (segmented, keyboard: arrows) ---------- */

export function Tabs<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: { value: T; label: string }[]; onChange: (v: T) => void }) {
  const move = (dir: number) => {
    const i = options.findIndex((o) => o.value === value);
    const next = options[(i + dir + options.length) % options.length];
    onChange(next.value);
    requestAnimationFrame(() => document.getElementById(`tab-${next.value}`)?.focus());
  };
  return (
    <div role="tablist" aria-label={label} className="flex border border-ink w-full sm:w-fit sm:self-start">
      {options.map((o, i) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            id={`tab-${o.value}`}
            role="tab"
            type="button"
            aria-selected={active}
            tabIndex={active ? 0 : -1}
            onClick={() => onChange(o.value)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight") { e.preventDefault(); move(1); }
              if (e.key === "ArrowLeft") { e.preventDefault(); move(-1); }
            }}
            className={cx(
              "flex-1 sm:flex-none h-11 px-5 label transition-colors duration-100",
              i > 0 && "border-l border-ink",
              active ? "bg-ink text-paper" : "bg-paper text-ink hover:bg-wash",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

/* ---------- Severity ---------- */

export const SEV_LABEL: Record<Severity, string> = { critical: "Critical", major: "Major", minor: "Minor", info: "Info" };

/** Fills chosen for AA contrast: black text on red/amber, white text on blue/gray. */
export const SEV_FILL: Record<Severity, string> = {
  critical: "bg-sev-critical text-black",
  major: "bg-sev-major text-black",
  minor: "bg-sev-minor text-white",
  info: "bg-sev-info text-white",
};
export const SEV_BG: Record<Severity, string> = {
  critical: "bg-sev-critical",
  major: "bg-sev-major",
  minor: "bg-sev-minor",
  info: "bg-sev-info",
};
export const SEV_TINT: Record<Severity, string> = {
  critical: "bg-sev-critical-tint",
  major: "bg-sev-major-tint",
  minor: "bg-sev-minor-tint",
  info: "bg-sev-info-tint",
};

export function SeverityBadge({ severity, className }: { severity: Severity; className?: string }) {
  return <span className={cx("label inline-block px-2 py-1.5", SEV_FILL[severity], className)}>{SEV_LABEL[severity]}</span>;
}

/** Square marker for tables and legends. Always paired with a text label. */
export function SeveritySquare({ severity, className }: { severity: Severity; className?: string }) {
  return <span aria-hidden className={cx("inline-block size-2.5 shrink-0", SEV_BG[severity], className)} />;
}

/* ---------- Notices and empty states ---------- */

export function Notice({ code, title, children, actions, tone = "default" }: { code: string; title: string; children?: ReactNode; actions?: ReactNode; tone?: "default" | "inverse" }) {
  return (
    <div role="alert" className={cx("border border-ink grid sm:grid-cols-[10rem_1fr]", tone === "inverse" && "bg-ink text-paper on-ink")}>
      <div className={cx("p-4 border-b sm:border-b-0 sm:border-r", tone === "inverse" ? "border-paper/30" : "border-ink")}>
        <Label className={tone === "inverse" ? "text-paper/70" : "text-mute"}>{code}</Label>
      </div>
      <div className="p-4 sm:p-5 flex flex-col gap-3">
        <p className="text-lg font-medium leading-snug">{title}</p>
        {children && <div className={cx("text-sm leading-relaxed max-w-prose", tone === "inverse" ? "text-paper/80" : "text-sub")}>{children}</div>}
        {actions && <div className="flex flex-wrap gap-3 pt-1">{actions}</div>}
      </div>
    </div>
  );
}

export function EmptyState({ mark, title, body, action }: { mark: string; title: string; body: string; action?: ReactNode }) {
  return (
    <div className="border border-ink grid md:grid-cols-[1fr_1.4fr]">
      <div className="p-6 md:p-10 border-b md:border-b-0 md:border-r border-ink flex items-end min-h-40">
        <span className="font-mono text-[clamp(3rem,7vw,6rem)] leading-none tracking-tight" aria-hidden>{mark}</span>
      </div>
      <div className="p-6 md:p-10 flex flex-col justify-end gap-4">
        <p className="text-headline font-medium">{title}</p>
        <p className="text-sub max-w-md leading-relaxed">{body}</p>
        {action && <div className="pt-2">{action}</div>}
      </div>
    </div>
  );
}
