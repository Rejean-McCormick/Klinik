from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, ORJSONResponse, RedirectResponse
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles

from .api import router
from .config import load_settings
from .contracts import openapi_schema
from .db import Base, engine
from .episodes import routes as episode_routes
from .studio import routes as studio_routes
from .intake import pages as intake_pages, routes as intake_routes
from .errors import DomainError, error_response
from .pathology_overlay import project_compiled as pathology_project
from .pathology_reference import load_reference
from .pathos_workshop import router as pathos_workshop_routes

settings = load_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_schema:
        Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Klinik",
    version="2.9.1rc1",
    docs_url="/developer/docs",
    redoc_url=None,
    lifespan=lifespan,
)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    incoming = request.headers.get("X-Correlation-ID")
    try:
        corr = str(uuid.UUID(incoming)) if incoming else str(uuid.uuid4())
    except ValueError:
        corr = str(uuid.uuid4())
    request.state.correlation_id = corr
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = corr
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(DomainError)
async def handle_domain_error(request: Request, exc: DomainError):
    return error_response(request, exc)


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(request: Request, exc: RequestValidationError):
    field_errors = []
    for error in exc.errors():
        loc = error.get("loc", ())
        path = ".".join(str(part) for part in loc) or "$"
        field_errors.append({"path": path, "code": str(error.get("type", "invalid"))})
    return error_response(request, DomainError(
        "invalid_request", 422, "La requête ne respecte pas le contrat de transport.",
        field_errors=field_errors,
    ))


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}


@app.get("/readyz", include_in_schema=False)
def readyz():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ready"}


app.include_router(router)
app.include_router(episode_routes)
app.include_router(studio_routes)
app.include_router(intake_routes)
app.include_router(intake_pages)
app.include_router(pathos_workshop_routes)

if settings.frontend_dir.exists():
    assets = settings.frontend_dir / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/", include_in_schema=False)
    def frontend_index():
        if settings.local_episode_demo:
            return RedirectResponse("/pathology-demo")
        return frontend_console()

    @app.get("/studio", include_in_schema=False)
    def frontend_studio():
        return FileResponse(settings.frontend_dir / "studio.html")

    @app.get("/studio.js", include_in_schema=False)
    def frontend_studio_js():
        return FileResponse(settings.frontend_dir / "studio.js", media_type="application/javascript")

    @app.get("/studio.css", include_in_schema=False)
    def frontend_studio_css():
        return FileResponse(settings.frontend_dir / "studio.css", media_type="text/css")

    @app.get("/console", include_in_schema=False)
    def frontend_console():
        return FileResponse(settings.frontend_dir / "index.html")

    @app.get("/episodes", include_in_schema=False)
    def frontend_episodes(atelier: bool = False):
        return FileResponse(settings.frontend_dir / ("episode.html" if atelier else "intake.html"))

    @app.get("/episodes.js", include_in_schema=False)
    def frontend_episode_script():
        return FileResponse(settings.frontend_dir / "episodes.js", media_type="application/javascript")

    @app.get("/konstellation-layout.mjs", include_in_schema=False)
    def frontend_constellation_layout():
        return FileResponse(settings.frontend_dir / "konstellation-layout.mjs", media_type="application/javascript")

    @app.get("/episodes.css", include_in_schema=False)
    def frontend_episode_styles():
        return FileResponse(settings.frontend_dir / "episodes.css", media_type="text/css")

    def require_pathology_demo():
        if not settings.local_episode_demo:
            raise HTTPException(status_code=404)

    @app.get("/pathology-demo", include_in_schema=False)
    def pathology_demo_page():
        require_pathology_demo()
        return FileResponse(settings.frontend_dir / "pathology-demo.html")

    @app.get("/pathology-demo.js", include_in_schema=False)
    def pathology_demo_script():
        require_pathology_demo()
        return FileResponse(settings.frontend_dir / "pathology-demo.js", media_type="application/javascript")

    @app.get("/pathology-demo.css", include_in_schema=False)
    def pathology_demo_styles():
        require_pathology_demo()
        return FileResponse(settings.frontend_dir / "pathology-demo.css", media_type="text/css")

    @app.get("/api/v2/pathology-demo", include_in_schema=False)
    def pathology_demo_projection(a: str = "unknown", b: str = "unknown", b_repeat: str = "unknown",
                                  threshold: float = Query(0.01, ge=0, le=1)):
        require_pathology_demo()
        fixture = settings.frontend_dir / "pathology-synthetic.json"
        try:
            reference, digest = load_reference(fixture)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=503, detail="Synthetic reference unavailable") from exc
        try:
            result = pathology_project(reference, {"a": a, "b": b, "b_repeat": b_repeat}, threshold)
            return {**result, "reference_sha256": digest}
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid synthetic overlay") from exc

    @app.get("/app.js", include_in_schema=False)
    def frontend_js():
        return FileResponse(settings.frontend_dir / "app.js", media_type="application/javascript")

    @app.get("/styles.css", include_in_schema=False)
    def frontend_css():
        return FileResponse(settings.frontend_dir / "styles.css", media_type="text/css")


_original_openapi = openapi_schema()
def custom_openapi():
    # Serve the checked-in contract as authority. The runtime routes are mounted under /api/v1,
    # matching the contract server base URL.
    return _original_openapi
app.openapi = custom_openapi

