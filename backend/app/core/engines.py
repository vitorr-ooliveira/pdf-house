import configparser
import glob
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import settings

_cache_lock = threading.Lock()
_engines_cache: dict[str, "EngineStatus"] | None = None


def subprocess_kwargs() -> dict[str, Any]:
    """Impede abertura de janelas de console no Windows e bloqueia leitura de stdin."""
    kwargs: dict[str, Any] = {"stdin": subprocess.DEVNULL}
    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return kwargs


@dataclass
class EngineStatus:
    name: str
    available: bool
    path: str | None = None
    version: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    install_hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "available": self.available,
            "path": self.path,
            "version": self.version,
            "details": self.details,
            "installHint": self.install_hint,
        }


def _run_quick(cmd: list[str], timeout: int = 8) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
            **subprocess_kwargs(),
        )
        out = (proc.stdout or "") + "\n" + (proc.stderr or "")
        return proc.returncode, out.strip()
    except Exception as exc:
        return -1, str(exc)


def find_ghostscript() -> EngineStatus:
    candidates: list[str] = []
    if settings.GS_PATH:
        candidates.append(settings.GS_PATH)
    for name in ("gswin64c", "gswin32c", "gs"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for pattern in (
        r"C:\Program Files\gs\gs*\bin\gswin64c.exe",
        r"C:\Program Files (x86)\gs\gs*\bin\gswin32c.exe",
    ):
        candidates.extend(sorted(glob.glob(pattern), reverse=True))

    icc_available = (Path(__file__).resolve().parents[1] / "resources" / "srgb.icc").exists()

    for cand in candidates:
        p = Path(cand)
        if p.exists():
            code, out = _run_quick([str(p), "--version"])
            version = out.splitlines()[0].strip() if code == 0 and out else None
            return EngineStatus(
                name="ghostscript",
                available=True,
                path=str(p),
                version=version,
                details={"srgbIccAvailable": icc_available},
                install_hint="Instale o Ghostscript 64-bit no Windows Server (gswin64c.exe).",
            )

    return EngineStatus(
        name="ghostscript",
        available=False,
        details={"srgbIccAvailable": icc_available},
        install_hint="Instale o Ghostscript 64-bit (https://www.ghostscript.com/) e garanta que gswin64c.exe esteja no PATH ou em C:\\Program Files\\gs.",
    )


def find_tesseract() -> EngineStatus:
    candidates: list[str] = []
    if settings.TESSERACT_PATH:
        candidates.append(settings.TESSERACT_PATH)
    found = shutil.which("tesseract")
    if found:
        candidates.append(found)
    for fixed in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        candidates.append(fixed)

    for cand in candidates:
        p = Path(cand)
        if p.exists():
            code, out = _run_quick([str(p), "--version"])
            version = out.splitlines()[0].strip() if code == 0 and out else None
            _, langs_out = _run_quick([str(p), "--list-langs"])
            langs = [
                line.strip()
                for line in langs_out.splitlines()[1:]
                if line.strip() and not line.lower().startswith("list of available")
            ]
            return EngineStatus(
                name="tesseract",
                available=True,
                path=str(p),
                version=version,
                details={"languages": langs},
                install_hint="Instale o Tesseract OCR com o pacote de idioma Português (por).",
            )

    return EngineStatus(
        name="tesseract",
        available=False,
        install_hint="Instale o Tesseract OCR para Windows (UB Mannheim) com os pacotes de idioma 'por' e 'eng'.",
    )


def _read_libreoffice_version_ini(soffice_path: Path) -> str | None:
    """Lê a versão do LibreOffice via program/version.ini sem abrir processo GUI."""
    ini_path = soffice_path.parent / "version.ini"
    if not ini_path.exists():
        return None
    try:
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(ini_path, encoding="utf-8")
        if cp.has_section("Version"):
            prod_ver = cp.get("Version", "ProductVersion", fallback="").strip()
            build_id = cp.get("Version", "buildid", fallback="").strip()
            if prod_ver:
                return f"LibreOffice {prod_ver}"
            if build_id:
                return f"LibreOffice ({build_id})"
    except Exception:
        pass
    return None


def find_libreoffice() -> EngineStatus:
    candidates: list[str] = []
    if settings.LIBREOFFICE_PATH:
        candidates.append(settings.LIBREOFFICE_PATH)
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for fixed in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ):
        candidates.append(fixed)

    for cand in candidates:
        p = Path(cand)
        if p.exists():
            # Nunca executa soffice.exe --version (no Windows abre janela com 'Press Enter to continue...')
            version = _read_libreoffice_version_ini(p)
            if not version:
                soffice_com = p.with_name("soffice.com")
                if soffice_com.exists():
                    code, out = _run_quick([str(soffice_com), "--version"], timeout=10)
                    version = out.splitlines()[0].strip() if code == 0 and out else None
            return EngineStatus(
                name="libreoffice",
                available=True,
                path=str(p),
                version=version,
                install_hint="Instale o LibreOffice no Windows Server (soffice.exe).",
            )

    return EngineStatus(
        name="libreoffice",
        available=False,
        install_hint="Instale o LibreOffice para Windows no servidor para habilitar conversão de Word/Excel/PowerPoint para PDF.",
    )


def find_verapdf() -> EngineStatus:
    candidates: list[str] = []
    if settings.VERAPDF_PATH:
        candidates.append(settings.VERAPDF_PATH)
    for name in ("verapdf", "verapdf.bat"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for fixed in (
        r"C:\Program Files\veraPDF\verapdf.bat",
        r"C:\tools\verapdf\verapdf.bat",
        str(Path.home() / "verapdf" / "verapdf.bat"),
    ):
        candidates.append(fixed)

    for cand in candidates:
        p = Path(cand)
        if p.exists():
            code, out = _run_quick([str(p), "--version"], timeout=10)
            version = out.splitlines()[0].strip() if code == 0 and out else None
            return EngineStatus(
                name="verapdf",
                available=True,
                path=str(p),
                version=version,
                details={"optional": True},
                install_hint="Motor opcional para validação formal ISO 19005.",
            )

    return EngineStatus(
        name="verapdf",
        available=False,
        details={"optional": True},
        install_hint="Opcional: instale o veraPDF CLI no servidor caso deseje validação formal ISO 19005 após gerar PDF/A.",
    )


def get_all_engines_status(refresh: bool = False) -> dict[str, EngineStatus]:
    global _engines_cache
    with _cache_lock:
        if _engines_cache is not None and not refresh:
            return _engines_cache
        fresh = {
            "ghostscript": find_ghostscript(),
            "tesseract": find_tesseract(),
            "libreoffice": find_libreoffice(),
            "verapdf": find_verapdf(),
        }
        _engines_cache = fresh
        return fresh
