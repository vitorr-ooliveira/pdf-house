import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Callable

import openpyxl
import pdfplumber
from docx import Document

from app.core.engines import find_libreoffice, subprocess_kwargs


def office_to_pdf(
    input_path: Path,
    output_dir: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> Path:
    lo = find_libreoffice()
    if not lo.available or not lo.path:
        raise RuntimeError(
            "O LibreOffice (soffice.exe) não está instalado no servidor. "
            "Consulte 'Status do Servidor' para habilitar a conversão de arquivos Office."
        )

    if progress_cb:
        progress_cb(25, "Convertendo documento Office via LibreOffice...")

    profile_dir = output_dir / f"lo_profile_{uuid.uuid4().hex[:8]}"
    profile_dir.mkdir(parents=True, exist_ok=True)
    profile_uri = profile_dir.resolve().as_uri()

    lo_exe = Path(lo.path)
    lo_com = lo_exe.with_name("soffice.com")
    runner = str(lo_com) if lo_com.exists() else str(lo_exe)

    cmd = [
        runner,
        "--headless",
        "--nologo",
        "--nofirststartwizard",
        "--nodefault",
        "--norestore",
        "--nolockcheck",
        f"-env:UserInstallation={profile_uri}",
        "--convert-to",
        "pdf",
        "--outdir",
        str(output_dir),
        str(input_path),
    ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **subprocess_kwargs())
        if proc.returncode != 0:
            raise RuntimeError(f"LibreOffice retornou erro: {proc.stderr or proc.stdout}")
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)

    expected_pdf = output_dir / f"{input_path.stem}.pdf"
    if not expected_pdf.exists():
        pdfs = list(output_dir.glob("*.pdf"))
        if not pdfs:
            raise RuntimeError("O LibreOffice não gerou o arquivo PDF de saída.")
        expected_pdf = pdfs[0]

    if progress_cb:
        progress_cb(95, "Conversão concluída!")
    return expected_pdf


_SCANNED_NOTE = (
    "Este PDF parece ser um documento escaneado (imagem sem camada de texto). "
    "Execute a ferramenta OCR primeiro para torná-lo pesquisável e editável."
)


def pdf_to_word(
    input_path: Path,
    output_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> tuple[str | None, str | None]:
    """Extrai textos e tabelas do PDF para um documento Word (.docx) editável."""
    doc = Document()
    total_chars = 0
    with pdfplumber.open(str(input_path)) as pdf:
        total = len(pdf.pages)
        if total == 0:
            raise ValueError("O PDF enviado não possui páginas.")

        for idx, page in enumerate(pdf.pages):
            if progress_cb:
                pct = 15 + int(((idx + 1) / total) * 75)
                progress_cb(pct, f"Extraindo conteúdo da página {idx + 1} de {total}...")

            text = (page.extract_text() or "").strip()
            if text:
                total_chars += len(text)
                for line in text.splitlines():
                    doc.add_paragraph(line)

            tables = page.extract_tables() or []
            for tbl in tables:
                if not tbl:
                    continue
                cols = max(len(r) for r in tbl)
                if cols == 0:
                    continue
                word_tbl = doc.add_table(rows=len(tbl), cols=cols)
                word_tbl.style = "Table Grid"
                for r_idx, row in enumerate(tbl):
                    for c_idx in range(cols):
                        val = row[c_idx] if c_idx < len(row) and row[c_idx] is not None else ""
                        cell_str = str(val).strip()
                        total_chars += len(cell_str)
                        word_tbl.cell(r_idx, c_idx).text = cell_str

            if idx < total - 1:
                doc.add_page_break()

    if progress_cb:
        progress_cb(95, "Salvando arquivo Word (.docx)...")
    doc.save(str(output_path))
    if total_chars < 20:
        return _SCANNED_NOTE, "ocr"
    return None, None


def pdf_to_excel(
    input_path: Path,
    output_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> tuple[str | None, str | None]:
    """Extrai tabelas (ou linhas de texto) do PDF para uma planilha Excel (.xlsx)."""
    wb = openpyxl.Workbook()
    # Remove sheet padrão após criar ao menos uma aba
    default_ws = wb.active
    total_chars = 0

    with pdfplumber.open(str(input_path)) as pdf:
        total = len(pdf.pages)
        if total == 0:
            raise ValueError("O PDF enviado não possui páginas.")

        created_sheets = 0
        for idx, page in enumerate(pdf.pages):
            if progress_cb:
                pct = 15 + int(((idx + 1) / total) * 75)
                progress_cb(pct, f"Analisando tabelas da página {idx + 1} de {total}...")

            tables = page.extract_tables() or []
            if tables:
                for t_idx, tbl in enumerate(tables, start=1):
                    title = f"Pag{idx + 1}_Tab{t_idx}"[:31]
                    ws = wb.create_sheet(title=title)
                    created_sheets += 1
                    for row in tbl:
                        cleaned_row = [("" if cell is None else str(cell).strip()) for cell in row]
                        total_chars += sum(len(c) for c in cleaned_row)
                        ws.append(cleaned_row)
            else:
                text = (page.extract_text() or "").strip()
                if text:
                    total_chars += len(text)
                    ws = wb.create_sheet(title=f"Pagina_{idx + 1}"[:31])
                    created_sheets += 1
                    for line in text.splitlines():
                        ws.append([line])

        if created_sheets > 0 and default_ws is not None:
            wb.remove(default_ws)
        elif default_ws is not None:
            default_ws.title = "Vazio"
            default_ws.append(["Nenhum texto ou tabela extraível encontrado neste PDF."])

    if progress_cb:
        progress_cb(95, "Salvando planilha Excel (.xlsx)...")
    wb.save(str(output_path))
    if total_chars < 20:
        return _SCANNED_NOTE, "ocr"
    return None, None
