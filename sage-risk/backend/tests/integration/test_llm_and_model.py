import json

import httpx
import pytest

from app.ml.feature_suggester import ChainedSuggester, CreditRatioSuggester, LLMFeatureSuggester
from app.repository.cohort_repository import CohortRepository
from app.ml.model_factory import CATALOG
from app.model.student import AcademicRecord, Cohort


def suggester(handler, rounds=1):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return LLMFeatureSuggester("http://llm.local/v1", "m", "k", rounds, client=client)


def reply(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_llm_request_contains_descriptions_only_and_auth_header():
    seen = {}

    def handler(request):
        seen["body"], seen["auth"], seen["url"] = request.content.decode(), request.headers.get("authorization"), str(request.url)
        return reply('{"features":[{"name":"beban_kredit","expression":"sks_tertunda / (sks_lulus + 1)"}]}')

    out = suggester(handler).suggest(CATALOG)
    assert [f.name for f in out] == ["beban_kredit"]
    assert seen["url"].endswith("/chat/completions") and seen["auth"] == "Bearer k"
    payload = json.loads(seen["body"])["messages"][0]["content"]
    assert all(c.name in payload for c in CATALOG)
    for secret in ("5025", "Mahasiswa", "nrp", "Teknik"):
        assert secret not in payload


def test_unsafe_and_malformed_suggestions_are_dropped():
    bad = '{"features":[{"name":"x1y","expression":"__import__(\'os\')"},{"name":"ok_fitur","expression":"ipk * 2"},{"name":"sks_lulus","expression":"ipk"}]}'
    assert [f.name for f in suggester(lambda r: reply("teks sebelum " + bad + " sesudah")).suggest(CATALOG)] == ["ok_fitur"]
    assert suggester(lambda r: reply("tidak ada json")).suggest(CATALOG) == []
    assert suggester(lambda r: reply("{rusak")).suggest(CATALOG) == []
    assert suggester(lambda r: httpx.Response(500)).suggest(CATALOG) == []


def test_chained_falls_back_to_credit_ratio_when_llm_fails():
    chain = ChainedSuggester(suggester(lambda r: httpx.Response(500)), CreditRatioSuggester())
    assert [f.name for f in chain.suggest(CATALOG)] == ["rasio_kemajuan_kredit"]
    assert chain.used_fallback and not chain.needs_selection


def test_chained_without_llm_and_with_llm():
    assert ChainedSuggester(None, CreditRatioSuggester()).used_fallback
    ok = suggester(lambda r: reply('{"features":[{"name":"abc_fitur","expression":"ipk + 1"}]}'))
    chain = ChainedSuggester(ok, CreditRatioSuggester())
    assert [f.name for f in chain.suggest(CATALOG)] == ["abc_fitur"] and chain.needs_selection


def test_repeated_rounds_deduplicate_by_expression():
    out = suggester(lambda r: reply('{"features":[{"name":"abc_fitur","expression":"ipk + 1"}]}'), rounds=3).suggest(CATALOG)
    assert len(out) == 1


def rec(i, **kw):
    base = dict(tahun_studi=2, sks_lulus=60.0, sks_tertunda=100.0, ipk=3.0, mk_gagal=1, aktivitas=80.0)
    base.update(kw)
    return AcademicRecord(f"u{i}", **base)


def test_real_model_outputs_probabilities_and_shap(real_model):
    low = rec(1, tahun_studi=3, sks_lulus=170.0, sks_tertunda=40.0, ipk=3.6, mk_gagal=0, aktivitas=250.0)
    high = rec(2, tahun_studi=4, sks_lulus=60.0, sks_tertunda=170.0, ipk=1.6, mk_gagal=9, aktivitas=8.0)
    p_low, p_high = real_model.predict([low, high])
    assert 0 <= p_low.probability < p_high.probability <= 1
    assert [c.feature for c in p_high.contributions] == list(real_model.feature_names)
    assert "rasio_kemajuan_kredit" in real_model.feature_names
    assert real_model.predict([]) == []


def test_real_model_is_deterministic_and_order_independent(real_model):
    a, b = rec(1), rec(2, ipk=1.5, mk_gagal=8)
    first = {p.uuid: p.probability for p in real_model.predict([a, b])}
    second = {p.uuid: p.probability for p in real_model.predict([b, a])}
    assert first == pytest.approx(second)


def test_model_save_and_load_roundtrip(real_model, tmp_path):
    from app.ml.risk_model import CatBoostRiskModel

    real_model.save(tmp_path)
    loaded = CatBoostRiskModel.load(tmp_path)
    r = rec(1)
    assert loaded.predict([r])[0].probability == pytest.approx(real_model.predict([r])[0].probability)
    assert loaded.feature_names == real_model.feature_names


def test_repository_evicts_oldest_and_deletes():
    repo = CohortRepository(max_sessions=2)
    for sid in ("a", "b", "c"):
        repo.save(sid, Cohort({}, {}, {}))
    assert repo.get("a") is None and repo.get("b") and repo.get("c")
    repo.delete("b")
    repo.delete("zzz")
    assert repo.get("b") is None
