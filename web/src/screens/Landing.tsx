import { Link } from "react-router";
import { CodeView } from "../components/CodeView";
import { CommentCard } from "../components/Review";
import { DOCS_URL, REPO_URL, SiteFooter, Wordmark } from "../components/Shell";
import { ThemeToggle } from "../components/ThemeToggle";
import { ButtonAnchor, ButtonLink, Label, SectionHead, SeverityBadge } from "../components/ui";
import { FIXTURE_COMMENTS, FIXTURE_REVIEW } from "../lib/fixtures";

// Real numbers from eval/results.json (Gemini 3.5 Flash-Lite) and the test suite.
const FACTS = [
  { value: "95%", label: "Seeded bugs caught", note: "20 of 21 planted issues across Python, JavaScript and Java" },
  { value: "3.4", unit: "s", label: "Average review", note: "Mean latency over the 24-snippet evaluation set" },
  { value: "161", label: "Tests", note: "Unit and integration, run against PostgreSQL in CI on every push" },
];

const DEMO_PR = "https://github.com/watdasouvikdoin/feedcode-demo/pull/1";

// The real comment FeedCode's GitHub Action left on the demo pull request (review #35).
const PR_LINES: [number, string, string][] = [
  [20, " ", "def find_customer(conn, email):"],
  [21, " ", '    """Look up a customer by email."""'],
  [22, "+", "    cursor = conn.execute(f\"SELECT id, name FROM customers WHERE email = '{email}'\")"],
];

const WORKFLOW = `on: pull_request
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: watdasouvikdoin/FeedCode/.github/actions/feedcode-review@main
        with:
          feedcode-token: \${{ secrets.FEEDCODE_TOKEN }}`;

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
          <h1 className="text-display font-medium">
            Code review in<span className="text-mute italic"> seconds.</span>
          </h1>
          <div className="mt-10 sm:mt-14 grid md:grid-cols-[1fr_auto] gap-8 items-end">
            <p className="text-lg sm:text-xl text-sub leading-relaxed max-w-2xl">
              Paste a snippet or a diff, or let it review your pull requests on GitHub. You get comments on the exact lines, each with a severity and a suggested fix.
            </p>
            <div className="flex flex-wrap gap-3">
              <ButtonLink to={signedIn ? "/app/review" : "/signup"}>Start reviewing <span aria-hidden>→</span></ButtonLink>
              <ButtonAnchor href="#pull-requests" variant="secondary">Review pull requests</ButtonAnchor>
            </div>
          </div>
        </section>

        {/* Product preview */}
        <section aria-labelledby="preview-title" className="border-y border-ink bg-wash">
          <div className="mx-auto max-w-[1440px] px-5 sm:px-8 py-12 sm:py-16">
            <div className="flex flex-wrap justify-between gap-3 mb-6">
              <Label as="h2"><span id="preview-title">Example: a review of orders.py</span></Label>
              <Label className="text-mute">3 of 6 comments shown</Label>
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

        {/* Pull request bot */}
        <section id="pull-requests" aria-labelledby="pr-title" className="mx-auto max-w-[1440px] px-5 sm:px-8 pb-20 sm:pb-28 scroll-mt-6">
          <SectionHead title="On your pull requests" aside={<a href={DEMO_PR} className="underline underline-offset-4 hover:text-ink">See the demo pull request ↗</a>} />
          <div className="mt-8 grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] gap-10 lg:gap-14 items-start">
            <div className="flex flex-col gap-6">
              <h2 id="pr-title" className="text-headline font-medium text-balance">It comments on the pull request, where you already are.</h2>
              <p className="text-sub leading-relaxed max-w-xl md:text-lg">
                Add one workflow file and a FeedCode token to a repository. Every pull request gets a review: a short summary,
                and a comment on each changed line it flags. Findings outside the diff go in the summary, so nothing is lost.
              </p>
              <pre className="border border-ink bg-wash p-4 font-mono text-xs leading-relaxed overflow-x-auto"><code>{WORKFLOW}</code></pre>
            </div>

            <figure className="min-w-0 border border-ink bg-paper">
              <figcaption className="flex justify-between gap-4 px-4 py-3 border-b border-ink">
                <span className="font-mono text-xs">shop.py</span>
                <a href={DEMO_PR} className="label text-mute underline underline-offset-4 hover:text-ink">feedcode-demo #1</a>
              </figcaption>
              <div className="font-mono text-xs sm:text-[13px] overflow-x-auto">
                {PR_LINES.map(([n, kind, text]) => (
                  <div key={n} className={`flex whitespace-pre ${kind === "+" ? "bg-sev-critical-tint" : ""}`}>
                    <span className="w-12 shrink-0 text-right pr-3 py-1 text-mute select-none">{n}</span>
                    <span className="w-5 shrink-0 py-1 text-mute select-none">{kind}</span>
                    <span className="py-1 pr-4">{text}</span>
                  </div>
                ))}
              </div>
              <div className="border-t border-ink m-3 sm:m-4 mt-0 sm:mt-0 border-x border-b">
                <div className="flex items-center gap-3 px-4 py-3 border-b border-rule">
                  <span className="font-mono text-xs font-medium">feedcode</span>
                  <span className="label text-mute">bot · commented on line 22</span>
                </div>
                <div className="px-4 py-4 flex flex-col gap-3">
                  <p className="flex items-center gap-3"><SeverityBadge severity="critical" /><span className="label">Security</span></p>
                  <p className="leading-relaxed">User input is directly interpolated into the SQL query via an f-string, creating a SQL injection vulnerability.</p>
                  <div>
                    <Label className="text-mute block mb-2">Suggested fix</Label>
                    <p className="text-sm leading-relaxed">
                      Use parameterized queries, e.g.,{" "}
                      <code className="font-mono text-xs bg-wash px-1 break-words">conn.execute('SELECT id, name FROM customers WHERE email = ?', (email,))</code>
                    </p>
                  </div>
                </div>
              </div>
            </figure>
          </div>

          <div className="mt-16 flex flex-col sm:flex-row gap-6 sm:items-center justify-between border-t border-ink pt-8">
            <p className="text-2xl sm:text-3xl font-medium tracking-tight max-w-xl">Try it on your own code.</p>
            <ButtonLink to={signedIn ? "/app/review" : "/signup"}>{signedIn ? "Start a review" : "Create a free account"} <span aria-hidden>→</span></ButtonLink>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
