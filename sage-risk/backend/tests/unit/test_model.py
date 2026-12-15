import math

import pytest

from app.model.derived_feature import CREDIT_RATIO, DerivedFeature, evaluate, validate
from app.model.risk import RiskLevel
from app.model.student import AcademicRecord
from app.core.exceptions import UnsafeExpression
from app.model.risk import RiskPolicy

NAMES = {"sks_lulus", "sks_tertunda", "ipk"}


@pytest.mark.parametrize("p,level", [(0.0, RiskLevel.LOW), (0.299, RiskLevel.LOW), (0.30, RiskLevel.MEDIUM), (0.599, RiskLevel.MEDIUM),
                                     (0.60, RiskLevel.HIGH), (1.0, RiskLevel.HIGH)])
def test_risk_policy_boundaries(p, level):
    assert RiskPolicy().classify(p) is level


def test_credit_ratio_value_and_zero_division():
    assert evaluate(CREDIT_RATIO.expression, {"sks_lulus": 60, "sks_tertunda": 60}) == 0.5
    assert math.isnan(evaluate(CREDIT_RATIO.expression, {"sks_lulus": 0, "sks_tertunda": 0}))


@pytest.mark.parametrize("expr", [
    "__import__('os').system('x')", "sks_lulus.real", "open('f')", "sks_lulus ** 2", "[1,2]", "sks_lulus if ipk else 0",
    "lambda: 1", "unknown_name + 1", "sks_lulus // 2", "'abc'", "True + 1", "sks_lulus" + " + 1" * 60,
])
def test_unsafe_expressions_rejected(expr):
    with pytest.raises(UnsafeExpression):
        validate(DerivedFeature("fitur_baru", expr), NAMES)


@pytest.mark.parametrize("name", ["Fitur", "a", "1abc", "sks_lulus", "x y", ""])
def test_bad_feature_names_rejected(name):
    with pytest.raises(UnsafeExpression):
        validate(DerivedFeature(name, "ipk * 2"), NAMES)


def test_valid_expression_accepted():
    validate(DerivedFeature("beban_kredit", "(sks_tertunda - sks_lulus) / 2 + -1.5"), NAMES)


def test_academic_record_has_no_identity_fields():
    rec = AcademicRecord("u1", 2, 60, 100, 3.0, 1, 80.0)
    assert not any(hasattr(rec, a) for a in ("nrp", "name", "nama", "program"))
    assert set(rec.features()) == {"tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "mk_gagal", "aktivitas"}
