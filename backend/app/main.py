from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.limiter import limiter


def create_app() -> FastAPI:
    app = FastAPI(title="JobTrack API", version="0.1.0")
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    def rate_limited(_: Request, __: RateLimitExceeded) -> JSONResponse:
        return JSONResponse({"detail": "Too many attempts, try again later"}, status_code=429)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,  # needed for the httpOnly refresh cookie
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SlowAPIMiddleware)
    app.include_router(api_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
