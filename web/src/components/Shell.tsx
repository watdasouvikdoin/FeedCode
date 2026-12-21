import type { ReactNode } from "react";
import { Link, NavLink } from "react-router";
import { ThemeToggle } from "./ThemeToggle";
import { cx } from "./ui";

export const REPO_URL = "https://github.com/watdasouvikdoin/FeedCode";
export const DOCS_URL = "https://feedcode-ohue.onrender.com/docs";

export function Wordmark({ className }: { className?: string }) {
  return (
    <Link to="/" className={cx("flex items-center gap-2.5 font-medium tracking-tight text-lg", className)} aria-label="FeedCode home">
      <svg aria-hidden width="18" height="18" viewBox="0 0 18 18">
        <rect width="18" height="4" fill="currentColor" />
        <rect y="7" width="12" height="4" fill="currentColor" />
        <rect y="14" width="4" height="4" fill="#ff3b1f" />
      </svg>
      FeedCode
    </Link>
  );
}

const NAV = [
  { to: "/app/review", label: "New review" },
  { to: "/app/history", label: "History" },
  { to: "/app/stats", label: "Stats" },
  { to: "/app/projects", label: "Projects" },
];

export function AppHeader({ email, onSignOut }: { email?: string | null; onSignOut?: () => void }) {
  return (
    <header className="sticky top-0 z-20 bg-paper border-b border-ink">
      <div className="mx-auto max-w-[1440px] px-5 sm:px-8 h-14 flex items-center gap-6">
        <Wordmark />
        <nav aria-label="Main" className="hidden md:flex h-full ml-6">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) =>
                cx("label h-full flex items-center px-4 border-l border-ink last:border-r transition-colors duration-100", isActive ? "bg-ink text-paper" : "hover:bg-wash")
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-5">
          <ThemeToggle />
          {email && <span className="hidden lg:inline label text-mute normal-case tracking-normal font-mono text-xs">{email}</span>}
          {onSignOut && (
            <button type="button" onClick={onSignOut} className="label underline underline-offset-4 decoration-1 hover:decoration-2">
              Sign out
            </button>
          )}
        </div>
      </div>
      <nav aria-label="Main" className="md:hidden grid grid-cols-4 border-t border-ink">
        {NAV.map((n, i) => (
          <NavLink
            key={n.to}
            to={n.to}
            className={({ isActive }) => cx("label h-11 flex items-center justify-center text-center px-1", i > 0 && "border-l border-ink", isActive ? "bg-ink text-paper" : "")}
          >
            {n.label.replace("New review", "Review")}
          </NavLink>
        ))}
      </nav>
    </header>
  );
}

export function Page({ children, className }: { children: ReactNode; className?: string }) {
  return <main id="main" className={cx("mx-auto max-w-[1440px] px-5 sm:px-8 py-10 sm:py-14", className)}>{children}</main>;
}

/** Page title block: index label, big title, optional lede and actions. */
export function PageTitle({ index, title, lede, actions }: { index: string; title: ReactNode; lede?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="flex flex-col gap-5 mb-10 sm:mb-14">
      <span className="label text-mute">{index}</span>
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
        <h1 className="text-headline font-medium max-w-5xl text-balance">{title}</h1>
        {actions && <div className="flex flex-wrap gap-3 shrink-0">{actions}</div>}
      </div>
      {lede && <p className="text-sub max-w-2xl leading-relaxed">{lede}</p>}
    </div>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-ink">
      <div className="mx-auto max-w-[1440px] px-5 sm:px-8 py-8 grid gap-6 sm:grid-cols-[1fr_auto] items-end">
        <div className="flex flex-col gap-2">
          <Wordmark />
          <p className="label text-mute">AI code review · FastAPI · LangGraph · Gemini</p>
        </div>
        <ul className="flex flex-wrap gap-x-6 gap-y-3">
          <li><a className="label underline underline-offset-4 decoration-1 hover:decoration-2" href={REPO_URL}>GitHub ↗</a></li>
          <li><a className="label underline underline-offset-4 decoration-1 hover:decoration-2" href={DOCS_URL}>API docs ↗</a></li>
          <li><Link className="label underline underline-offset-4 decoration-1 hover:decoration-2" to="/states">All states</Link></li>
        </ul>
      </div>
    </footer>
  );
}

export function SkipLink() {
  return (
    <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 bg-ink text-paper label px-4 py-3">
      Skip to content
    </a>
  );
}
