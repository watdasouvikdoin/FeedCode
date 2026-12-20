import { Link } from "react-router";
import { CodeView } from "../components/CodeView";
import { CommentCard } from "../components/Review";
import { DOCS_URL, REPO_URL, SiteFooter, Wordmark } from "../components/Shell";
import { ThemeToggle } from "../components/ThemeToggle";
import { ButtonLink, Label, SectionHead } from "../components/ui";
import { FIXTURE_COMMENTS, FIXTURE_REVIEW } from "../lib/fixtures";

// Real numbers from eval/results.json (Gemini 3.5 Flash-Lite) and the test suite.
const FACTS = [
  { value: "95%", label: "Seeded bugs caught", note: "20 of 21 planted issues across Python, JavaScript and Java" },
  { value: "3.4", unit: "s", label: "Average review", note: "Mean latency over the 24-snippet evaluation set" },
  { value: "136", label: "Tests", note: "Unit and integration, run against PostgreSQL in CI on every push" },
];

const STEPS = [
  { n: "01", title: "Paste", body: "Code, a unified diff, or a public GitHub pull request link. Up to 500 lines per review." },
  { n: "02", title: "Review", body: "A LangGraph agent asks Gemini for findings, drops any that point at lines you didn't send, and retries once if the answer isn't valid JSON." },
  { n: "03", title: "Fix", body: "Comments come back ranked by severity, each with a location and a suggested fix. Every review is saved to your history." },
];

const PREVIEW_CODE = FIXTURE_REVIEW.input_text.split("\n").slice(11, 28).join("\n");
const PREVIEW_COMMENTS = FIXTURE_COMMENTS.filter((c) => c.line_start >= 12 && c.line_end <= 28);

export function LandingView({ signedIn = false }: { signedIn?: boolean }) {
  return (
    <div className="min-h-dvh flex flex-col">
      <header className="border-b border-ink">
        <div className="mx-auto max-w-[1440px] px-5 sm:px-8 h-14 flex items-center gap-6">
          <Wordmark />
          <nav aria-label="Site" className="ml-auto flex items-center gap-5 sm:gap-7">
            <a href={DOCS_URL} className="hidden sm:inline label underline-offset-4 hover:underline">API docs</a>
            <a href={REPO_URL} className="hidden sm:inline label underline-offset-4 hover:underline">GitHub</a>
            <ThemeToggle />
            {signedIn ? (
              <ButtonLink to="/app/review" className="h-9 px-4">Open app</ButtonLink>
            ) : (
              <>
                <Link to="/signin" className="label underline-offset-4 hover:underline">Sign in</Link>
                <ButtonLink to="/signup" className="h-9 px-4">Sign up</ButtonLink>
              </>
            )}
          </nav>
        </div>
      </header>

      <main id="main" className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-[1440px] px-5 sm:px-8 pt-12 sm:pt-20 pb-14 sm:pb-20">
          <div className="flex justify-between label text-mute mb-8 sm:mb-12 border-t border-ink pt-3">
            <span>01 / FeedCode</span>
            <span className="hidden sm:inline">AI code review service</span>
          </div>
          <h1 className="text-display font-medium">
            Code review in<span className="text-mute italic"> seconds.</span>
          </h1>
          <div className="mt-10 sm:mt-14 grid md:grid-cols-[1fr_auto] gap-8 items-end">
            <p className="text-lg sm:text-xl text-sub leading-relaxed max-w-2xl">
              Paste a snippet, a diff or a GitHub pull request. FeedCode returns line-level comments with a severity, a category and a suggested fix.
            </p>
            <div className="flex flex-wrap gap-3">
              <ButtonLink to={signedIn ? "/app/review" : "/signup"}>Start reviewing <span aria-hidden>→</span></ButtonLink>
              <ButtonLink to="/states" variant="secondary">See every screen</ButtonLink>
            </div>
          </div>
        </section>

        {/* Product preview */}
        <section aria-labelledby="preview-title" className="border-y border-ink bg-wash">
          <div className="mx-auto max-w-[1440px] px-5 sm:px-8 py-12 sm:py-16">
            <div className="flex flex-wrap justify-between gap-3 mb-6">
              <Label as="h2"><span id="preview-title">Fig. 1 — A review of orders.py</span></Label>
              <Label className="text-mute">Example output, 3 of 6 comments shown</Label>
            </div>
            <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] gap-6 lg:gap-8 items-start">
              <CodeView code={PREVIEW_CODE} firstLine={12} filename="orders.py" comments={PREVIEW_COMMENTS} activeId={PREVIEW_COMMENTS[0].id} />
              <ol className="border-x border-t border-ink bg-paper">
                {PREVIEW_COMMENTS.map((c, i) => (
                  <CommentCard key={c.id} comment={c} index={i} file="orders.py" active={i === 0} />
                ))}
              </ol>
            </div>
          </div>
        </section>

        {/* Stats strip */}
        <section aria-label="Measured results" className="mx-auto max-w-[1440px] px-5 sm:px-8 py-14 sm:py-20">
          <dl className="grid md:grid-cols-3 border-y border-ink">
            {FACTS.map((f, i) => (
              <div key={f.label} className={`py-8 md:px-8 md:first:pl-0 flex flex-col gap-4 ${i > 0 ? "border-t md:border-t-0 md:border-l border-ink" : ""}`}>
                <dt className="label">{f.label}</dt>
                <dd className="font-mono text-[clamp(3.5rem,8vw,7rem)] leading-none tracking-[-0.07em] tabular-nums">
                  {f.value}
                  {"unit" in f && <span className="text-[0.4em] tracking-normal ml-2 text-sub">{f.unit}</span>}
                </dd>
                <dd className="text-sm text-sub leading-relaxed max-w-xs">{f.note}</dd>
              </div>
            ))}
          </dl>
          <p className="label text-mute mt-4">
            Method and raw results in the <a href={`${REPO_URL}#evaluation`} className="underline underline-offset-4 hover:text-ink">repository README</a>
          </p>
        </section>

        {/* How it works */}
        <section aria-labelledby="how-title" className="mx-auto max-w-[1440px] px-5 sm:px-8 pb-20 sm:pb-28">
          <SectionHead index="02" title="How it works" />
          <h2 id="how-title" className="sr-only">How it works</h2>
          <ol className="mt-2">
            {STEPS.map((s) => (
              <li key={s.n} className="grid grid-cols-[3.5rem_1fr] md:grid-cols-[8rem_minmax(0,22rem)_1fr] gap-x-6 gap-y-3 py-8 sm:py-10 border-b border-ink items-start">
                <span className="font-mono text-mute tabular-nums pt-3">{s.n}</span>
                <span className="text-headline font-medium -mt-1">{s.title}</span>
                <p className="col-start-2 md:col-start-auto text-sub leading-relaxed max-w-xl md:text-lg md:pt-2">{s.body}</p>
              </li>
            ))}
          </ol>
          <div className="mt-12 flex flex-col sm:flex-row gap-6 sm:items-center justify-between">
            <p className="text-2xl sm:text-3xl font-medium tracking-tight max-w-xl">Try it on your own code.</p>
            <ButtonLink to={signedIn ? "/app/review" : "/signup"}>Create a free account <span aria-hidden>→</span></ButtonLink>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
