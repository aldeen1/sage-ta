"""Pengujian blackbox lewat peramban sungguhan (Playwright, Edge) pada aplikasi React hasil npm run build.
Sekaligus menyimpan tangkapan layar ke tests/_artifacts/. Font dimuat dari Google Fonts."""
import io
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from openpyxl import Workbook

from app.model.upload_rules import STUDENT_FIELDS

playwright_sync = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.e2e
ART = Path(__file__).resolve().parents[1] / "_artifacts"


@pytest.fixture(scope="module")
def base_url(real_model):
    from tests.conftest import FRONTEND_DIST, make_app

    if not (FRONTEND_DIST / "index.html").exists():
        pytest.skip("frontend belum dibangun, jalankan npm run build di folder frontend")
    app = make_app(real_model, max_upload_mb=5)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="module")
def browser():
    with playwright_sync.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="msedge")
        except Exception:
            try:
                b = p.chromium.launch(channel="chrome")
            except Exception as exc:
                pytest.skip(f"Edge atau Chrome tidak dapat dijalankan: {exc}")
        yield b
        b.close()


@pytest.fixture
def page(browser, base_url):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True, locale="id-ID")
    pg = ctx.new_page()
    pg.goto(base_url)
    pg.wait_for_selector("#vUpload h2")
    yield pg
    ctx.close()


def shot(pg, name):
    ART.mkdir(exist_ok=True)
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(ART / name), full_page=True)


def make_xlsx(tmp_path, rows, name="data.xlsx"):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mahasiswa"
    ws.append([f.header for f in STUDENT_FIELDS])
    for r in rows:
        ws.append(r)
    path = tmp_path / name
    wb.save(path)
    return path


def rows(n=6):
    return [[f"7001{i:03d}", f"Peserta {i}", "TI" if i % 2 else "SI", 1 + i % 4, 30.0 * i, 220.0 - 25 * i, 1.6 + 0.4 * i, max(0, 8 - 2 * i), 20.0 * i] for i in range(1, n + 1)]


def load_sample(pg):
    with pg.expect_download() as d:
        pg.click("#btnSample")
    assert d.value.suggested_filename == "data_sampel_sage_risk.xlsx"
    content = Path(d.value.path()).read_bytes()
    pg.set_input_files("#fileInput", {"name": d.value.suggested_filename, "mimeType": "application/octet-stream", "buffer": content})
    pg.wait_for_selector("#vList:not(.hidden) tbody tr")


def test_pb_ui_01_upload_view(page):
    assert page.is_visible("text=1. Masukkan Berkas Data Akademik Mahasiswa")
    assert page.get_attribute("#btnTemplate", "href") == "/api/template.xlsx"
    assert page.is_hidden("#vList") and page.is_hidden("#vDetail")
    shot(page, "01_upload.png")


def test_pb_ui_02_template_download(page):
    with page.expect_download() as d:
        page.click("#btnTemplate")
    assert d.value.suggested_filename == "templat_sage_risk.xlsx"


def test_pb_ui_03_downloaded_sample_shows_list_and_tiles(page):
    load_sample(page)
    assert page.locator("#tbody tr").count() == 24
    tiles = page.locator("#tilesContainer > div .text-3xl").all_inner_texts()
    assert tiles[0] == "24" and sum(int(t) for t in tiles[1:]) == 24
    assert page.inner_text("#rowCountPill") == "24 dari 24 Mahasiswa"
    shot(page, "02_list.png")


def test_pb_ui_04_tile_click_filters_by_risk(page):
    load_sample(page)
    high = int(page.locator("#tilesContainer > div .text-3xl").all_inner_texts()[1])
    page.locator("#tilesContainer > div").nth(1).click()
    page.wait_for_function(f"document.querySelectorAll('#tbody tr').length === {high}")
    assert page.input_value("#fRisk") == "High"
    assert set(page.locator("#tbody tr td:last-child").all_inner_texts()) == {"Risiko Tinggi"}


def test_pb_ui_05_search_and_empty_state(page):
    load_sample(page)
    first_nrp = page.locator("#tbody tr td:first-child").first.inner_text()
    page.fill("#q", first_nrp)
    page.wait_for_function("document.querySelectorAll('#tbody tr').length === 1")
    page.fill("#q", "zzzzzz")
    page.wait_for_selector("text=Tidak ada mahasiswa yang cocok")


def test_pb_ui_06_program_filter(page):
    load_sample(page)
    page.select_option("#fProg", index=1)
    page.wait_for_timeout(500)
    prog = page.input_value("#fProg")
    assert set(page.locator("#tbody tr td:nth-child(3)").all_inner_texts()) == {prog}


def test_pb_ui_07_sort_by_ipk_both_directions(page):
    load_sample(page)
    page.click("th[data-k=ipk]")
    page.wait_for_selector("th[data-k=ipk] >> text=▼")
    desc = [float(x) for x in page.locator("#tbody tr td:nth-child(7)").all_inner_texts()]
    assert desc == sorted(desc, reverse=True)
    page.click("th[data-k=ipk]")
    page.wait_for_selector("th[data-k=ipk] >> text=▲")
    asc = [float(x) for x in page.locator("#tbody tr td:nth-child(7)").all_inner_texts()]
    assert asc == sorted(asc)


def test_pb_ui_08_row_click_opens_detail_with_shap_and_back(page):
    load_sample(page)
    name = page.locator("#tbody tr td:nth-child(2)").first.inner_text()
    page.locator("#tbody tr").first.click()
    page.wait_for_selector("#vDetail:not(.hidden) h2")
    assert page.inner_text("#vDetail h2") == name
    assert page.is_visible("text=Analisis Faktor Pendorong Risiko (SHAP)")
    assert page.is_visible("text=Faktor Peningkat Risiko") and page.is_visible("text=Faktor Protektif")
    assert page.is_visible("text=Tren SKS Lulus") and page.is_visible("text=Tren Nilai Semester")
    assert page.locator("#vDetail svg circle").count() >= 4
    shot(page, "03_detail.png")
    page.click("#btnBack")
    page.wait_for_selector("#vList:not(.hidden)")
    assert page.is_hidden("#vDetail")


def test_pb_ui_09_reset_returns_to_upload(page):
    load_sample(page)
    page.fill("#q", "abc")
    page.click("#btnReset")
    page.wait_for_selector("#vUpload")
    assert page.is_hidden("#vList")
    load_sample(page)
    assert page.input_value("#q") == ""


def test_pb_ui_10_wrong_extension_shows_message(page, tmp_path):
    bad = tmp_path / "gambar.png"
    bad.write_bytes(b"\x89PNG")
    page.set_input_files("#fileInput", str(bad))
    page.wait_for_selector("#uploadError:not(.hidden)")
    assert "berekstensi .xlsx" in page.inner_text("#uploadError")
    assert page.is_visible("#vUpload")
    shot(page, "04_error_ekstensi.png")


def test_pb_ui_11_valid_xlsx_upload(page, tmp_path):
    page.set_input_files("#fileInput", str(make_xlsx(tmp_path, rows(6))))
    page.wait_for_selector("#vList:not(.hidden) tbody tr")
    assert page.locator("#tbody tr").count() == 6
    page.locator("#tbody tr").first.click()
    page.wait_for_selector("text=Riwayat semester tidak tersedia pada berkas.")


def test_pb_ui_12_invalid_rows_list_row_and_column(page, tmp_path):
    data = rows(4)
    data[1][4] = "abc"
    data[2][6] = 9
    page.set_input_files("#fileInput", str(make_xlsx(tmp_path, data)))
    page.wait_for_selector("#uploadError:not(.hidden)")
    text = page.inner_text("#uploadError")
    assert "Baris 3" in text and "SKS Lulus" in text and "Baris 4" in text and "Rata-rata Nilai" in text
    assert page.is_visible("#vUpload")
    shot(page, "05_error_isi.png")


def test_pb_ui_13_html_in_name_is_not_executed(page, tmp_path):
    data = rows(3)
    data[0][1] = '<img src=x onerror="window.__xss=1">'
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d), d.dismiss()))
    page.set_input_files("#fileInput", str(make_xlsx(tmp_path, data)))
    page.wait_for_selector("#vList:not(.hidden) tbody tr")
    page.wait_for_timeout(500)
    assert page.evaluate("window.__xss") is None and not dialogs
    assert page.locator("#tbody td", has_text='<img src=x onerror="window.__xss=1">').count() == 1


def test_pb_ui_14_tailwind_layout_loaded(page):
    background = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert background not in ("", "rgba(0, 0, 0, 0)", "rgb(255, 255, 255)")
