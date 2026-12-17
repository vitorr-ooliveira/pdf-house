import json
from pathlib import Path
from typing import Any
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]


class BrandingConfig(BaseModel):
    appName: str = "DocFlow Interno"
    subtitle: str = "Central de documentos da empresa — 100% na rede interna"
    primaryColor: str = "#1E4ED8"
    logoUrl: str = ""
    maxUploadMb: int = 100
    ttlMinutes: int = 15


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    HOST: str = "0.0.0.0"
    PORT: int = 8080
    TEMP_DIR: str = str(BACKEND_DIR / ".tmp_jobs")
    BRANDING_FILE: str = str(PROJECT_ROOT / "config" / "branding.json")
    GS_PATH: str = ""
    TESSERACT_PATH: str = ""
    LIBREOFFICE_PATH: str = ""
    VERAPDF_PATH: str = ""
    MAX_HEAVY_WORKERS: int = 2
    VITE_DEV: bool = False


settings = Settings()


def load_branding() -> BrandingConfig:
    path = Path(settings.BRANDING_FILE)
    if path.exists():
        try:
            raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            return BrandingConfig(**raw)
        except Exception:
            pass
    return BrandingConfig()
