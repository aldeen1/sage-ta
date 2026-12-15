import pytest

from app.model.workbook import RawSheet, RawWorkbook
from app.services.validation_service import MAX_REPORTED_ISSUES, validate_workbook
from app.core.exceptions import InvalidUpload
from tests.fakes import H_HEADERS, S_HEADERS, counter_uuid, student_row, workbook


def issues_of(wb):
    with pytest.raises(InvalidUpload) as e:
        validate_workbook(wb, counter_uuid())
    return e.value


def test_valid_upload_separates_identity_and_assigns_uuid():
    v = validate_workbook(workbook([student_row(1), student_row(2)]), counter_uuid())
    assert list(v.records) == ["uuid-0001", "uuid-0002"]
    assert v.identities["uuid-0001"].nrp == "50250001"
    assert v.records["uuid-0001"].sks_lulus == 60.0
    assert not v.has_history


def test_missing_column_reported_once():
    wb = workbook([student_row(1)])
    wb.students.headers.remove("IPK" if "IPK" in wb.students.headers else "Rata-rata Nilai")
    err = issues_of(wb)
    assert "Rata-rata Nilai" in err.issues[0].message


def test_headers_are_case_and_space_insensitive():
    row = {k.upper() + " ": v for k, v in student_row(1).items()}
    v = validate_workbook(RawWorkbook(RawSheet([k for k in row], [(2, row)])), counter_uuid())
    assert len(v.records) == 1


@pytest.mark.parametrize("col,value,fragment", [
    ("SKS Lulus", "abc", "bukan angka"), ("SKS Lulus", -1, "di luar rentang"), ("Rata-rata Nilai", 4.5, "di luar rentang"),
    ("Tahun", 2.5, "bilangan bulat"), ("Tahun", 0, "di luar rentang"), ("NRP", None, "kosong"), ("Nama", "  ", "kosong"),
    ("Aktivitas Bulanan", float("nan"), "bukan angka"), ("Mata Kuliah Gagal", 61, "di luar rentang"),
])
def test_bad_values_reported_with_row_and_column(col, value, fragment):
    err = issues_of(workbook([student_row(1), student_row(2, **{col: value})]))
    first = err.issues[0]
    assert first.row == 3 and first.column == col and fragment in first.message


def test_decimal_comma_accepted():
    v = validate_workbook(workbook([student_row(1, **{"Rata-rata Nilai": "3,25"})]), counter_uuid())
    assert v.records["uuid-0001"].ipk == 3.25


def test_duplicate_nrp_rejected():
    err = issues_of(workbook([student_row(1), student_row(1)]))
    assert err.issues[0].column == "NRP" and "sudah ada" in err.issues[0].message


def test_empty_sheet_rejected():
    assert "tidak berisi baris data" in issues_of(workbook([])).issues[0].message


def test_issue_list_is_capped_but_total_is_counted():
    rows = [student_row(i, **{"SKS Lulus": "x"}) for i in range(1, 120)]
    err = issues_of(workbook(rows))
    assert len(err.issues) == MAX_REPORTED_ISSUES and err.total == 119


def test_history_attached_sorted_and_unknown_nrp_rejected():
    hist = [dict(zip(H_HEADERS, ["50250001", 2, 18, 3.1])), dict(zip(H_HEADERS, ["50250001", 1, 20, 3.0]))]
    v = validate_workbook(workbook([student_row(1)], hist), counter_uuid())
    assert [s.semester for s in v.records["uuid-0001"].semesters] == [1, 2] and v.has_history
    bad = [dict(zip(H_HEADERS, ["99999999", 1, 20, 3.0]))]
    assert "tidak ada pada lembar Mahasiswa" in issues_of(workbook([student_row(1)], bad)).issues[0].message
