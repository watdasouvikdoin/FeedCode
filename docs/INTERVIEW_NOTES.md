# FeedCode: interview notes

Notes for explaining every part of FeedCode in an interview: what happens on a request, why
each choice was made, and short answers to likely questions.

---

## 1. Read these files first (in this order)

1. `app/main.py`: the app factory. Everything is wired here: settings, DB engine, the review
   agent, the rate limiter, error handlers, routers.
2. `app/routers/reviews.py` → `app/services/reviews.py`: the main feature from HTTP to DB.
3. `app/agent/graph.py`: the LangGraph agent (prepare → review → validate → aggregate).
4. `app/guardrails/input.py` and `app/guardrails/output.py`: what is checked before and
   after the model.
5. `app/agent/prompts.py`: the system prompt, few-shot example and injection defenses.
6. `app/routers/deps.py` + `app/core/security.py`: authentication and dependency injection.
7. `app/models/review.py` + `alembic/versions/0001_initial_schema.py`: the schema.
8. `tests/integration/test_reviews.py`: shows every behavior of the API as executable examples.

---

## 2. One request end to end: `POST /api/v1/reviews`

The client sends `{"code": "...", "filename": "users.py"}` with `Authorization: Bearer <jwt>`.

1. **Middleware**: a small HTTP middleware in `main.py` starts a timer (it logs method, path,
   status and duration afterwards, never the body).
2. **Routing and validation**: FastAPI matches `POST /api/v1/reviews` and parses the body into
   the Pydantic model `ReviewCreate`. Its `model_validator` requires exactly one of `code` or
   `diff`; `language` must match a safe pattern. Any problem → 422 with the standard error body.
3. **Dependencies (DI)**, resolved by FastAPI before the function runs:
   - `get_db` opens a SQLAlchemy `Session` from `app.state.session_factory` (closed after the
     request, rolled back on error).
   - `get_current_user` reads the bearer token, `jwt.decode`s it with the pinned algorithm and
     secret, checks `exp`/`iat`/`sub` and `type == "access"`, and loads the user. Any failure →
     401 with `WWW-Authenticate: Bearer`.
   - `enforce_review_rate_limit` records a hit for `user:<id>` in the in-memory sliding window.
     Over the limit → 429 with a `Retry-After` header.
   - `get_review_service` builds `ReviewService(db, settings, agent)`; the agent comes from
     `app.state.review_agent` (Gemini in production, fake in tests).
4. **Router** (`routers/reviews.py`) decides `source_type` (snippet or diff) and calls
   `service.create(...)`. It contains no logic beyond that.
5. **Service** (`services/reviews.py`):
   - `validate_review_input`: empty? binary? over 40 KB or 500 lines (413)? looks like code (or,
     for a diff, has an `@@` hunk header)? Otherwise 422.
   - If a `project_id` was sent, checks the project belongs to the user (404 if not).
   - Inserts a `Review` row with `status=pending` and a truncated copy of the input, and
     **commits**, so a crash during the model call leaves a visible pending row.
   - Calls `agent.run(AgentInput(...))` and measures latency.
6. **Agent** (`agent/graph.py`, a compiled LangGraph `StateGraph`):
   - **prepare**: for a snippet, numbers every line; for a diff, `parse_unified_diff` turns
     hunks into lines with **new-file line numbers** (`+` and context lines get numbers, `-`
     lines don't). Detects the language (filename extension, then keyword heuristics). Splits
     long files into chunks of ≤200 numbered lines. Records lines that look like prompt
     injection.
   - **review**: for each pending chunk, builds the user prompt (language, file, valid line
     range, code inside `<code_under_review>` tags with a line-number margin) and calls
     `llm.generate(SYSTEM_PROMPT, prompt)`. If the provider is down → state gets an `error`
     and the graph ends.
   - **validate**: `parse_llm_output` strips code fences, parses JSON (or extracts the `{...}`),
     checks the shape, then validates each finding on its own with Pydantic: enums, non-empty
     message, integer lines inside the chunk's real line numbers. Bad findings are dropped and
     counted. If the whole output is unusable, the chunk gets **one retry** with the parse error
     in the prompt; a second failure ends the graph with a `failed` reason.
   - **aggregate**: adds the injection notes, deduplicates overlapping findings of the same
     category (keeping the most severe), sorts by severity, and writes a 2–3 sentence summary.
7. **Back in the service**: copies status, language, latency and summary onto the review,
   creates `ReviewComment` rows (or stores `error_message` if failed), and commits.
8. **Response**: FastAPI serializes the ORM object through `ReviewOut`
   (`from_attributes=True`) with status **201**.

Total: 2 SQL commits around one or more LLM calls. With Gemini, the LLM call dominates latency.

---

## 3. Design choices, with alternatives

| Choice | Why | Alternatives considered |
|---|---|---|
| **FastAPI** | Type hints drive validation and OpenAPI docs; DI via `Depends`; fast to build | Flask (no built-in validation/docs), Django REST (heavier, own ORM) |
| **Layers: routers / services / repositories** | Each layer has one reason to change; services are testable without HTTP; queries live in one place | Fat routers (fast to write, hard to test and reuse) |
| **App factory `create_app(settings)`** | Tests build an app with their own settings (in-memory DB, fake LLM) | Global app + monkeypatching |
| **SQLAlchemy 2.0 typed ORM + Alembic** | Typed models, explicit migrations that run in CI and on deploy | Raw SQL (more control, more boilerplate), SQLModel (less mature) |
| **PostgreSQL** | Relational data with clear relations (user → project → review → comments), aggregations for stats, transactions | MongoDB: reviews are documents, but stats and ownership joins are natural in SQL |
| **Enums as VARCHAR + CHECK** | Same schema on SQLite and Postgres; adding a value is a normal migration | Native PG enum (ALTER TYPE is awkward) |
| **JWT (HS256) access tokens** | Stateless; any instance can verify | Server-side sessions (revocable, needs shared store), OAuth provider (overkill) |
| **bcrypt** | Slow, salted, battle-tested password hash | Argon2id (newer and better; bcrypt is fine and well supported) |
| **404 for other users' data** | Doesn't reveal that an id exists | 403 (leaks existence) |
| **LangGraph** | Explicit, inspectable state machine with a conditional retry loop | Plain function (fine too, but less clear), LangChain agents (less control) |
| **`ReviewLLM` protocol + fake** | Deterministic tests, CI without keys, provider-agnostic | Mocking the SDK everywhere |
| **Gemini 3.5 Flash-Lite, JSON mode** | Free tier; on the day of deployment it was the Flash model that answered reliably (full Flash models returned 503 "high demand" or timed out); JSON mode reduces parse errors | Gemini 3.8 Flash (stronger, but slower and overloaded at the time; measured in the eval), OpenAI/Claude (paid) |
| **Synchronous review** | Simple client and server; a review is a few seconds | Job queue + polling/webhooks (better at scale) |
| **Failed reviews saved and returned** | Client always gets an id and a reason | Return 502/503 and store nothing |
| **In-memory sliding-window rate limit** | Zero infrastructure, accurate per window | Redis (shared, survives restarts), fixed window (bursty at edges) |
| **uv + uv.lock** | Fast, reproducible installs; same lock in Docker and CI | pip + requirements.txt, Poetry |
| **Render (Docker) + Neon** | Free tiers; Docker image = same artifact as CI | Fly.io, Railway, AWS ECS + RDS (costs money) |

---

## 4. Likely interview questions (short answers)

**1. Walk me through what happens when a user submits code.**
See section 2: validation → auth → rate limit → input guardrails → pending row → LangGraph
agent (prepare, review, validate with one retry, aggregate) → comments saved → 201.

**2. How does JWT work here, and what are its weaknesses?**
On login the server signs `{sub: user_id, iat, exp, type: "access"}` with HMAC-SHA256 and a
secret. The client sends it as `Authorization: Bearer`. The server re-computes the signature;
if it matches and `exp` is in the future, it trusts `sub`. Weaknesses: tokens can't be revoked
before expiry (mitigation: short lifetime, refresh tokens, a deny-list); if the secret leaks,
anyone can mint tokens; the payload is only base64, not encrypted, so never put secrets in it;
and libraries that trust the token's `alg` header are vulnerable. I pin
`algorithms=["HS256"]`, so `alg=none` is rejected (there's a test for it).

**3. Why bcrypt, and why the 72-byte limit?**
bcrypt is deliberately slow and salted, so leaked hashes are expensive to crack. It only uses
the first 72 bytes (newer versions raise an error), so the schema rejects longer passwords
instead of silently truncating them.

**4. How do you stop user A from reading user B's reviews?**
Every repository query filters by the owner (`Review.user_id == user.id`). There is no
"get by id" without the owner. Another user's id returns 404. Integration tests try exactly this.

**5. Why a repository layer?**
It keeps SQL in one place and out of business logic. Services read like rules ("project must
belong to the user") and are easier to test and change. Repositories don't commit; services own
the transaction, because they know when a unit of work is complete.

**6. Why does the service commit twice in `create`?**
The first commit saves a `pending` review before the slow, failure-prone LLM call. If the
process dies mid-call, the row shows what happened. The second commit saves the outcome.

**7. How do you prevent prompt injection?**
Defense in depth: (1) the code goes between `<code_under_review>` tags, and any copy of that tag
inside the code is neutralized so it can't escape the data block; (2) the system prompt says the
code is data and to never follow instructions inside it; (3) a regex check flags lines like
"ignore previous instructions" and the agent adds a security note there; (4) the output is
validated like any untrusted input: schema, enums, real line numbers. The model has no tools and
can't take actions, so the worst outcome is a bad review, not a data leak. It's not 100%
preventable; the eval has an injected snippet to measure it.

**8. What happens if Gemini is down or slow?**
The client has a 60 s timeout and 2 SDK retries for transient errors. If it still fails,
`GeminiReviewLLM` raises `LLMUnavailableError`, the graph ends with an error, and the review is
saved as `failed` with the reason. The API stays up; health checks don't depend on Gemini. With
a job queue I'd retry later with backoff, and could fall back to another model.

**9. What if the model returns garbage?**
`validate` tries to parse JSON (also from inside code fences or surrounding text). Wrong shape →
one retry with the exact error in the prompt. Individual bad findings (unknown enum, empty
message, line outside the input) are dropped, not fatal. Two failures → `failed`.

**10. Why drop findings with out-of-range lines?**
They are almost always hallucinations. The prompt lists the valid range, and the validator only
accepts line numbers that actually exist in that chunk (for diffs: new-file lines in the hunks).

**11. How does diff parsing work?**
For each `@@ -a,b +c,d @@` hunk, start a counter at `c`. Context (` `) and added (`+`) lines get
the current number and increment it; removed (`-`) lines get no number. Hunk line counts tell the
parser when a hunk ends, so a removed line starting with `--` isn't mistaken for a file header.
Deleted files (`+++ /dev/null`) are skipped.

**12. How would you scale to 10,000 reviews a day?**
That's ~7/minute on average with peaks; the bottleneck is the LLM, not the API. Steps: make
`POST /reviews` enqueue a job (Redis + Celery/Arq/RQ) and return 202 + status URL; run N workers
sized to the model's rate limit; move rate limiting to Redis; cache results by hash of
(input, model, prompt version); run several API replicas behind the load balancer (JWT means no
sticky sessions); use the DB pooler; add indexes for the hot queries (already on
`(user_id, created_at)`, `project_id`, comment `severity`/`category`).

**13. How would you add caching?**
Key = SHA-256 of normalized input + language + model name + prompt version. Store the findings
JSON in Redis (or a table) with a TTL. On a hit, skip the LLM and copy comments into a new review
for this user. Invalidate automatically by bumping the prompt version. Also HTTP caching for
`GET /stats` per user for a short time if it gets expensive.

**14. SQL or NoSQL, and why?**
SQL. The data is relational (users own projects own reviews own comments), I need ownership
filters, joins and `GROUP BY` for stats, transactions for the pending/completed update, and
constraints (unique email, unique project name per user, enum checks). A document DB would
make stats and integrity harder.

**15. Which indexes did you add and why?**
`users.email` (unique, login lookup), `projects.owner_id`, `reviews(user_id, created_at)` for
"my reviews, newest first", `reviews.project_id` for the project filter,
`review_comments.review_id` for loading comments, and `severity`/`category` for filters and stats.

**16. How does CI work?**
GitHub Actions on every push/PR. Job `lint`: ruff check + format check. Job `test`: starts a
Postgres 17 service container, runs `alembic upgrade head` and `downgrade base`, then the full
pytest suite against Postgres with coverage and a ≥80% gate. Job `docker`: builds the image,
runs it and polls `/api/v1/health`. CI forces `LLM_PROVIDER=fake`, so it never calls Gemini.

**17. How is configuration managed?**
`pydantic-settings` reads env vars (and `.env` locally) into a typed `Settings` object, with
validation: production refuses the dev JWT secret, Gemini requires a key, Postgres URLs are
normalized for psycopg 3. `.env` is git-ignored; `.env.example` is the documented template.
Secrets live in the Render dashboard; Render generates the JWT secret.

**18. How does deployment work?**
Render builds the Dockerfile from `main` (blueprint in `render.yaml`). The image's start script
runs `alembic upgrade head`, then uvicorn on `$PORT`. Render checks `/api/v1/health`. The
database is Neon Postgres via its pooled (PgBouncer) connection string with SSL.

**19. Why `prepare_threshold=None` for Postgres?**
Neon's pooled endpoint uses PgBouncer in transaction mode. psycopg 3 prepares statements after a
few executions, and a prepared statement may not exist on the next server connection PgBouncer
gives you. Disabling server-side prepares avoids "prepared statement does not exist" errors.

**20. What's in the Docker image, and why multi-stage?**
Stage 1 installs pinned dependencies with uv into a virtualenv. Stage 2 copies only that venv
and the app into a slim Python image, so no build tools or caches ship. It runs as a non-root
user (uid 10001) and has a HEALTHCHECK.

**21. How do you test code that calls an LLM?**
The agent depends on a `ReviewLLM` protocol. Tests inject `FakeReviewLLM` with scripted
responses ("invalid JSON, then valid JSON") to test retry, failure, chunking, hallucinated lines
and outages deterministically. The Gemini class is tested with a stubbed LangChain client. The
real model is measured separately by the eval script, never in CI.

**22. How did you evaluate the AI part?**
A dataset of 20 snippets with 21 seeded bugs and 4 clean snippets. A finding counts only if it
points within ±1 line and uses an accepted category. I report recall, location recall,
false-positive rate on clean code and latency, from real runs written to `eval/results.json`.
Gemini 3.5 Flash-Lite found 20/21 (the miss was a provider 503), but flagged something on 2 of
4 clean snippets, so false positives are the thing to improve (e.g. a stricter prompt or a
second "verify" pass). Limitations: small dataset, I wrote the labels, and precision on buggy
files isn't measured.

**23. Why is the rate limiter in memory, and what breaks?**
It's simple and correct for one process. It breaks with multiple replicas (each has its own
counters) and resets on restart. Production fix: Redis sorted set or `INCR`+`EXPIRE` per user
per window.

**24. Why 404 and not 403 for another user's project?**
403 says "it exists but it's not yours", which lets an attacker enumerate ids. 404 reveals
nothing.

**25. Why are failed reviews returned with 201?**
The review resource was created; its `status` describes the outcome. The client always gets
an id it can look up later. An alternative is 502/503 for provider outages so clients can retry;
with a job queue I'd return 202 and let the status move to `failed`.

**26. How do you handle errors consistently?**
Domain exceptions (`NotFoundError`, `ConflictError`, `InputTooLargeError`...) carry a status
code and an error code. Handlers in `core/errors.py` turn them, plus FastAPI validation errors
and HTTP exceptions, into `{"error": {"code", "message", "details"}}`. Unexpected exceptions are
logged and return a generic 500 without internals.

**27. What does the login do against user enumeration and timing attacks?**
Same message for unknown email and wrong password, and for an unknown email it still runs a
bcrypt check against a dummy hash, so both paths take about the same time.

**28. How does the GitHub pull request review work, and is it safe?**
`POST /reviews/github-pr` takes a PR URL. A strict regex accepts only
`https://github.com/<owner>/<repo>/pull/<n>`, and only those three parsed parts are used to call
`GET https://api.github.com/repos/{owner}/{repo}/pulls/{n}` with
`Accept: application/vnd.github.diff`. Because the host is fixed and the path is rebuilt from
validated parts, a user can't make the server fetch arbitrary URLs (SSRF). The diff then goes
through the same size guardrails, diff parser and agent as `diff` input, stored with
`source_type=github_pr`. GitHub errors map to clear statuses (404 not found/private,
502 rate-limited/unreachable). An optional token only raises the GitHub rate limit.

**29. What would you improve next?**
Job queue, Redis rate limiting and caching, refresh tokens, a GitHub App that comments on PRs,
repository-level context for cross-file bugs, a larger independently labeled eval set, and
structured logging/metrics (request ids, LLM latency and token usage).

**30. Why LangGraph instead of a simple loop?**
A loop would work. LangGraph makes the steps and transitions explicit (including the
conditional retry edge), keeps state in one typed dict, and is easy to extend: for example a
"self-critique" node or a parallel per-file branch.

---

## 5. Numbers to quote (keep them real)

- 136 automated tests; 98.7% line coverage of `app/` (CI runs them on Postgres).
- Eval: 24 snippets, 21 seeded issues, 4 clean.
  - Gemini 3.5 Flash-Lite: 20/21 recall (95%); the one miss was a failed request (Google 503).
    2 of 4 clean snippets got a minor-or-worse finding. Average latency 3.4 s, p95 6.3 s.
  - Rule-based baseline: 13/21 recall, 0/4 false positives.
  - Gemini 3.8 Flash: not measurable on the free tier (21/24 requests failed: quota/overload).
- Live: https://feedcode-ohue.onrender.com/docs (Render free tier + Neon Postgres).
- Limits: 500 lines / 40 KB per review, chunks of 200 lines, 1 retry, rate limit per user.
