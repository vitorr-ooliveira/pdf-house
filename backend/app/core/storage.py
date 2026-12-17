import asyncio
import shutil
import time
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import load_branding, settings
from app.core.logging_setup import logger


def get_temp_root() -> Path:
    root = Path(settings.TEMP_DIR)
    root.mkdir(parents=True, exist_ok=True)
    return root


def create_job_dir(job_id: str | None = None) -> tuple[str, Path]:
    jid = job_id or uuid.uuid4().hex
    job_dir = get_temp_root() / jid
    job_dir.mkdir(parents=True, exist_ok=True)
    return jid, job_dir


def cleanup_job_dir(job_id: str) -> None:
    job_dir = get_temp_root() / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir, ignore_errors=True)


def _safe_extension(filename: str | None, default_ext: str = ".bin") -> str:
    if not filename:
        return default_ext
    ext = Path(filename).suffix.lower()
    if ext and len(ext) <= 10 and ext[1:].isalnum():
        return ext
    return default_ext


async def save_upload(
    job_dir: Path,
    upload_file: UploadFile,
    index: int = 0,
    max_bytes: int | None = None,
    prefix: str = "input",
) -> tuple[Path, int]:
    """Salva o upload usando nome interno neutro (sem o nome original em disco)."""
    if max_bytes is None:
        branding = load_branding()
        max_bytes = branding.maxUploadMb * 1024 * 1024

    ext = _safe_extension(upload_file.filename)
    dest = job_dir / f"{prefix}_{index}{ext}"
    total = 0
    chunk_size = 1024 * 1024  # 1 MB

    try:
        with open(dest, "wb") as f:
            while True:
                chunk = await upload_file.read(chunk_size)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    f.close()
                    dest.unlink(missing_ok=True)
                    max_mb = max_bytes // (1024 * 1024)
                    raise HTTPException(
                        status_code=413,
                        detail=f"O arquivo ultrapassa o limite máximo permitido de {max_mb} MB.",
                    )
                f.write(chunk)
    finally:
        await upload_file.close()

    return dest, total


def sweep_expired_dirs(ttl_minutes: int | None = None) -> int:
    if ttl_minutes is None:
        ttl_minutes = load_branding().ttlMinutes
    cutoff = time.time() - (ttl_minutes * 60)
    root = get_temp_root()
    removed = 0
    for entry in root.iterdir():
        if not entry.is_dir():
            continue
        try:
            if entry.stat().st_mtime < cutoff:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
        except Exception:
            pass
    return removed


async def start_ttl_sweeper(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            removed = sweep_expired_dirs()
            if removed:
                logger.info(f"ttl_sweeper removed_dirs={removed}")
        except Exception as exc:
            logger.warning(f"ttl_sweeper error={exc}")
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=60.0)
        except asyncio.TimeoutError:
            pass
