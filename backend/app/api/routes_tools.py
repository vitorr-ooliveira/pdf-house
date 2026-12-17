import json
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.engines import find_ghostscript, find_libreoffice, find_tesseract
from app.core.jobs import job_manager
from app.core.storage import cleanup_job_dir, create_job_dir, save_upload
from app.services import ghostscript, images, ocr, office, pdf_basic, pdf_edit, pdf_security

router = APIRouter(prefix="/tools", tags=["tools"])


def _require_engine(engine_key: str) -> None:
    if engine_key == "ghostscript":
        st = find_ghostscript()
        if not st.available:
            raise HTTPException(
                status_code=503,
                detail="Ghostscript não está instalado neste servidor. Acesse 'Status do Servidor' para configurar.",
            )
    elif engine_key == "tesseract":
        st = find_tesseract()
        if not st.available:
            raise HTTPException(
                status_code=503,
                detail="Tesseract OCR não está instalado neste servidor. Acesse 'Status do Servidor' para configurar.",
            )
    elif engine_key == "libreoffice":
        st = find_libreoffice()
        if not st.available:
            raise HTTPException(
                status_code=503,
                detail="LibreOffice não está instalado neste servidor. Acesse 'Status do Servidor' para configurar.",
            )


@router.post("/thumbnails")
async def generate_thumbnails(file: UploadFile = File(...)) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        pdf_path, _ = await save_upload(job_dir, file, index=0)
        return pdf_basic.get_pdf_info_and_thumbnails(pdf_path)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Não foi possível ler o PDF: {exc}")
    finally:
        cleanup_job_dir(job_id)


@router.post("/merge")
async def tool_merge(files: list[UploadFile] = File(...)) -> dict:
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Envie pelo menos 2 arquivos PDF para juntar.")

    job_id, job_dir = create_job_dir()
    saved: list[Path] = []
    total_bytes = 0
    try:
        for idx, f in enumerate(files):
            p, sz = await save_upload(job_dir, f, index=idx)
            saved.append(p)
            total_bytes += sz
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_unido.pdf"
    job_manager.create_job(job_id, "merge", "documento_unido.pdf", "application/pdf", total_bytes)

    def _run(cb):
        cb(30, "Unindo arquivos PDF...")
        pdf_basic.merge_pdfs(saved, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/split")
async def tool_split(
    file: UploadFile = File(...),
    mode: str = Form("extract"),
    ranges: str = Form(""),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    is_zip = mode in ("split_all", "split_ranges")
    default_name = "paginas_divididas.zip" if is_zip else "paginas_extraidas.pdf"
    default_mime = "application/zip" if is_zip else "application/pdf"
    job_manager.create_job(job_id, "split", default_name, default_mime, sz)

    def _run(cb):
        cb(35, "Dividindo páginas do PDF...")
        out_path, fname, mime = pdf_basic.split_pdf(in_path, mode, ranges, job_dir)
        rec = job_manager.get_job(job_id)
        if rec:
            rec.output_filename = fname
            rec.media_type = mime
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/organize")
async def tool_organize(
    file: UploadFile = File(...),
    pages_json: str = Form(...),
) -> dict:
    try:
        pages_spec = json.loads(pages_json)
        if not isinstance(pages_spec, list):
            raise ValueError()
    except Exception:
        raise HTTPException(status_code=400, detail="Especificação de páginas inválida.")

    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_organizado.pdf"
    job_manager.create_job(job_id, "organize", "documento_organizado.pdf", "application/pdf", sz)

    def _run(cb):
        cb(40, "Reorganizando e girando páginas...")
        pdf_basic.organize_pdf(in_path, pages_spec, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/compress")
async def tool_compress(
    file: UploadFile = File(...),
    level: str = Form("medium"),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_comprimido.pdf"
    job_manager.create_job(job_id, "compress", "documento_comprimido.pdf", "application/pdf", sz)

    def _run(cb):
        note = ghostscript.compress_pdf(in_path, level, out_path, cb)
        return out_path, note

    job_manager.submit(job_id, _run, heavy=True)
    return {"jobId": job_id}


@router.post("/unlock")
async def tool_unlock(
    file: UploadFile = File(...),
    password: str = Form(""),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_desbloqueado.pdf"
    job_manager.create_job(job_id, "unlock", "documento_desbloqueado.pdf", "application/pdf", sz)

    def _run(cb):
        cb(40, "Removendo senha e restrições...")
        pdf_security.unlock_pdf(in_path, password, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/protect")
async def tool_protect(
    file: UploadFile = File(...),
    user_password: str = Form(""),
    owner_password: str = Form(""),
    allow_print: bool = Form(True),
    allow_copy: bool = Form(False),
) -> dict:
    if not user_password and not owner_password:
        raise HTTPException(
            status_code=400,
            detail="Informe ao menos uma senha (abertura ou permissões) para proteger o PDF.",
        )

    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_protegido.pdf"
    job_manager.create_job(job_id, "protect", "documento_protegido.pdf", "application/pdf", sz)

    def _run(cb):
        cb(40, "Aplicando criptografia AES-256...")
        pdf_security.protect_pdf(
            in_path, user_password, owner_password, allow_print, allow_copy, out_path
        )
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/images-to-pdf")
async def tool_images_to_pdf(files: list[UploadFile] = File(...)) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="Envie pelo menos uma imagem.")

    job_id, job_dir = create_job_dir()
    saved: list[Path] = []
    total_bytes = 0
    try:
        for idx, f in enumerate(files):
            p, sz = await save_upload(job_dir, f, index=idx)
            saved.append(p)
            total_bytes += sz
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "imagens_convertidas.pdf"
    job_manager.create_job(
        job_id, "images-to-pdf", "imagens_convertidas.pdf", "application/pdf", total_bytes
    )

    def _run(cb):
        cb(40, "Convertendo imagens para PDF...")
        images.images_to_pdf(saved, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/pdf-to-images")
async def tool_pdf_to_images(
    file: UploadFile = File(...),
    fmt: str = Form("png"),
    dpi: int = Form(150),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "paginas_imagens.zip"
    job_manager.create_job(job_id, "pdf-to-images", "paginas_imagens.zip", "application/zip", sz)

    def _run(cb):
        cb(35, f"Renderizando páginas em {fmt.upper()} ({dpi} DPI)...")
        images.pdf_to_images(in_path, fmt, dpi, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/office-to-pdf")
async def tool_office_to_pdf(file: UploadFile = File(...)) -> dict:
    _require_engine("libreoffice")
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    job_manager.create_job(job_id, "office-to-pdf", "documento_convertido.pdf", "application/pdf", sz)

    def _run(cb):
        out_path = office.office_to_pdf(in_path, job_dir, cb)
        return out_path, None

    job_manager.submit(job_id, _run, heavy=True)
    return {"jobId": job_id}


@router.post("/pdf-to-word")
async def tool_pdf_to_word(file: UploadFile = File(...)) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_convertido.docx"
    mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    job_manager.create_job(job_id, "pdf-to-word", "documento_convertido.docx", mime, sz)

    def _run(cb):
        note, suggested = office.pdf_to_word(in_path, out_path, cb)
        if suggested:
            job_manager.set_suggested_tool(job_id, suggested)
        return out_path, note

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/pdf-to-excel")
async def tool_pdf_to_excel(file: UploadFile = File(...)) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "planilha_extraida.xlsx"
    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    job_manager.create_job(job_id, "pdf-to-excel", "planilha_extraida.xlsx", mime, sz)

    def _run(cb):
        note, suggested = office.pdf_to_excel(in_path, out_path, cb)
        if suggested:
            job_manager.set_suggested_tool(job_id, suggested)
        return out_path, note

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/ocr")
async def tool_ocr(
    file: UploadFile = File(...),
    lang: str = Form("por+eng"),
) -> dict:
    _require_engine("tesseract")
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    is_image = in_path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
    out_path = job_dir / "documento_ocr_pesquisavel.pdf"
    job_manager.create_job(
        job_id, "ocr", "documento_ocr_pesquisavel.pdf", "application/pdf", sz
    )

    def _run(cb):
        ocr.ocr_to_searchable_pdf(in_path, is_image, lang, out_path, cb)
        return out_path, None

    job_manager.submit(job_id, _run, heavy=True)
    return {"jobId": job_id}


@router.post("/pdfa")
async def tool_pdfa(
    file: UploadFile = File(...),
    level: str = Form("2b"),
) -> dict:
    normalized_level = (level or "2b").strip().lower()
    if normalized_level not in ghostscript.VALID_PDFA_LEVELS:
        raise HTTPException(
            status_code=400,
            detail="Nível PDF/A inválido. Use '1b', '2b' ou '3b'.",
        )

    _require_engine("ghostscript")
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / f"documento_pdfa_{normalized_level}.pdf"
    job_manager.create_job(
        job_id, "pdfa", f"documento_pdfa_{normalized_level}.pdf", "application/pdf", sz
    )

    def _run(cb):
        note = ghostscript.convert_to_pdfa(in_path, normalized_level, out_path, cb)
        return out_path, note

    job_manager.submit(job_id, _run, heavy=True)
    return {"jobId": job_id}


@router.post("/watermark")
async def tool_watermark(
    file: UploadFile = File(...),
    text: str = Form("CONFIDENCIAL"),
    opacity: float = Form(0.25),
    angle: int = Form(45),
    font_size: int = Form(52),
    color_hex: str = Form("#64748B"),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_marca_dagua.pdf"
    job_manager.create_job(job_id, "watermark", "documento_marca_dagua.pdf", "application/pdf", sz)

    def _run(cb):
        cb(45, "Aplicando marca d'água...")
        pdf_edit.add_watermark(in_path, text, opacity, angle, font_size, color_hex, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/page-numbers")
async def tool_page_numbers(
    file: UploadFile = File(...),
    position: str = Form("bottom-right"),
    start_number: int = Form(1),
    fmt_template: str = Form("{n} / {total}"),
    font_size: int = Form(10),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz = await save_upload(job_dir, file, index=0)
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_numerado.pdf"
    job_manager.create_job(job_id, "page-numbers", "documento_numerado.pdf", "application/pdf", sz)

    def _run(cb):
        cb(45, "Numerando páginas...")
        pdf_edit.add_page_numbers(in_path, position, start_number, fmt_template, font_size, out_path)
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}


@router.post("/sign-visual")
async def tool_sign_visual(
    file: UploadFile = File(...),
    signature: UploadFile = File(...),
    page_mode: str = Form("last"),
    page_number: int = Form(1),
    x_pct: float = Form(65.0),
    y_pct: float = Form(80.0),
    width_pct: float = Form(25.0),
) -> dict:
    job_id, job_dir = create_job_dir()
    try:
        in_path, sz1 = await save_upload(job_dir, file, index=0, prefix="doc")
        sig_path, sz2 = await save_upload(job_dir, signature, index=0, prefix="sig")
    except Exception:
        cleanup_job_dir(job_id)
        raise

    out_path = job_dir / "documento_assinado.pdf"
    job_manager.create_job(
        job_id, "sign-visual", "documento_assinado.pdf", "application/pdf", sz1 + sz2
    )

    def _run(cb):
        cb(45, "Aplicando assinatura visual...")
        pdf_edit.add_visual_signature(
            in_path, sig_path, page_mode, page_number, x_pct, y_pct, width_pct, out_path
        )
        return out_path, None

    job_manager.submit(job_id, _run)
    return {"jobId": job_id}
