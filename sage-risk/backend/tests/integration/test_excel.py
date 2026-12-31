import io

import pytest
from openpyxl import Workbook, load_workbook

from app.repository.excel_repository import ExcelRepository
from app.repository.sample_repository import SampleRepository
from app.services.validation_service import validate_workbook
from app.core.exceptions import UnreadableFile
from app.model.upload_rules import SHEET_GUIDE, SHEET_SEMESTERS, SHEET_STUDENTS, STUDENT_FIELDS
from tests.fakes import counter_uuid


def xlsx(rows, headers=None, sheet=SHEET_STUDENTS, history=None):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(headers or [f.header for f in STUDENT_FIELDS])
    for r in rows:
        ws.append(r)
    if history is not None:
        h = wb.create_sheet(SHEET_SEMESTERS)
        h.append(["NRP", "Semester", "SKS Lulus", "IP"])
        for r in history:
            h.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_template_has_three_sheets_and_all_headers():
    wb = load_workbook(io.BytesIO(ExcelRepository().build_template()))
    assert wb.sheetnames == [SHEET_STUDENTS, SHEET_SEMESTERS, SHEET_GUIDE]
    assert [c.value for c in wb[SHEET_STUDENTS][1]] == [f.header for f in STUDENT_FIELDS]
    assert wb[SHEET_GUIDE].max_row > 10


def test_sample_file_reads_back_the_same_data():
    sample = SampleRepository().workbook()
    raw = ExcelRepository().read(ExcelRepository().build_template(sample))
    assert raw.students.rows == sample.students.rows and raw.semesters.rows == sample.semesters.rows


def test_empty_template_is_read_but_rejected_as_no_rows():
    from app.core.exceptions import InvalidUpload

    raw = ExcelRepository().read(ExcelRepository().build_template())
    assert raw.students.rows == []
    with pytest.raises(InvalidUpload):
        validate_workbook(raw, counter_uuid())


def test_reader_roundtrip_with_history_and_blank_rows():
    content = xlsx([["1", "Ani", "TI", 2, 60, 100, 3.0, 1, 80], [None] * 9, ["2", "Budi", "SI", 3, 90, 70, 2.5, 2, 50]],
                   history=[["1", 1, 20, 3.1], ["1", 2, 18, 2.9]])
    raw = ExcelRepository().read(content)
    assert [r[0] for r in raw.students.rows] == [2, 4]
    v = validate_workbook(raw, counter_uuid())
    assert len(v.records) == 2 and v.has_history and len(v.records["uuid-0001"].semesters) == 2


def test_numeric_nrp_cells_are_accepted_as_text():
    raw = ExcelRepository().read(xlsx([[5025001, "Ani", "TI", 2, 60, 100, 3.0, 1, 80]]))
    assert validate_workbook(raw, counter_uuid()).identities["uuid-0001"].nrp == "5025001"


def test_first_sheet_is_used_when_named_differently():
    raw = ExcelRepository().read(xlsx([["1", "Ani", "TI", 2, 60, 100, 3.0, 1, 80]], sheet="Sheet1"))
    assert len(raw.students.rows) == 1


@pytest.mark.parametrize("content", [b"", b"bukan xlsx", b"PK\x03\x04rusak", b"%PDF-1.4"])
def test_unreadable_files(content):
    with pytest.raises(UnreadableFile):
        ExcelRepository().read(content)


def test_sample_provider_is_deterministic_and_valid():
    a, b = SampleRepository().workbook(), SampleRepository().workbook()
    assert a.students.rows == b.students.rows
    v = validate_workbook(a, counter_uuid())
    assert len(v.records) == 24 and v.has_history
    assert len({i.nrp for i in v.identities.values()}) == 24
