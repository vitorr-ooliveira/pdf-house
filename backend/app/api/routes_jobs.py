from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.core.jobs import job_manager
from app.core.storage import cleanup_job_dir

router = APIRouter(tags=["jobs"])


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str) -> dict:
    rec = job_manager.get_job(job_id)
    if not rec:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada ou já expirada/removida após o download.",
        )
    return rec.to_dict()


def _finalize_download(job_id: str) -> None:
    cleanup_job_dir(job_id)
    job_manager.remove_job(job_id)


@router.get("/jobs/{job_id}/download")
def download_job_output(job_id: str) -> FileResponse:
    rec = job_manager.get_job(job_id)
    if not rec:
        raise HTTPException(
            status_code=404,
            detail="Arquivo não encontrado ou já removido após o download.",
        )
    if rec.status != "completed" or not rec.output_path or not rec.output_path.exists():
        raise HTTPException(
            status_code=409,
            detail="O documento ainda não está pronto para download.",
        )

    return FileResponse(
        path=str(rec.output_path),
        filename=rec.output_filename,
        media_type=rec.media_type,
        background=BackgroundTask(_finalize_download, job_id),
    )
