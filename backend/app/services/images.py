import io
import zipfile
from pathlib import Path

import img2pdf
import pypdfium2 as pdfium
from PIL import Image, ImageOps


def images_to_pdf(image_paths: list[Path], output_path: Path) -> None:
    if not image_paths:
        raise ValueError("Envie pelo menos uma imagem para converter em PDF.")

    converted_streams: list[bytes] = []
    for path in image_paths:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
                rgb_img = background
            elif img.mode != "RGB":
                rgb_img = img.convert("RGB")
            else:
                rgb_img = img

            buf = io.BytesIO()
            rgb_img.save(buf, format="JPEG", quality=92)
            converted_streams.append(buf.getvalue())

    pdf_bytes = img2pdf.convert(converted_streams)
    output_path.write_bytes(pdf_bytes)


def pdf_to_images(
    input_path: Path,
    fmt: str,
    dpi: int,
    output_zip_path: Path,
) -> None:
    ext = "png" if fmt.lower() == "png" else "jpg"
    pil_fmt = "PNG" if ext == "png" else "JPEG"
    dpi = max(72, min(300, dpi))
    scale = dpi / 72.0

    pdf = pdfium.PdfDocument(str(input_path))
    try:
        total = len(pdf)
        if total == 0:
            raise ValueError("O PDF enviado não possui páginas.")

        with zipfile.ZipFile(output_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for i in range(total):
                page = pdf[i]
                bitmap = None
                try:
                    bitmap = page.render(scale=scale)
                    pil_img = bitmap.to_pil()
                    if pil_fmt == "JPEG" and pil_img.mode != "RGB":
                        pil_img = pil_img.convert("RGB")
                    buf = io.BytesIO()
                    save_kwargs = {"quality": 90} if pil_fmt == "JPEG" else {}
                    pil_img.save(buf, format=pil_fmt, **save_kwargs)
                    zf.writestr(f"pagina_{i + 1:03d}.{ext}", buf.getvalue())
                finally:
                    if bitmap is not None:
                        bitmap.close()
                    page.close()
    finally:
        pdf.close()
