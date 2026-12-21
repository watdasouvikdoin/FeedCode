import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.agent.factory import build_review_agent
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import build_engine, build_session_factory
from app.routers import auth, health, projects, reviews, stats, tokens
from app.services.github import GitHubClient
from app.services.rate_limit import SlidingWindowRateLimiter

API_PREFIX = "/api/v1"
logger = logging.getLogger("app.request")

DESCRIPTION = """
**FeedCode** reviews code with an LLM and returns structured comments
(file, line range, severity, category, message, suggested fix).

1. `POST /api/v1/auth/register`, then `POST /api/v1/auth/login` to get a token.
2. Click **Authorize** and paste the token.
3. `POST /api/v1/reviews` with a `code` snippet or a unified `diff`.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="FeedCode API",
        description=DESCRIPTION,
        version="0.1.0",
        docs_url="/docs",
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.engine = build_engine(settings.database_url)
    app.state.session_factory = build_session_factory(app.state.engine)
    app.state.review_agent = build_review_agent(settings)
    app.state.github_client = GitHubClient(
        api_url=settings.github_api_url,
        token=settings.github_token.get_secret_value() if settings.github_token else None,
    )
    app.state.rate_limiter = SlidingWindowRateLimiter(
        settings.rate_limit_requests, settings.rate_limit_window_seconds
    )

    register_exception_handlers(app)

    if settings.cors_origin_list:
        # Bearer tokens travel in a header, not cookies, so credentials stay off.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
            expose_headers=["Retry-After"],
        )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        # Method, path, status and timing only: never bodies, which may contain code or secrets.
        logger.info(
            "%s %s %s %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(projects.router, prefix=API_PREFIX)
    app.include_router(reviews.router, prefix=API_PREFIX)
    app.include_router(stats.router, prefix=API_PREFIX)
    app.include_router(tokens.router, prefix=API_PREFIX)
    return app
