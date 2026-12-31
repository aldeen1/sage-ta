import pytest

from app.core.exceptions import NoCohort, NotPredicted, StudentNotFound
from app.model.risk import RiskPolicy
from app.services.cohort_service import CohortService
from app.services.prediction_service import PredictionService
from app.services.student_service import StudentService
from tests.fakes import DictRepo, FakeModel, FixedExcel, FixedSample, counter_uuid, student_row, workbook


def cohort_service(repo, rows, sample_rows=None):
    sample = FixedSample(workbook(sample_rows or rows))
    return CohortService(FixedExcel(workbook(rows)), sample, repo, counter_uuid())


@pytest.fixture
def rows():
    # mk_gagal 0..7 gives probability 0.05 .. 0.75
    return [student_row(i, **{"Mata Kuliah Gagal": i - 1, "Rata-rata Nilai": 4 - i * 0.3}) for i in range(1, 9)]


@pytest.fixture
def env(rows):
    repo, model = DictRepo(), FakeModel()
    cohort_service(repo, rows).upload("s1", b"x")
    summary = PredictionService(model, repo, RiskPolicy()).predict("s1")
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
    r = StudentService(repo).list_students("s1")
    assert r.students[0].nrp == "50250008" and r.students[0].name == "Mahasiswa 8"
    probs = [s.probability for s in r.students]
    assert probs == sorted(probs, reverse=True)


def test_list_filters_and_search(env):
    repo, _, _ = env
    service = StudentService(repo)
    assert service.list_students("s1", risk="High").shown == 2
    assert service.list_students("s1", program="Manajemen").shown == 4
    assert service.list_students("s1", q="mahasiswa 3").shown == 1
    assert service.list_students("s1", q="50250005").students[0].name == "Mahasiswa 5"
    assert service.list_students("s1", q="zzz").shown == 0
    assert service.list_students("s1", risk="Low", program="Manajemen").shown == 1


def test_summary_ignores_filters(env):
    repo, _, _ = env
    assert StudentService(repo).list_students("s1", risk="High").summary.total == 8


@pytest.mark.parametrize("key", ["nrp", "name", "program", "tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "probability", "level"])
def test_every_sort_key_works_both_directions(env, key):
    repo, _, _ = env
    service = StudentService(repo)
    assert service.list_students("s1", sort=key, direction="asc").shown == service.list_students("s1", sort=key, direction="desc").shown == 8


def test_unknown_sort_key_falls_back(env):
    repo, _, _ = env
    assert StudentService(repo).list_students("s1", sort="__class__").shown == 8


def test_detail_and_unknown_student(env):
    repo, _, _ = env
    d = StudentService(repo).get_detail("s1", "uuid-0003")
    assert d.student.nrp == "50250003" and d.mk_gagal == 2 and len(d.contributions) == 6
    with pytest.raises(StudentNotFound):
        StudentService(repo).get_detail("s1", "uuid-9999")


def test_list_before_upload_and_before_predict():
    repo = DictRepo()
    with pytest.raises(NoCohort):
        StudentService(repo).list_students("none")
    cohort_service(repo, [student_row(1)]).upload("s", b"x")
    with pytest.raises(NotPredicted):
        StudentService(repo).list_students("s")
    with pytest.raises(NotPredicted):
        StudentService(repo).get_detail("s", "uuid-0001")
    with pytest.raises(NoCohort):
        PredictionService(FakeModel(), repo, RiskPolicy()).predict("none")


def test_clear_removes_everything(env, rows):
    repo, _, _ = env
    service = cohort_service(repo, rows)
    service.clear("s1")
    assert repo.get("s1") is None
    with pytest.raises(NoCohort):
        StudentService(repo).list_students("s1")
    service.clear("s1")  # clearing twice is fine


def test_new_upload_replaces_old_results(env):
    repo, _, _ = env
    cohort_service(repo, [student_row(1)]).upload("s1", b"x")
    with pytest.raises(NotPredicted):
        StudentService(repo).list_students("s1")


def test_sessions_are_isolated(env):
    repo, _, _ = env
    with pytest.raises(NoCohort):
        StudentService(repo).list_students("another")


def test_sample_data_and_result_fields():
    repo = DictRepo()
    r = cohort_service(repo, [], sample_rows=[student_row(1), student_row(2)]).use_sample("s")
    assert r.rows == 2 and r.programs == ["Manajemen", "Teknik Informatika"] and not r.has_history
