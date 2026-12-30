import logging
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import analytics, auth, imports, models, nlp, settings as settings_routes, tickets
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.services.triage_service import triage_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("resolveiq")

# Simple in-memory rate limiter for auth / predict endpoints
_rate_buckets: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    loaded = triage_engine.load()
    try:
        from scripts.seed import seed
        seed()
        logger.info("Idempotent startup seed check completed")
    except Exception:
        logger.exception("Startup seed check failed (continuing startup)")
    logger.info("ResolveIQ starting up | model_loaded=%s | version=%s", loaded, triage_engine.model_version)
    yield
    logger.info("ResolveIQ shutting down")


app = FastAPI(
    title="ResolveIQ API",
    description="AI-Powered Customer Support Intelligence Platform — FastAPI REST API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start = time.time()

    # Lightweight rate limiting on login & predict
    if request.url.path.endswith(("/auth/login", "/nlp/predict")):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = 60.0
        bucket = [ts for ts in _rate_buckets[client_ip] if now - ts < window]
        if len(bucket) >= settings.RATE_LIMIT_PER_MINUTE:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded. Please try again shortly.", "request_id": request_id},
            )
        bucket.append(now)
        _rate_buckets[client_ip] = bucket

    response = await call_next(request)
    elapsed_ms = round((time.time() - start) * 1000, 1)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.get("/health", tags=["Health"])
def health_check():
    db_ok = False
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    ready = db_ok and triage_engine.loaded
    return {
        "status": "healthy" if ready else "degraded",
        "service": "ResolveIQ API",
        "version": settings.APP_VERSION,
        "database_connected": db_ok,
        "models_loaded": triage_engine.loaded,
        "model_version": triage_engine.model_version if triage_engine.loaded else None,
    }


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "ResolveIQ API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(tickets.router, prefix=prefix)
app.include_router(nlp.router, prefix=prefix)
app.include_router(imports.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(models.router, prefix=prefix)
app.include_router(settings_routes.router, prefix=prefix)
