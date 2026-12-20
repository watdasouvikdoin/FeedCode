import { useState, type ReactNode } from "react";
import { Link, useParams } from "react-router";
import { ReviewError, ReviewLoading, ReviewResult } from "../components/Review";
import { AppHeader, Page, PageTitle, SiteFooter, Wordmark } from "../components/Shell";
import { Button, ButtonLink } from "../components/ui";
import { FIXTURE_CLEAN_REVIEW, FIXTURE_CODE, FIXTURE_HISTORY, FIXTURE_PROJECTS, FIXTURE_REVIEW, FIXTURE_STATS } from "../lib/fixtures";
import { AuthView } from "./Auth";
import { HistoryView, NO_FILTERS } from "./History";
import { LandingView } from "./Landing";
import { EMPTY_DRAFT, NewReviewForm, type Draft } from "./NewReview";
import { ProjectsView } from "./Projects";
import { StatsView } from "./Stats";

/*
 * Every state of every screen, rendered from fixture data. Used for design review and for the
 * Playwright screenshot script (scripts/shots.mjs), which opens /states/<id> one by one.
 */

const EMAIL = "souvik@example.com";
const noop = () => {};

function App({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh flex flex-col">
      <AppHeader email={EMAIL} onSignOut={noop} />
      <div className="flex-1">{children}</div>
      <SiteFooter />
    </div>
  );
}

function ReviewPage({ children }: { children: ReactNode }) {
  return (
    <App>
      <Page>
        <PageTitle index="02 / New review" title={<>Paste code.<span className="text-mute"> Get line‑level comments.</span></>} />
        {children}
      </Page>
    </App>
  );
}

function FormState({ initial, error }: { initial: Draft; error?: string }) {
  const [draft, setDraft] = useState(initial);
  return <NewReviewForm draft={draft} projects={FIXTURE_PROJECTS} error={error} onChange={setDraft} onSubmit={noop} />;
}

const filled: Draft = { ...EMPTY_DRAFT, code: FIXTURE_CODE, filename: "orders.py", language: "python", project_id: "1" };
const resultActions = (
  <>
    <ButtonLink to="/states" variant="ghost">New review</ButtonLink>
    <Button variant="ghost" type="button">Delete</Button>
  </>
);

export interface StateDef { id: string; screen: string; name: string; render: () => ReactNode }

export const STATES: StateDef[] = [
  { id: "landing", screen: "01 Landing", name: "Signed out", render: () => <LandingView /> },
  { id: "signin", screen: "03 Auth", name: "Sign in", render: () => <AuthView mode="signin" onSubmit={noop} /> },
  { id: "signin-error", screen: "03 Auth", name: "Sign in, wrong password", render: () => <AuthView mode="signin" onSubmit={noop} initialEmail={EMAIL} error="That email and password don't match an account." /> },
  { id: "signup", screen: "03 Auth", name: "Sign up", render: () => <AuthView mode="signup" onSubmit={noop} /> },
  { id: "review-empty", screen: "02 New review", name: "Empty form", render: () => <ReviewPage><FormState initial={EMPTY_DRAFT} /></ReviewPage> },
  { id: "review-filled", screen: "02 New review", name: "Filled, code", render: () => <ReviewPage><FormState initial={filled} /></ReviewPage> },
  { id: "review-pr", screen: "02 New review", name: "GitHub PR link", render: () => <ReviewPage><FormState initial={{ ...EMPTY_DRAFT, mode: "pr", pr_url: "https://github.com/octocat/Hello-World/pull/1" }} /></ReviewPage> },
  { id: "review-invalid", screen: "02 New review", name: "Validation error", render: () => <ReviewPage><FormState initial={EMPTY_DRAFT} error="Paste some code to review." /></ReviewPage> },
  {
    id: "review-loading", screen: "02 New review", name: "Loading",
    render: () => <App><Page><ReviewLoading code={FIXTURE_CODE} filename="orders.py" fixedLine={14} /></Page></App>,
  },
  { id: "review-result", screen: "02 New review", name: "Result, 6 comments", render: () => <App><Page><ReviewResult review={FIXTURE_REVIEW} actions={resultActions} /></Page></App> },
  { id: "review-clean", screen: "02 New review", name: "Result, looks clean", render: () => <App><Page><ReviewResult review={FIXTURE_CLEAN_REVIEW} actions={resultActions} /></Page></App> },
  {
    id: "review-too-large", screen: "02 New review", name: "Error, input too long",
    render: () => <ReviewPage><div className="flex flex-col gap-8"><ReviewError kind="too_large" message="Input is 812 lines; the limit is 500." onEdit={noop} /><FormState initial={filled} /></div></ReviewPage>,
  },
  {
    id: "review-rate-limited", screen: "02 New review", name: "Error, rate limited",
    render: () => <ReviewPage><div className="flex flex-col gap-8"><ReviewError kind="rate_limited" retryAfter={42} onRetry={noop} /><FormState initial={filled} /></div></ReviewPage>,
  },
  {
    id: "review-ai-down", screen: "02 New review", name: "Error, AI unavailable",
    render: () => <ReviewPage><div className="flex flex-col gap-8"><ReviewError kind="ai_unavailable" message="Gemini returned 503: the model is overloaded." onRetry={noop} onEdit={noop} /><FormState initial={filled} /></div></ReviewPage>,
  },
  { id: "history", screen: "04 History", name: "With reviews", render: () => <App><Page><HistoryView items={FIXTURE_HISTORY} total={FIXTURE_HISTORY.length} projects={FIXTURE_PROJECTS} filters={NO_FILTERS} onFilter={noop} /></Page></App> },
  { id: "history-filtered-empty", screen: "04 History", name: "Filters, no match", render: () => <App><Page><HistoryView items={[]} total={0} projects={FIXTURE_PROJECTS} filters={{ ...NO_FILTERS, severity: "critical", project_id: "3" }} onFilter={noop} /></Page></App> },
  { id: "history-empty", screen: "04 History", name: "Empty", render: () => <App><Page><HistoryView items={[]} total={0} projects={[]} filters={NO_FILTERS} onFilter={noop} /></Page></App> },
  { id: "stats", screen: "05 Stats", name: "With data", render: () => <App><Page><StatsView stats={FIXTURE_STATS} /></Page></App> },
  {
    id: "stats-empty", screen: "05 Stats", name: "Empty",
    render: () => <App><Page><StatsView stats={{ total_reviews: 0, total_comments: 0, by_severity: { critical: 0, major: 0, minor: 0, info: 0 }, by_category: { bug: 0, security: 0, performance: 0, style: 0, testing: 0, maintainability: 0 }, top_categories: [] }} /></Page></App>,
  },
  { id: "projects", screen: "06 Projects", name: "List", render: () => <App><Page><ProjectsView projects={FIXTURE_PROJECTS} onCreate={noop} onDelete={noop} /></Page></App> },
  { id: "projects-confirm", screen: "06 Projects", name: "Confirm delete, name taken", render: () => <App><Page><ProjectsView projects={FIXTURE_PROJECTS} onCreate={noop} onDelete={noop} confirmingId={2} error="You already have a project called payments-service." /></Page></App> },
  { id: "projects-empty", screen: "06 Projects", name: "Empty", render: () => <App><Page><ProjectsView projects={[]} onCreate={noop} onDelete={noop} /></Page></App> },
];

export function StateScreen() {
  const { id } = useParams();
  const state = STATES.find((s) => s.id === id);
  if (!state) return <Page><p className="label">Unknown state. <Link to="/states" className="underline">All states</Link></p></Page>;
  return <>{state.render()}</>;
}

export function StatesIndex() {
  const screens = [...new Set(STATES.map((s) => s.screen))];
  return (
    <div className="min-h-dvh flex flex-col">
      <header className="border-b border-ink">
        <div className="mx-auto max-w-[1440px] px-5 sm:px-8 h-14 flex items-center"><Wordmark /></div>
      </header>
      <Page>
        <PageTitle index="00 / States" title={<>Every screen,<span className="text-mute"> every state.</span></>} lede={`${STATES.length} states across 6 screens, rendered from fixture data. Each opens on its own page.`} />
        <div className="grid gap-12">
          {screens.map((screen) => (
            <section key={screen} className="grid md:grid-cols-[14rem_1fr] gap-4 border-t border-ink pt-4">
              <h2 className="label">{screen}</h2>
              <ul className="border-t md:border-t-0 border-ink">
                {STATES.filter((s) => s.screen === screen).map((s) => (
                  <li key={s.id} className="border-b border-rule">
                    <Link to={`/states/${s.id}`} className="flex justify-between gap-4 py-3 hover:bg-wash transition-colors duration-100">
                      <span className="text-lg">{s.name}</span>
                      <span className="label text-mute">/states/{s.id} →</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      </Page>
      <SiteFooter />
    </div>
  );
}
