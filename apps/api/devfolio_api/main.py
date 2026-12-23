"""Application factory.

    uvicorn devfolio_api.main:app --reload
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .routers import assets, auth, components, health, leaderboard, moderation, portfolios, profile, templates

log = logging.getLogger("devfolio")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Devfolio API",
        version="2.0.0",
        description="Build a portfolio from community components, own the code, publish to your own GitHub.",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,  # explicit list, never "*", because sessions use cookies
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        return response

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        # Log the details server-side; never send internals (or secrets inside them) to the client.
        log.exception("unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Something went wrong on our side"}, status_code=500)

    for router in (health.router, auth.router, profile.router, components.router, templates.router,
                   portfolios.router, leaderboard.router, assets.router, moderation.router):
        app.include_router(router)
    return app


app = create_app()
