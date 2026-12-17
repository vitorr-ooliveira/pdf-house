import io
import openpyxl
from docx import Document

from app.core.storage import get_temp_root
from tests.conftest import make_pdf_bytes, make_png_bytes, make_table_pdf_bytes, wait_for_job


def test_pdf_to_word(client):
    pdf_bytes = make_pdf_bytes(["Relatorio Mensal de Vendas"])
    res = client.post(
        "/api/tools/pdf-to-word",
        files={"file": ("rel.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"

    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    doc = Document(io.BytesIO(dl.content))
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "Relatorio Mensal de Vendas" in full_text


def test_pdf_to_excel(client):
    pdf_bytes = make_table_pdf_bytes()
    res = client.post(
        "/api/tools/pdf-to-excel",
        files={"file": ("tabela.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"

    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(dl.content))
    assert len(wb.sheetnames) >= 1
    ws = wb.active
    assert ws["A1"].value == "Produto"


def test_compress_and_ephemeral_cleanup_after_download(client):
    pdf_bytes = make_pdf_bytes(["Conteudo de teste"])
    res = client.post(
        "/api/tools/compress",
        files={"file": ("c.pdf", pdf_bytes, "application/pdf")},
        data={"level": "medium"},
    )
    assert res.status_code == 200
    job_id = res.json()["jobId"]
    job = wait_for_job(client, job_id)
    assert job["status"] == "completed"

    job_dir = get_temp_root() / job_id
    assert job_dir.exists()

    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    # BackgroundTask runs immediately in TestClient after response
    assert not job_dir.exists()
    # Subsequent status/download returns 404
    assert client.get(f"/api/jobs/{job_id}").status_code == 404


def test_pdf_to_word_scanned_suggests_ocr(client):
    # Create an image-only PDF (no text layer)
    img_res = client.post(
        "/api/tools/images-to-pdf",
        files=[("files", ("scan.png", make_png_bytes((220, 220, 220)), "image/png"))],
    )
    assert img_res.status_code == 200
    img_job = wait_for_job(client, img_res.json()["jobId"])
    scanned_pdf = client.get(img_job["downloadUrl"]).content

    res = client.post(
        "/api/tools/pdf-to-word",
        files={"file": ("scan.pdf", scanned_pdf, "application/pdf")},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    assert job["suggestedTool"] == "ocr"
    assert "OCR" in job["message"]
