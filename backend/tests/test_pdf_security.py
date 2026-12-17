import io
import pikepdf

from tests.conftest import make_pdf_bytes, wait_for_job


def test_protect_and_unlock_pdf(client):
    pdf_bytes = make_pdf_bytes(["Documento Confidencial"])

    # Protect
    res = client.post(
        "/api/tools/protect",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={
            "user_password": "segredo123",
            "owner_password": "",
            "allow_print": "true",
            "allow_copy": "false",
        },
    )
    assert res.status_code == 200
    job = wait_for_job(client, res.json()["jobId"])
    assert job["status"] == "completed"

    protected_bytes = client.get(job["downloadUrl"]).content

    # Wrong password fails
    res_wrong = client.post(
        "/api/tools/unlock",
        files={"file": ("prot.pdf", protected_bytes, "application/pdf")},
        data={"password": "errada"},
    )
    assert res_wrong.status_code == 200
    job_wrong = wait_for_job(client, res_wrong.json()["jobId"])
    assert job_wrong["status"] == "failed"
    assert "Senha incorreta" in (job_wrong["error"] or "")

    # Right password unlocks
    res_ok = client.post(
        "/api/tools/unlock",
        files={"file": ("prot.pdf", protected_bytes, "application/pdf")},
        data={"password": "segredo123"},
    )
    assert res_ok.status_code == 200
    job_ok = wait_for_job(client, res_ok.json()["jobId"])
    assert job_ok["status"] == "completed"
    unlocked_bytes = client.get(job_ok["downloadUrl"]).content

    with pikepdf.open(io.BytesIO(unlocked_bytes)) as opened:
        assert not opened.is_encrypted
        assert len(opened.pages) == 1
