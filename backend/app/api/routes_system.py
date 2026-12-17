import sys
from fastapi import APIRouter

from app.config import load_branding
from app.core.engines import get_all_engines_status

router = APIRouter(tags=["system"])


@router.get("/config")
def get_public_config() -> dict:
    return load_branding().model_dump()


@router.get("/health")
def get_health(refresh: bool = False) -> dict:
    engines = get_all_engines_status(refresh=refresh)
    core_keys = ("ghostscript", "tesseract", "libreoffice")
    all_ready = all(engines[k].available for k in core_keys if k in engines)
    return {
        "status": "ok" if all_ready else "degraded",
        "pythonVersion": sys.version.split()[0],
        "engines": {k: v.to_dict() for k, v in engines.items()},
    }
