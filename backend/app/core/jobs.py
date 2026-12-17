import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from app.config import settings
from app.core.logging_setup import log_job_event
from app.core.storage import cleanup_job_dir


@dataclass
class JobRecord:
    id: str
    tool: str
    status: str = "queued"  # queued | running | completed | failed
    progress: int = 0
    message: str = "Na fila para processamento..."
    output_path: Path | None = None
    output_filename: str = "documento.pdf"
    media_type: str = "application/pdf"
    error: str | None = None
    suggested_tool: str | None = None
    created_at: float = field(default_factory=time.time)
    input_bytes: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "tool": self.tool,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "outputFilename": self.output_filename if self.status == "completed" else None,
            "downloadUrl": f"/api/jobs/{self.id}/download" if self.status == "completed" else None,
            "error": self.error,
            "suggestedTool": self.suggested_tool,
        }


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="docflow-worker")
        self._heavy_semaphore = threading.Semaphore(max(1, settings.MAX_HEAVY_WORKERS))

    def create_job(
        self,
        job_id: str,
        tool: str,
        output_filename: str,
        media_type: str,
        input_bytes: int = 0,
    ) -> JobRecord:
        record = JobRecord(
            id=job_id,
            tool=tool,
            output_filename=output_filename,
            media_type=media_type,
            input_bytes=input_bytes,
        )
        with self._lock:
            self._jobs[job_id] = record
        return record

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def remove_job(self, job_id: str) -> None:
        with self._lock:
            self._jobs.pop(job_id, None)

    def update_progress(self, job_id: str, progress: int, message: str) -> None:
        with self._lock:
            rec = self._jobs.get(job_id)
            if rec:
                rec.progress = max(0, min(100, progress))
                rec.message = message

    def set_suggested_tool(self, job_id: str, tool_id: str | None) -> None:
        with self._lock:
            rec = self._jobs.get(job_id)
            if rec:
                rec.suggested_tool = tool_id

    def submit(
        self,
        job_id: str,
        fn: Callable[[Callable[[int, str], None]], tuple[Path, str | None]],
        heavy: bool = False,
    ) -> None:
        """Executa fn(progress_cb) -> (output_path, optional_note) em background."""
        rec = self.get_job(job_id)
        if not rec:
            return

        def _runner() -> None:
            started = time.time()
            with self._lock:
                rec.status = "running"
                rec.progress = 5
                rec.message = "Iniciando processamento..."

            def progress_cb(pct: int, msg: str) -> None:
                self.update_progress(job_id, pct, msg)

            try:
                if heavy:
                    progress_cb(8, "Aguardando vaga no motor de processamento...")
                    with self._heavy_semaphore:
                        out_path, note = fn(progress_cb)
                else:
                    out_path, note = fn(progress_cb)

                duration_ms = int((time.time() - started) * 1000)
                with self._lock:
                    rec.output_path = out_path
                    rec.status = "completed"
                    rec.progress = 100
                    rec.message = note or "Documento pronto para download!"
                log_job_event(
                    job_id=job_id,
                    tool=rec.tool,
                    status="completed",
                    size_bytes=rec.input_bytes,
                    duration_ms=duration_ms,
                )
            except Exception as exc:
                duration_ms = int((time.time() - started) * 1000)
                err_msg = str(exc) or "Erro inesperado ao processar o documento."
                with self._lock:
                    rec.status = "failed"
                    rec.progress = 100
                    rec.error = err_msg
                    rec.message = "Falha no processamento."
                cleanup_job_dir(job_id)
                log_job_event(
                    job_id=job_id,
                    tool=rec.tool,
                    status="failed",
                    size_bytes=rec.input_bytes,
                    duration_ms=duration_ms,
                    note=err_msg[:120],
                )

        self._executor.submit(_runner)


job_manager = JobManager()
