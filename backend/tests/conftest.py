import io
import time
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def make_pdf_bytes(pages_text: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for txt in pages_text:
        c.setFont("Helvetica", 12)
        c.drawString(72, 750, txt)
        c.showPage()
    c.save()
    return buf.getvalue()


def make_table_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    data = [
        ["Produto", "Quantidade", "Valor"],
        ["Papel A4", "10", "250,00"],
        ["Toner", "2", "600,00"],
    ]
    tbl = Table(data)
    tbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, colors.black)]))
    doc.build([tbl])
    return buf.getvalue()


def make_png_bytes(color: tuple[int, int, int] = (30, 78, 216)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGBA", (120, 80), (*color, 200))
    img.save(buf, format="PNG")
    return buf.getvalue()


def wait_for_job(client: TestClient, job_id: str, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = client.get(f"/api/jobs/{job_id}")
        assert res.status_code == 200
        data = res.json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(0.08)
    raise TimeoutError(f"Job {job_id} did not finish within {timeout}s")
