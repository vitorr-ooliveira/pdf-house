import io
from pathlib import Path

import pikepdf
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def _page_dimensions(page: pikepdf.Page) -> tuple[float, float]:
    box = page.mediabox
    w = float(box[2]) - float(box[0])
    h = float(box[3]) - float(box[1])
    return max(w, 10.0), max(h, 10.0)


def _overlay_bytes(target_page: pikepdf.Page, overlay_pdf_bytes: bytes) -> None:
    with pikepdf.open(io.BytesIO(overlay_pdf_bytes)) as ov_pdf:
        target_page.add_overlay(ov_pdf.pages[0])


def add_watermark(
    input_path: Path,
    text: str,
    opacity: float,
    angle: int,
    font_size: int,
    color_hex: str,
    output_path: Path,
) -> None:
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Informe o texto da marca d'água.")

    opacity = max(0.05, min(1.0, opacity))
    font_size = max(10, min(140, font_size))
    try:
        color = HexColor(color_hex or "#64748B")
    except Exception:
        color = HexColor("#64748B")

    with pikepdf.open(input_path) as pdf:
        for page in pdf.pages:
            w, h = _page_dimensions(page)
            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=(w, h))
            c.saveState()
            c.setFillColor(color)
            c.setFillAlpha(opacity)
            c.setFont("Helvetica-Bold", font_size)
            c.translate(w / 2.0, h / 2.0)
            c.rotate(angle)
            c.drawCentredString(0, -font_size / 3.0, cleaned)
            c.restoreState()
            c.save()
            _overlay_bytes(page, buf.getvalue())
        pdf.save(output_path)


def add_page_numbers(
    input_path: Path,
    position: str,
    start_number: int,
    fmt_template: str,
    font_size: int,
    output_path: Path,
) -> None:
    font_size = max(7, min(32, font_size))
    template = (fmt_template or "{n} / {total}").strip() or "{n} / {total}"
    margin_x = 32.0
    margin_y = 24.0

    with pikepdf.open(input_path) as pdf:
        total = len(pdf.pages)
        for idx, page in enumerate(pdf.pages):
            w, h = _page_dimensions(page)
            num = start_number + idx
            label = template.replace("{n}", str(num)).replace("{total}", str(total + start_number - 1))

            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=(w, h))
            c.setFont("Helvetica", font_size)
            c.setFillColor(HexColor("#1E293B"))

            y = margin_y if position.startswith("bottom") else h - margin_y - font_size * 0.4
            if position.endswith("left"):
                c.drawString(margin_x, y, label)
            elif position.endswith("center"):
                c.drawCentredString(w / 2.0, y, label)
            else:
                c.drawRightString(w - margin_x, y, label)

            c.save()
            _overlay_bytes(page, buf.getvalue())
        pdf.save(output_path)


def add_visual_signature(
    input_path: Path,
    image_path: Path,
    page_mode: str,
    page_number: int,
    x_pct: float,
    y_pct: float,
    width_pct: float,
    output_path: Path,
) -> None:
    """Estampa uma imagem de assinatura/carimbo nas páginas selecionadas."""
    with Image.open(image_path) as sig_img:
        if sig_img.mode not in ("RGBA", "RGB"):
            sig_img = sig_img.convert("RGBA")
        img_w, img_h = sig_img.size
        aspect = img_h / max(img_w, 1)
        img_buf = io.BytesIO()
        sig_img.save(img_buf, format="PNG")
        img_bytes = img_buf.getvalue()

    x_pct = max(0.0, min(95.0, x_pct))
    y_pct = max(0.0, min(95.0, y_pct))
    width_pct = max(5.0, min(80.0, width_pct))

    with pikepdf.open(input_path) as pdf:
        total = len(pdf.pages)
        if total == 0:
            raise ValueError("O PDF não possui páginas.")

        if page_mode == "first":
            targets = {0}
        elif page_mode == "last":
            targets = {total - 1}
        elif page_mode == "all":
            targets = set(range(total))
        elif page_mode == "specific":
            if page_number < 1 or page_number > total:
                raise ValueError(f"Página {page_number} fora dos limites (1 a {total}).")
            targets = {page_number - 1}
        else:
            targets = {total - 1}

        for idx in targets:
            page = pdf.pages[idx]
            w, h = _page_dimensions(page)
            draw_w = w * (width_pct / 100.0)
            draw_h = draw_w * aspect
            draw_x = min(w - draw_w, max(0.0, w * (x_pct / 100.0)))
            # y_pct medido a partir do topo para ser intuitivo ao usuário
            draw_y = max(0.0, min(h - draw_h, h - (h * (y_pct / 100.0)) - draw_h))

            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=(w, h))
            c.drawImage(
                ImageReader(io.BytesIO(img_bytes)),
                draw_x,
                draw_y,
                width=draw_w,
                height=draw_h,
                mask="auto",
            )
            c.save()
            _overlay_bytes(page, buf.getvalue())

        pdf.save(output_path)
