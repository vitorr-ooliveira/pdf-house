import os
import time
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
