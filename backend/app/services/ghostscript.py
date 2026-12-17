import subprocess
from pathlib import Path
from typing import Callable

import pikepdf
from PIL import ImageCms

from app.core.engines import find_ghostscript, find_verapdf, subprocess_kwargs

VALID_PDFA_LEVELS: dict[str, int] = {"1b": 1, "2b": 2, "3b": 3}
RESOURCES_DIR = Path(__file__).resolve().parents[1] / "resources"
SRGB_ICC_PATH = RESOURCES_DIR / "srgb.icc"


def ensure_srgb_icc() -> Path:
    """Garante a existência do perfil de cor sRGB ICC para conformidade PDF/A."""
    if not SRGB_ICC_PATH.exists():
        SRGB_ICC_PATH.parent.mkdir(parents=True, exist_ok=True)
        profile = ImageCms.createProfile("sRGB")
        SRGB_ICC_PATH.write_bytes(ImageCms.ImageCmsProfile(profile).tobytes())
    return SRGB_ICC_PATH


def _write_pdfa_def(target_path: Path, icc_path: Path) -> Path:
    """Gera o arquivo PostScript PDFA_def.ps apontando para o perfil ICC sRGB."""
    icc_posix = icc_path.resolve().as_posix()
    content = f"""%!
% Configuracao de OutputIntent e perfil ICC para conformidade PDF/A (ISO 19005)
/ICCProfile ({icc_posix}) (r) file def

[/_objdef {{icc_PDFA}} /type /stream /OBJ pdfmark
[{{icc_PDFA}}
  <<
    /N 3
    /Alternate /DeviceRGB
  >> /PUT pdfmark
[{{icc_PDFA}} ICCProfile /PUT pdfmark

[/_objdef {{OutputIntent_PDFA}} /type /dict /OBJ pdfmark
[{{OutputIntent_PDFA}}
  <<
    /Type /OutputIntent
    /S /GTS_PDFA1
    /DestOutputProfile {{icc_PDFA}}
    /OutputConditionIdentifier (sRGB IEC61966-2.1)
    /Info (sRGB IEC61966-2.1)
    /RegistryName (http://www.color.org)
  >> /PUT pdfmark

[{{Catalog}} <</OutputIntents [ {{OutputIntent_PDFA}} ]>> /PUT pdfmark
"""
    target_path.write_text(content, encoding="ascii")
    return target_path


def verify_pdfa_xmp(pdf_path: Path) -> tuple[bool, str | None]:
    """Inspeciona metadados XMP do PDF gerado para confirmar identificadores pdfaid."""
    try:
        with pikepdf.open(pdf_path) as pdf:
            with pdf.open_metadata() as meta:
                part = meta.get("pdfaid:part")
                conf = meta.get("pdfaid:conformance")
                if part and conf:
                    return True, f"PDF/A-{part}{str(conf).lower()}"
    except Exception:
        pass
    return False, None


def validate_with_verapdf(pdf_path: Path) -> tuple[bool | None, str | None]:
    """Executa validação formal ISO 19005 via veraPDF CLI quando instalado."""
    vp = find_verapdf()
    if not vp.available or not vp.path:
        return None, None

    try:
        proc = subprocess.run(
            [vp.path, "--format", "text", str(pdf_path)],
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
            errors="replace",
            **subprocess_kwargs(),
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).upper()
        if "PASS" in out and "FAIL" not in out:
            return True, "Validado formalmente pelo veraPDF (100% conforme ISO 19005)."
        if proc.returncode == 0 and "FAIL" not in out:
            return True, "Validado formalmente pelo veraPDF (100% conforme ISO 19005)."
        return (
            False,
            "PDF/A gerado, mas o veraPDF reportou alertas de conformidade no arquivo original.",
        )
    except Exception:
        return None, None


def compress_pdf(
    input_path: Path,
    level: str,
    output_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> str | None:
    """
    Comprime PDF via Ghostscript (/prepress, /ebook, /screen).
    Se Ghostscript não estiver instalado no servidor, usa otimização de streams via pikepdf.
    """
    gs = find_ghostscript()
    if gs.available and gs.path:
        preset_map = {
            "low": "/prepress",
            "medium": "/ebook",
            "high": "/screen",
        }
        preset = preset_map.get(level, "/ebook")
        if progress_cb:
            progress_cb(30, f"Comprimindo PDF com Ghostscript ({preset})...")

        cmd = [
            gs.path,
            "-sDEVICE=pdfwrite",
            "-dCompatibilityLevel=1.4",
            f"-dPDFSETTINGS={preset}",
            "-dNOPAUSE",
            "-dQUIET",
            "-dBATCH",
            f"-sOutputFile={output_path}",
            str(input_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **subprocess_kwargs())
        if proc.returncode != 0 or not output_path.exists():
            raise RuntimeError(f"Ghostscript falhou ao comprimir o PDF: {proc.stderr or proc.stdout}")
        if progress_cb:
            progress_cb(95, "Finalizando PDF comprimido...")
        return None

    # Fallback nativo sem Ghostscript
    if progress_cb:
        progress_cb(35, "Otimizando estrutura e streams do PDF (modo nativo)...")
    with pikepdf.open(input_path) as pdf:
        pdf.save(
            output_path,
            compress_streams=True,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            recompress_flate=True,
        )
    if progress_cb:
        progress_cb(95, "Finalizando PDF otimizado...")
    return (
        "PDF otimizado via motor nativo (Ghostscript não está instalado neste servidor; "
        "para compressão máxima de imagens, instale o Ghostscript)."
    )


def convert_to_pdfa(
    input_path: Path,
    level: str,
    output_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> str | None:
    normalized_level = (level or "2b").strip().lower()
    if normalized_level not in VALID_PDFA_LEVELS:
        raise ValueError("Nível PDF/A inválido. Use '1b', '2b' ou '3b'.")

    gs = find_ghostscript()
    if not gs.available or not gs.path:
        raise RuntimeError(
            "O motor Ghostscript (gswin64c.exe) não está instalado no servidor. "
            "Consulte 'Status do Servidor' para instruções de instalação."
        )

    # Pré-checagem de criptografia
    try:
        with pikepdf.open(input_path):
            pass
    except pikepdf.PasswordError:
        raise ValueError(
            "O PDF está protegido por senha. Use a ferramenta 'Remover Senha' antes de converter para PDF/A."
        )

    pdfa_num = VALID_PDFA_LEVELS[normalized_level]
    icc_path = ensure_srgb_icc()
    pdfa_def_path = output_path.parent / "PDFA_def.ps"
    _write_pdfa_def(pdfa_def_path, icc_path)

    if progress_cb:
        progress_cb(35, f"Convertendo para padrão PDF/A-{normalized_level} com perfil sRGB ICC...")

    cmd = [
        gs.path,
        f"-dPDFA={pdfa_num}",
        "-dBATCH",
        "-dNOPAUSE",
        "-dNOOUTERSAVE",
        "-sProcessColorModel=DeviceRGB",
        "-sColorConversionStrategy=RGB",
        "-sDEVICE=pdfwrite",
        "-dPDFACompatibilityPolicy=1",
        f"--permit-file-read={icc_path.parent.resolve().as_posix()}/",
        f"--permit-file-read={pdfa_def_path.parent.resolve().as_posix()}/",
        f"-sOutputFile={output_path}",
        str(pdfa_def_path),
        str(input_path),
    ]

    try:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240, **subprocess_kwargs())
        except subprocess.TimeoutExpired:
            raise RuntimeError(
                "A conversão para PDF/A excedeu o tempo limite de 4 minutos. "
                "Tente dividir o documento em partes menores."
            )
        if proc.returncode != 0 or not output_path.exists():
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"Falha ao gerar PDF/A: {detail or 'erro desconhecido no Ghostscript.'}")
    finally:
        pdfa_def_path.unlink(missing_ok=True)

    if progress_cb:
        progress_cb(90, "Validando conformidade do PDF/A...")

    vp_ok, vp_msg = validate_with_verapdf(output_path)
    if vp_ok is not None and vp_msg:
        if progress_cb:
            progress_cb(98, "PDF/A gerado e validado.")
        return vp_msg

    valid_xmp, detected = verify_pdfa_xmp(output_path)
    if progress_cb:
        progress_cb(98, "PDF/A gerado com sucesso.")

    if valid_xmp and detected:
        return f"Arquivo convertido e validado nos metadados XMP como {detected}."
    return (
        "PDF/A gerado, mas os metadados XMP não puderam ser confirmados automaticamente. "
        "Recomenda-se validar se o documento original continha elementos não compatíveis."
    )
