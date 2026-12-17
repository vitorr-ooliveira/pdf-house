import subprocess
from pathlib import Path
from typing import Callable

import pikepdf
import pypdfium2 as pdfium

from app.core.engines import find_tesseract, subprocess_kwargs


def ocr_to_searchable_pdf(
    input_path: Path,
    is_image: bool,
    lang: str,
    output_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> None:
    """Executa OCR via Tesseract e gera um PDF pesquisável."""
    tess = find_tesseract()
    if not tess.available or not tess.path:
        raise RuntimeError(
            "O motor Tesseract OCR não está instalado no servidor. "
            "Consulte 'Status do Servidor' para instruções de instalação."
        )

    lang = (lang or "por+eng").strip()
    work_dir = output_path.parent / "ocr_tmp"
    work_dir.mkdir(parents=True, exist_ok=True)

    page_pdfs: list[Path] = []
    try:
        if is_image:
            if progress_cb:
                progress_cb(40, "Reconhecendo texto da imagem via Tesseract OCR...")
            out_base = work_dir / "page_001"
            cmd = [tess.path, str(input_path), str(out_base), "-l", lang, "pdf"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **subprocess_kwargs())
            out_pdf = work_dir / "page_001.pdf"
            if proc.returncode != 0 or not out_pdf.exists():
                raise RuntimeError(f"Tesseract falhou: {proc.stderr or proc.stdout}")
            out_pdf.replace(output_path)
            if progress_cb:
                progress_cb(95, "OCR concluído!")
            return

        pdf = pdfium.PdfDocument(str(input_path))
        try:
            total = len(pdf)
            if total == 0:
                raise ValueError("O PDF enviado não possui páginas.")

            scale = 250.0 / 72.0
            for idx in range(total):
                if progress_cb:
                    pct = 15 + int(((idx + 1) / total) * 75)
                    progress_cb(pct, f"Executando OCR na página {idx + 1} de {total}...")

                page = pdf[idx]
                bitmap = None
                img_path = work_dir / f"page_{idx + 1:04d}.png"
                try:
                    bitmap = page.render(scale=scale)
                    pil_img = bitmap.to_pil().convert("RGB")
                    pil_img.save(img_path, format="PNG")
                finally:
                    if bitmap is not None:
                        bitmap.close()
                    page.close()

                out_base = work_dir / f"page_{idx + 1:04d}"
                cmd = [tess.path, str(img_path), str(out_base), "-l", lang, "pdf"]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **subprocess_kwargs())
                img_path.unlink(missing_ok=True)
                part_pdf = work_dir / f"page_{idx + 1:04d}.pdf"
                if proc.returncode != 0 or not part_pdf.exists():
                    raise RuntimeError(
                        f"Tesseract falhou na página {idx + 1}: {proc.stderr or proc.stdout}"
                    )
                page_pdfs.append(part_pdf)
        finally:
            pdf.close()

        if progress_cb:
            progress_cb(94, "Unindo páginas pesquisáveis...")
        merged = pikepdf.Pdf.new()
        try:
            for p_path in page_pdfs:
                with pikepdf.open(p_path) as src:
                    merged.pages.extend(src.pages)
            merged.save(output_path)
        finally:
            merged.close()
    finally:
        for p in work_dir.glob("*"):
            p.unlink(missing_ok=True)
        work_dir.rmdir()
