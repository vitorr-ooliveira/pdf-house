import logging
import sys


def get_logger(name: str = "docflow") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


logger = get_logger()


def log_job_event(
    job_id: str,
    tool: str,
    status: str,
    size_bytes: int | None = None,
    duration_ms: int | None = None,
    note: str | None = None,
) -> None:
    """Registra apenas metadados técnicos (nunca nomes de arquivos ou senhas)."""
    parts = [f"job={job_id}", f"tool={tool}", f"status={status}"]
    if size_bytes is not None:
        parts.append(f"size_bytes={size_bytes}")
    if duration_ms is not None:
        parts.append(f"duration_ms={duration_ms}")
    if note:
        parts.append(f"note={note}")
    logger.info(" ".join(parts))
