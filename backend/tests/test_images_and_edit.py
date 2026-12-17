import io
import zipfile
import pikepdf

from tests.conftest import make_pdf_bytes, make_png_bytes, wait_for_job


def test_images_to_pdf_and_pdf_to_images(client):
    img1 = make_png_bytes((200, 40, 40))
    img2 = make_png_bytes((40, 120, 200))

    res = client.post(
        "/api/tools/images-to-pdf",
        files=[
            ("files", ("1.png", img1, "image/png")),
            ("files", ("2.png", img2, "image/png")),
        ],
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"
    pdf_bytes = client.get(job["downloadUrl"]).content

    with pikepdf.open(io.BytesIO(pdf_bytes)) as pdf:
        assert len(pdf.pages) == 2

    res2 = client.post(
        "/api/tools/pdf-to-images",
        files={"file": ("imgs.pdf", pdf_bytes, "application/pdf")},
        data={"fmt": "png", "dpi": "100"},
    )
    assert res2.status_code == 200
    job2 = wait_for_job(client, res2.json()["jobId"])
    assert job2["status"] == "completed"
    zip_bytes = client.get(job2["downloadUrl"]).content
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        assert zf.namelist() == ["pagina_001.png", "pagina_002.png"]


def test_watermark_page_numbers_and_sign_visual(client):
    pdf_bytes = make_pdf_bytes(["Pagina 1", "Pagina 2"])
    sig_bytes = make_png_bytes((10, 10, 10))

    # Watermark
    res_wm = client.post(
        "/api/tools/watermark",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"text": "INTERNO", "opacity": "0.3", "angle": "45", "font_size": "48", "color_hex": "#64748B"},
    )
    job_wm = wait_for_job(client, res_wm.json()["jobId"])
    assert job_wm["status"] == "completed"
    assert client.get(job_wm["downloadUrl"]).status_code == 200

    # Page numbers
    res_num = client.post(
        "/api/tools/page-numbers",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"position": "bottom-right", "start_number": "1", "fmt_template": "{n}/{total}", "font_size": "10"},
    )
    job_num = wait_for_job(client, res_num.json()["jobId"])
    assert job_num["status"] == "completed"
    assert client.get(job_num["downloadUrl"]).status_code == 200

    # Visual signature
    res_sig = client.post(
        "/api/tools/sign-visual",
        files=[
            ("file", ("doc.pdf", pdf_bytes, "application/pdf")),
            ("signature", ("sig.png", sig_bytes, "image/png")),
        ],
        data={"page_mode": "last", "page_number": "1", "x_pct": "60", "y_pct": "75", "width_pct": "25"},
    )
    job_sig = wait_for_job(client, res_sig.json()["jobId"])
    assert job_sig["status"] == "completed"
    assert client.get(job_sig["downloadUrl"]).status_code == 200
