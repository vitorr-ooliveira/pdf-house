import io
import json
import zipfile
import pikepdf

from tests.conftest import make_pdf_bytes, wait_for_job


def test_thumbnails(client):
    pdf_bytes = make_pdf_bytes(["Pagina Um", "Pagina Dois"])
    res = client.post(
        "/api/tools/thumbnails",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["pageCount"] == 2
    assert len(data["thumbnails"]) == 2
    assert data["thumbnails"][0]["dataUrl"].startswith("data:image/jpeg;base64,")


def test_merge_pdfs(client):
    p1 = make_pdf_bytes(["A1", "A2"])
    p2 = make_pdf_bytes(["B1"])
    res = client.post(
        "/api/tools/merge",
        files=[
            ("files", ("a.pdf", p1, "application/pdf")),
            ("files", ("b.pdf", p2, "application/pdf")),
        ],
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"

    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    with pikepdf.open(io.BytesIO(dl.content)) as merged:
        assert len(merged.pages) == 3


def test_split_extract_and_all(client):
    pdf_bytes = make_pdf_bytes(["P1", "P2", "P3"])

    # Extract pages 1 and 3
    res = client.post(
        "/api/tools/split",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"mode": "extract", "ranges": "1, 3"},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    with pikepdf.open(io.BytesIO(dl.content)) as out_pdf:
        assert len(out_pdf.pages) == 2

    # Split all into ZIP
    res2 = client.post(
        "/api/tools/split",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"mode": "split_all", "ranges": ""},
    )
    assert res2.status_code == 200
    job2 = wait_for_job(client, res2.json()["jobId"])
    assert job2["status"] == "completed"
    dl2 = client.get(job2["downloadUrl"])
    assert dl2.status_code == 200
    with zipfile.ZipFile(io.BytesIO(dl2.content)) as zf:
        assert len(zf.namelist()) == 3


def test_organize_pdf(client):
    pdf_bytes = make_pdf_bytes(["P1", "P2", "P3"])
    spec = [{"page": 3, "rotate": 90}, {"page": 1, "rotate": 0}]
    res = client.post(
        "/api/tools/organize",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"pages_json": json.dumps(spec)},
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    dl = client.get(job["downloadUrl"])
    assert dl.status_code == 200
    with pikepdf.open(io.BytesIO(dl.content)) as out_pdf:
        assert len(out_pdf.pages) == 2
        assert int(out_pdf.pages[0].get("/Rotate", 0)) == 90
