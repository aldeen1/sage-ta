import pytest

from sage_risk.application.ports import RawSheet, RawWorkbook, RecordReader, SampleDataProvider
from sage_risk.application.use_cases import ClearData, GetStudentDetail, ListStudents, PredictRisk, UploadRecords, UseSampleData
from sage_risk.domain.errors import NoCohort, NotPredicted, StudentNotFound
from sage_risk.domain.risk_policy import RiskPolicy
from tests.fakes import DictRepo, FakeModel, counter_uuid, student_row, workbook


class FixedReader(RecordReader):
    def __init__(self, wb):
        self.wb = wb

    def read(self, content):
        return self.wb


class FixedSample(SampleDataProvider):
    def __init__(self, wb):
        self.wb = wb

    def workbook(self):
        return self.wb


@pytest.fixture
def rows():
    # mk_gagal 0..7 memberi probabilitas 0,05 .. 0,75
    return [student_row(i, **{"Mata Kuliah Gagal": i - 1, "Rata-rata Nilai": 4 - i * 0.3}) for i in range(1, 9)]


@pytest.fixture
def env(rows):
    repo, model = DictRepo(), FakeModel()
    UploadRecords(FixedReader(workbook(rows)), repo, counter_uuid()).execute("s1", b"x")
    summary = PredictRisk(model, repo, RiskPolicy()).execute("s1")
    return repo, model, summary


def test_summary_counts(env):
    _, _, s = env
    assert (s.total, s.high, s.medium, s.low) == (8, 2, 3, 3)


def test_model_never_sees_identity(env):
    _, model, _ = env
    assert len(model.seen) == 8
    blob = " ".join(repr(r) for r in model.seen)
    assert "Mahasiswa" not in blob and "5025" not in blob and "Teknik" not in blob


def test_list_joins_identity_and_sorts_by_probability_desc(env):
    repo, _, _ = env
    r = ListStudents(repo).execute("s1")
    assert r.students[0].nrp == "50250008" and r.students[0].name == "Mahasiswa 8"
    probs = [s.probability for s in r.students]
    assert probs == sorted(probs, reverse=True)


def test_list_filters_and_search(env):
    repo, _, _ = env
    uc = ListStudents(repo)
    assert uc.execute("s1", risk="High").shown == 2
    assert uc.execute("s1", program="Manajemen").shown == 4
    assert uc.execute("s1", q="mahasiswa 3").shown == 1
    assert uc.execute("s1", q="50250005").students[0].name == "Mahasiswa 5"
    assert uc.execute("s1", q="zzz").shown == 0
    assert uc.execute("s1", risk="Low", program="Manajemen").shown == 1


def test_summary_ignores_filters(env):
    repo, _, _ = env
    assert ListStudents(repo).execute("s1", risk="High").summary.total == 8


@pytest.mark.parametrize("key", ["nrp", "name", "program", "tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "probability", "level"])
def test_every_sort_key_works_both_directions(env, key):
    repo, _, _ = env
    uc = ListStudents(repo)
    assert uc.execute("s1", sort=key, direction="asc").shown == uc.execute("s1", sort=key, direction="desc").shown == 8


def test_unknown_sort_key_falls_back(env):
    repo, _, _ = env
    assert ListStudents(repo).execute("s1", sort="__class__").shown == 8


def test_detail_and_unknown_student(env):
    repo, _, _ = env
    d = GetStudentDetail(repo).execute("s1", "uuid-0003")
    assert d.row.nrp == "50250003" and d.mk_gagal == 2 and len(d.contributions) == 6
    with pytest.raises(StudentNotFound):
        GetStudentDetail(repo).execute("s1", "uuid-9999")


def test_list_before_upload_and_before_predict():
    repo = DictRepo()
    with pytest.raises(NoCohort):
        ListStudents(repo).execute("none")
    UploadRecords(FixedReader(workbook([student_row(1)])), repo, counter_uuid()).execute("s", b"x")
    with pytest.raises(NotPredicted):
        ListStudents(repo).execute("s")
    with pytest.raises(NotPredicted):
        GetStudentDetail(repo).execute("s", "uuid-0001")
    with pytest.raises(NoCohort):
        PredictRisk(FakeModel(), repo, RiskPolicy()).execute("none")


def test_clear_removes_everything(env):
    repo, _, _ = env
    ClearData(repo).execute("s1")
    assert repo.get("s1") is None
    with pytest.raises(NoCohort):
        ListStudents(repo).execute("s1")
    ClearData(repo).execute("s1")  # idempoten


def test_new_upload_replaces_old_results(env):
    repo, _, _ = env
    UploadRecords(FixedReader(workbook([student_row(1)])), repo, counter_uuid()).execute("s1", b"x")
    with pytest.raises(NotPredicted):
        ListStudents(repo).execute("s1")


def test_sessions_are_isolated(env):
    repo, _, _ = env
    with pytest.raises(NoCohort):
        ListStudents(repo).execute("another")


def test_sample_use_case_and_result_fields():
    repo = DictRepo()
    r = UseSampleData(FixedSample(workbook([student_row(1), student_row(2)])), repo, counter_uuid()).execute("s")
    assert r.rows == 2 and r.programs == ["Manajemen", "Teknik Informatika"] and not r.has_history
