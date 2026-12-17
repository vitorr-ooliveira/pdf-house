import os
import subprocess
import sys
import time
from app.config import settings
from app.core import engines
from app.core.storage import get_temp_root, sweep_expired_dirs


def test_get_config(client):
    res = client.get("/api/config")
    assert res.status_code == 200
    data = res.json()
    assert data["appName"] == "DocFlow Interno"
    assert data["maxUploadMb"] == 100
    assert data["ttlMinutes"] == 15


def test_get_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("ok", "degraded")
    assert "ghostscript" in data["engines"]
    assert "tesseract" in data["engines"]
    assert "libreoffice" in data["engines"]


def test_ttl_sweeper_removes_old_dirs():
    root = get_temp_root()
    stale = root / "stale_test_dir_123"
    stale.mkdir(parents=True, exist_ok=True)
    old_time = time.time() - (20 * 60)
    os.utime(stale, (old_time, old_time))

    removed = sweep_expired_dirs(ttl_minutes=15)
    assert removed >= 1
    assert not stale.exists()


def test_subprocess_kwargs_windows():
    kw = engines.subprocess_kwargs()
    assert kw["stdin"] == subprocess.DEVNULL
    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
        assert kw["creationflags"] == subprocess.CREATE_NO_WINDOW


def test_libreoffice_reads_version_ini_without_spawning(tmp_path, monkeypatch):
    fake_exe = tmp_path / "soffice.exe"
    fake_exe.write_bytes(b"")
    (tmp_path / "version.ini").write_text(
        "[Version]\nProductVersion=24.8.2\nbuildid=abc\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(settings, "LIBREOFFICE_PATH", str(fake_exe))

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("subprocess.run should not be called when version.ini exists")

    monkeypatch.setattr(subprocess, "run", fail_if_called)

    st = engines.find_libreoffice()
    assert st.available is True
    assert st.path == str(fake_exe)
    assert st.version == "LibreOffice 24.8.2"


def test_health_cache_and_refresh(client, monkeypatch):
    calls = {"count": 0}
    engines._engines_cache = None

    def fake_lo():
        calls["count"] += 1
        return engines.EngineStatus(name="libreoffice", available=False)

    monkeypatch.setattr(engines, "find_ghostscript", lambda: engines.EngineStatus(name="ghostscript", available=False))
    monkeypatch.setattr(engines, "find_tesseract", lambda: engines.EngineStatus(name="tesseract", available=False))
    monkeypatch.setattr(engines, "find_libreoffice", fake_lo)
    monkeypatch.setattr(engines, "find_verapdf", lambda: engines.EngineStatus(name="verapdf", available=False))

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/health").status_code == 200
    assert calls["count"] == 1

    assert client.get("/api/health?refresh=true").status_code == 200
    assert calls["count"] == 2
    engines._engines_cache = None
