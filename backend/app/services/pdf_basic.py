import base64
import io
import zipfile
from pathlib import Path
from typing import Any

import pikepdf
import pypdfium2 as pdfium


def parse_page_ranges(ranges_str: str, total_pages: int) -> list[list[int]]:
    """Converte strings como '1-3, 5, 7-9' em listas de índices 1-based por grupo."""
    cleaned = (ranges_str or "").strip()
    if not cleaned:
        raise ValueError("Informe ao menos uma página ou intervalo (ex: 1-3, 5).")

    groups: list[list[int]] = []
    for part in cleaned.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            pieces = token.split("-", 1)
            if len(pieces) != 2 or not pieces[0].strip().isdigit() or not pieces[1].strip().isdigit():
                raise ValueError(f"Intervalo inválido: '{token}'. Use o formato '1-3, 5'.")
            start = int(pieces[0].strip())
            end = int(pieces[1].strip())
            if start < 1 or end > total_pages or start > end:
                raise ValueError(
                    f"Intervalo '{token}' fora dos limites do documento (1 a {total_pages})."
                )
            groups.append(list(range(start, end + 1)))
        else:
            if not token.isdigit():
                raise ValueError(f"Número de página inválido: '{token}'.")
            num = int(token)
            if num < 1 or num > total_pages:
                raise ValueError(
                    f"Página {num} fora dos limites do documento (1 a {total_pages})."
                )
            groups.append([num])

    if not groups:
        raise ValueError("Nenhuma página válida foi informada.")
    return groups


def get_pdf_info_and_thumbnails(pdf_path: Path, max_width: int = 240) -> dict[str, Any]:
    """Gera miniaturas JPEG base64 de todas as páginas via pypdfium2."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    thumbnails: list[dict[str, Any]] = []
    try:
        total = len(pdf)
        for i in range(total):
            page = pdf[i]
            bitmap = None
            try:
                w_pt, h_pt = page.get_size()
                scale = max(0.15, min(1.5, max_width / max(w_pt, 1.0)))
                bitmap = page.render(scale=scale)
                pil_img = bitmap.to_pil().convert("RGB")
                buf = io.BytesIO()
                pil_img.save(buf, format="JPEG", quality=75)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                thumbnails.append(
                    {
                        "page": i + 1,
                        "width": pil_img.width,
                        "height": pil_img.height,
                        "dataUrl": f"data:image/jpeg;base64,{b64}",
                    }
                )
            finally:
                if bitmap is not None:
                    bitmap.close()
                page.close()
        return {"pageCount": total, "thumbnails": thumbnails}
    finally:
        pdf.close()


def merge_pdfs(input_paths: list[Path], output_path: Path) -> None:
    if len(input_paths) < 2:
        raise ValueError("Envie pelo menos 2 arquivos PDF para juntar.")
    merged = pikepdf.Pdf.new()
    try:
        for path in input_paths:
            with pikepdf.open(path) as src:
                merged.pages.extend(src.pages)
        merged.save(output_path)
    finally:
        merged.close()


def split_pdf(
    input_path: Path,
    mode: str,
    ranges_str: str,
    output_dir: Path,
) -> tuple[Path, str, str]:
    """
    Divide um PDF e retorna (output_path, filename, media_type).
    mode:
      - 'extract': extrai as páginas selecionadas para um único PDF.
      - 'split_all': gera um PDF por página dentro de um ZIP.
      - 'split_ranges': gera um PDF por intervalo informado dentro de um ZIP.
    """
    with pikepdf.open(input_path) as src:
        total = len(src.pages)
        if total == 0:
            raise ValueError("O PDF enviado não possui páginas.")

        if mode == "extract":
            groups = parse_page_ranges(ranges_str, total)
            flat_pages = [p for g in groups for p in g]
            out_pdf_path = output_dir / "paginas_extraidas.pdf"
            out_pdf = pikepdf.Pdf.new()
            try:
                for p_num in flat_pages:
                    out_pdf.pages.append(src.pages[p_num - 1])
                out_pdf.save(out_pdf_path)
            finally:
                out_pdf.close()
            return out_pdf_path, "paginas_extraidas.pdf", "application/pdf"

        if mode == "split_all":
            zip_path = output_dir / "paginas_divididas.zip"
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for idx in range(total):
                    single = pikepdf.Pdf.new()
                    try:
                        single.pages.append(src.pages[idx])
                        part_path = output_dir / f"pagina_{idx + 1:03d}.pdf"
                        single.save(part_path)
                    finally:
                        single.close()
                    zf.write(part_path, arcname=part_path.name)
                    part_path.unlink(missing_ok=True)
            return zip_path, "paginas_divididas.zip", "application/zip"

        if mode == "split_ranges":
            groups = parse_page_ranges(ranges_str, total)
            zip_path = output_dir / "documentos_divididos.zip"
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for idx, group in enumerate(groups, start=1):
                    part_pdf = pikepdf.Pdf.new()
                    try:
                        for p_num in group:
                            part_pdf.pages.append(src.pages[p_num - 1])
                        part_path = output_dir / f"parte_{idx:02d}.pdf"
                        part_pdf.save(part_path)
                    finally:
                        part_pdf.close()
                    zf.write(part_path, arcname=part_path.name)
                    part_path.unlink(missing_ok=True)
            return zip_path, "documentos_divididos.zip", "application/zip"

        raise ValueError(f"Modo de divisão desconhecido: '{mode}'.")


def organize_pdf(
    input_path: Path,
    pages_spec: list[dict[str, int]],
    output_path: Path,
) -> None:
    """Reordena, gira e remove páginas conforme pages_spec = [{page: 1-based, rotate: 0|90|180|270}]."""
    if not pages_spec:
        raise ValueError("Mantenha pelo menos uma página no documento final.")

    with pikepdf.open(input_path) as src:
        total = len(src.pages)
        out_pdf = pikepdf.Pdf.new()
        try:
            for item in pages_spec:
                p_num = int(item.get("page", 0))
                rot = int(item.get("rotate", 0)) % 360
                if p_num < 1 or p_num > total:
                    raise ValueError(f"Página {p_num} inválida (documento tem {total} páginas).")
                out_pdf.pages.append(src.pages[p_num - 1])
                if rot != 0:
                    out_pdf.pages[-1].rotate(rot, relative=True)
            out_pdf.save(output_path)
        finally:
            out_pdf.close()
