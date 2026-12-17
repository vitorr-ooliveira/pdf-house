import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import routes_jobs, routes_system, routes_tools
from app.config import BACKEND_DIR, settings
from app.core.logging_setup import logger
from app.core.storage import get_temp_root, start_ttl_sweeper

STATIC_DIST_DIR = BACKEND_DIR / "static_dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_temp_root()
    stop_event = asyncio.Event()
    sweeper_task = asyncio.create_task(start_ttl_sweeper(stop_event))
    logger.info("DocFlow Interno iniciado.")
    try:
        yield
    finally:
        stop_event.set()
        await sweeper_task
        logger.info("DocFlow Interno encerrado.")


def create_app() -> FastAPI:
    app = FastAPI(title="DocFlow Interno API", version="1.0.0", lifespan=lifespan)

    if settings.VITE_DEV:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(routes_system.router, prefix="/api")
    app.include_router(routes_jobs.router, prefix="/api")
    app.include_router(routes_tools.router, prefix="/api")

    if STATIC_DIST_DIR.exists():
        assets_dir = STATIC_DIST_DIR / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str):
            candidate = (STATIC_DIST_DIR / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and STATIC_DIST_DIR.resolve() in candidate.parents
            ):
                return FileResponse(str(candidate))
            return FileResponse(str(STATIC_DIST_DIR / "index.html"))

    return app


app = create_app()
