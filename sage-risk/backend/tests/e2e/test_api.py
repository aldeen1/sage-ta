"""Pengujian API end-to-end dengan model sungguhan. Tiap fungsi mengacu ke use case dan kasus uji pada buku."""
import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from app.model.upload_rules import STUDENT_FIELDS
from tests.conftest import FRONTEND_DIST


def xlsx_bytes(rows, headers=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mahasiswa"
    ws.append(headers or [f.header for f in STUDENT_FIELDS])
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def good_rows(n=5):
    return [[f"5025{i:04d}", f"Mahasiswa {i}", "TI" if i % 2 else "SI", 1 + i % 4, 40.0 * i, 200.0 - 30 * i, 1.5 + 0.5 * i, max(0, 9 - 2 * i), 30.0 * i] for i in range(1, n + 1)]


def upload(client, content, name="data.xlsx"):
    return client.post("/api/upload", files={"file": (name, content, "application/octet-stream")})


def upload_sample(client):
    return upload(client, client.get("/api/sample.xlsx").content, "data_sampel_sage_risk.xlsx")


# ---- UC-01
def test_pb01_health_and_ui_served(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    if not (FRONTEND_DIST / "index.html").exists():
        pytest.skip("frontend belum dibangun, jalankan npm run build di folder frontend")
    page = client.get("/")
    assert page.status_code == 200 and "SAGE-Risk" in page.text


def test_pb01_template_download(client):
    r = client.get("/api/template.xlsx")
    assert r.status_code == 200 and "spreadsheetml" in r.headers["content-type"] and "attachment" in r.headers["content-disposition"]
    assert load_workbook(io.BytesIO(r.content)).sheetnames[0] == "Mahasiswa"


def test_pb01_sample_download(client):
    r = client.get("/api/sample.xlsx")
    assert r.status_code == 200 and "spreadsheetml" in r.headers["content-type"]
    assert "data_sampel_sage_risk.xlsx" in r.headers["content-disposition"]
    assert load_workbook(io.BytesIO(r.content))["Mahasiswa"].max_row == 25  # header and 24 students


# ---- UC-02
def test_pb02_upload_valid_file(client):
    r = upload(client, xlsx_bytes(good_rows()))
    assert r.status_code == 200 and r.json() == {"rows": 5, "programs": ["SI", "TI"], "has_history": False}
    assert "sage_sid" in r.cookies or "sage_sid" in client.cookies


def test_pb02_rejects_wrong_extension(client):
    r = upload(client, b"x", "gambar.png")
    assert r.status_code == 415 and r.json()["error"]["code"] == "unsupported_type"


def test_pb02_rejects_oversized_file(client):
    r = upload(client, b"PK" + b"0" * (1024 * 1024 + 10))
    assert r.status_code == 413


def test_pb02_rejects_fake_xlsx(client):
    r = upload(client, b"ini bukan xlsx")
    assert r.status_code == 400 and r.json()["error"]["code"] == "unreadable_file"


def test_pb02_reports_issues_with_row_and_column(client):
    rows = good_rows()
    rows[1][4] = "abc"
    rows[3][6] = 7
    r = upload(client, xlsx_bytes(rows))
    err = r.json()["error"]
    assert r.status_code == 422 and err["code"] == "invalid_upload" and err["total"] == 2
    assert {(i["row"], i["column"]) for i in err["issues"]} == {(3, "SKS Lulus"), (5, "Rata-rata Nilai")}


def test_pb02_reports_missing_columns(client):
    r = upload(client, xlsx_bytes([[1, 2]], headers=["NRP", "Nama"]))
    assert r.status_code == 422 and "tidak memiliki kolom" in r.json()["error"]["issues"][0]["message"]


def test_pb02_downloaded_sample_can_be_uploaded(client):
    r = upload_sample(client)
    assert r.status_code == 200 and r.json()["rows"] == 24 and r.json()["has_history"]


# ---- UC-03 dan UC-04
def test_pb03_list_before_predict_is_409(client):
    upload(client, xlsx_bytes(good_rows()))
    r = client.get("/api/students")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_predicted"


def test_pb03_predict_without_upload_is_409(client):
    r = client.post("/api/predict")
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_cohort"


def test_pb03_predict_and_list(client):
    upload(client, xlsx_bytes(good_rows()))
    s = client.post("/api/predict").json()
    assert s["total"] == 5 and s["high"] + s["medium"] + s["low"] == 5
    data = client.get("/api/students").json()
    assert data["shown"] == 5 and data["summary"] == s
    probs = [x["probability"] for x in data["students"]]
    assert probs == sorted(probs, reverse=True) and all(0 <= p <= 1 for p in probs)
    assert {"uuid", "nrp", "name", "program", "probability", "level"} <= set(data["students"][0])


def test_pb04_search_filter_sort(client):
    upload_sample(client)
    client.post("/api/predict")
    all_ = client.get("/api/students").json()
    some = all_["students"][3]
    assert client.get("/api/students", params={"q": some["nrp"]}).json()["students"][0]["uuid"] == some["uuid"]
    assert client.get("/api/students", params={"q": some["name"].lower()}).json()["shown"] >= 1
    for level in ("High", "Medium", "Low"):
        d = client.get("/api/students", params={"risk": level}).json()
        assert all(s["level"] == level for s in d["students"]) and d["shown"] == all_["summary"][level.lower()]
    prog = all_["programs"][0]
    assert all(s["program"] == prog for s in client.get("/api/students", params={"program": prog}).json()["students"])
    asc = client.get("/api/students", params={"sort": "ipk", "dir": "asc"}).json()["students"]
    assert [s["ipk"] for s in asc] == sorted(s["ipk"] for s in asc)


# ---- UC-05
def test_pb05_detail_has_shap_and_history(client):
    upload_sample(client)
    client.post("/api/predict")
    first = client.get("/api/students").json()["students"][0]
    d = client.get(f"/api/students/{first['uuid']}").json()
    assert d["student"]["nrp"] == first["nrp"] and len(d["semesters"]) >= 2
    feats = {c["feature"] for c in d["contributions"]}
    assert {"sks_lulus", "sks_tertunda", "ipk", "mk_gagal", "aktivitas", "tahun_studi", "rasio_kemajuan_kredit"} == feats


def test_pb05_unknown_student_is_404(client):
    upload_sample(client)
    client.post("/api/predict")
    assert client.get("/api/students/tidak-ada").status_code == 404


def test_pb05_response_never_contains_other_sessions_data(app):
    a, b = TestClient(app), TestClient(app)
    upload_sample(a)
    a.post("/api/predict")
    uid = a.get("/api/students").json()["students"][0]["uuid"]
    assert b.get("/api/students").status_code == 409
    assert b.get(f"/api/students/{uid}").status_code == 409
    upload_sample(b)
    b.post("/api/predict")
    assert b.get(f"/api/students/{uid}").status_code == 404  # UUID sesi lain tidak berlaku


# ---- UC-06
def test_pb06_clear_removes_data(client):
    upload_sample(client)
    client.post("/api/predict")
    assert client.delete("/api/session").status_code == 204
    assert client.get("/api/students").status_code == 409
    assert client.delete("/api/session").status_code == 204


def test_pb06_reupload_replaces_previous_results(client):
    upload_sample(client)
    client.post("/api/predict")
    upload(client, xlsx_bytes(good_rows(3)))
    assert client.get("/api/students").status_code == 409
    client.post("/api/predict")
    assert client.get("/api/students").json()["summary"]["total"] == 3


# ---- keamanan
def test_identity_is_returned_verbatim_for_client_side_escaping(client):
    rows = good_rows(2)
    rows[0][1] = '<img src=x onerror="alert(1)">'
    upload(client, xlsx_bytes(rows))
    client.post("/api/predict")
    names = [s["name"] for s in client.get("/api/students").json()["students"]]
    assert '<img src=x onerror="alert(1)">' in names  # disimpan apa adanya, React meloloskannya saat ditampilkan


def test_invalid_session_cookie_is_replaced(client):
    client.cookies.set("sage_sid", "../../etc/passwd")
    assert upload_sample(client).status_code == 200
