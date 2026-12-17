import io
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pikepdf
import pytest

from app.core.engines import EngineStatus, find_ghostscript
from tests.conftest import make_pdf_bytes, wait_for_job


def _fake_gs_available() -> EngineStatus:
    return EngineStatus(name="ghostscript", available=True, path=r"C:\gs\gswin64c.exe")


def _fake_gs_missing() -> EngineStatus:
    return EngineStatus(name="ghostscript", available=False, install_hint="Instale o Ghostscript.")


def test_pdfa_invalid_level_returns_400(client):
    pdf_bytes = make_pdf_bytes(["Teste"])
    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"level": "9z"},
    )
    assert res.status_code == 400
    assert "Nível PDF/A inválido" in res.json()["detail"]


def test_pdfa_without_ghostscript_returns_503(client, monkeypatch):
    monkeypatch.setattr("app.api.routes_tools.find_ghostscript", _fake_gs_missing)
    pdf_bytes = make_pdf_bytes(["Teste"])
    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"level": "2b"},
    )
    assert res.status_code == 503
    assert "Ghostscript" in res.json()["detail"]


def test_pdfa_rejects_encrypted_pdf(client, monkeypatch):
    monkeypatch.setattr("app.api.routes_tools.find_ghostscript", _fake_gs_available)
    monkeypatch.setattr("app.services.ghostscript.find_ghostscript", _fake_gs_available)

    # Create encrypted PDF in memory
    src_bytes = make_pdf_bytes(["Protegido"])
    enc_buf = io.BytesIO()
    with pikepdf.open(io.BytesIO(src_bytes)) as pdf:
        pdf.save(
            enc_buf,
            encryption=pikepdf.Encryption(user="1234", owner="1234", R=6),
        )

    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("enc.pdf", enc_buf.getvalue(), "application/pdf")},
        data={"level": "2b"},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "failed"
    assert "Remover Senha" in (job["error"] or "")


def test_pdfa_command_generation_and_xmp_check(client, monkeypatch):
    monkeypatch.setattr("app.api.routes_tools.find_ghostscript", _fake_gs_available)
    monkeypatch.setattr("app.services.ghostscript.find_ghostscript", _fake_gs_available)

    captured: dict[str, list[str]] = {}
    pdfa_def_existed_during_call = {"ok": False}

    def fake_run(cmd, **_kwargs):
        captured["cmd"] = cmd
        out_arg = next(a for a in cmd if a.startswith("-sOutputFile="))
        out_path = Path(out_arg.split("=", 1)[1])
        pdfa_def_arg = next(a for a in cmd if a.endswith("PDFA_def.ps"))
        pdfa_def_existed_during_call["ok"] = Path(pdfa_def_arg).exists()

        # Write a valid PDF containing XMP pdfaid:part=2 and pdfaid:conformance=B
        with pikepdf.open(io.BytesIO(make_pdf_bytes(["PDF/A Simulado"]))) as pdf:
            with pdf.open_metadata() as meta:
                meta["pdfaid:part"] = "2"
                meta["pdfaid:conformance"] = "B"
            pdf.save(out_path)

        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("doc.pdf", make_pdf_bytes(["Original"]), "application/pdf")},
        data={"level": "2b"},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    assert "PDF/A-2b" in job["message"]

    cmd = captured["cmd"]
    assert "-dPDFA=2" in cmd
    assert "-sProcessColorModel=DeviceRGB" in cmd
    assert any(a.startswith("--permit-file-read=") for a in cmd)
    assert pdfa_def_existed_during_call["ok"] is True

    # PDFA_def.ps should be cleaned up after conversion
    pdfa_def_path = Path(next(a for a in cmd if a.endswith("PDFA_def.ps")))
    assert not pdfa_def_path.exists()

    # Download works
    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200


@pytest.mark.skipif(not find_ghostscript().available, reason="Ghostscript not installed")
def test_pdfa_real_ghostscript_integration(client):
    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("real.pdf", make_pdf_bytes(["Documento Real"]), "application/pdf")},
        data={"level": "2b"},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"], timeout=60.0)
    assert job["status"] == "completed"
    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200


def test_pdfa_with_verapdf_pass(client, monkeypatch):
    monkeypatch.setattr("app.api.routes_tools.find_ghostscript", _fake_gs_available)
    monkeypatch.setattr("app.services.ghostscript.find_ghostscript", _fake_gs_available)
    monkeypatch.setattr(
        "app.services.ghostscript.find_verapdf",
        lambda: EngineStatus(name="verapdf", available=True, path=r"C:\tools\verapdf\verapdf.bat"),
    )

    def fake_run(cmd, **_kwargs):
        exe = str(cmd[0]).lower()
        if "verapdf" in exe:
            return SimpleNamespace(returncode=0, stdout="PASS", stderr="")
        out_arg = next(a for a in cmd if a.startswith("-sOutputFile="))
        out_path = Path(out_arg.split("=", 1)[1])
        with pikepdf.open(io.BytesIO(make_pdf_bytes(["PDF/A"]))) as pdf:
            pdf.save(out_path)
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    res = client.post(
        "/api/tools/pdfa",
        files={"file": ("doc.pdf", make_pdf_bytes(["Original"]), "application/pdf")},
        data={"level": "2b"},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    assert "veraPDF" in job["message"]
    assert "100% conforme ISO 19005" in job["message"]
