"""Adaptor penyaran fitur: LLM dengan API kompatibel OpenAI, rasio kredit tetap, dan rangkaian keduanya.

LLM hanya menerima deskripsi fitur (nama, arti, rentang). Baris mahasiswa tidak pernah dikirim."""
from __future__ import annotations

import json
import logging
import re
from typing import Sequence

import httpx

from ...application.ports import FeatureSuggester
from ...domain.derived_features import CREDIT_RATIO, DerivedFeature, FeatureDescription, validate
from ...domain.errors import UnsafeExpression

log = logging.getLogger(__name__)

PROMPT = (
    "You help predict student dropout. The table has these numeric columns (name, meaning, range):\n{catalog}\n"
    "Propose up to 3 new features. Each feature is an arithmetic expression over the column names using only "
    "+, -, *, / and numeric constants. Reply with JSON only: "
    '{{"features":[{{"name":"snake_case_name","expression":"..."}}]}}'
)


class OpenAICompatibleSuggester(FeatureSuggester):
    needs_selection = True

    def __init__(self, base_url: str, model: str, api_key: str = "", rounds: int = 3, timeout: float = 60.0, client: httpx.Client | None = None):
        self._base, self._model, self._key, self._rounds = base_url.rstrip("/"), model, api_key, max(1, rounds)
        self._client = client or httpx.Client(timeout=timeout)

    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        text = "\n".join(f"- {c.name}: {c.meaning}, {c.minimum:g} to {c.maximum:g}" for c in catalog)
        allowed = {c.name for c in catalog}
        found: dict[str, DerivedFeature] = {}
        for _ in range(self._rounds):
            try:
                for feature in self._ask(PROMPT.format(catalog=text)):
                    try:
                        validate(feature, allowed)
                    except UnsafeExpression as exc:
                        log.warning("fitur dari LLM ditolak: %s", exc)
                        continue
                    found.setdefault(feature.expression, feature)
            except Exception as exc:  # LLM tidak tersedia atau jawabannya rusak, putaran dilewati
                log.warning("pemanggilan LLM gagal: %s", exc)
        names, unique = set(), []
        for f in found.values():
            if f.name not in names:
                names.add(f.name)
                unique.append(f)
        return unique

    def _ask(self, prompt: str) -> list[DerivedFeature]:
        headers = {"Authorization": f"Bearer {self._key}"} if self._key else {}
        resp = self._client.post(
            f"{self._base}/chat/completions", headers=headers,
            json={"model": self._model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            return []
        items = json.loads(match.group(0)).get("features", [])
        return [DerivedFeature(str(i["name"]), str(i["expression"])) for i in items if isinstance(i, dict) and "name" in i and "expression" in i]


class CreditRatioSuggester(FeatureSuggester):
    """Cadangan tetap: rasio kemajuan kredit, fitur yang paling sering ditemukan LLM pada Bab IV."""

    needs_selection = False

    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        return [CREDIT_RATIO]


class ChainedSuggester(FeatureSuggester):
    def __init__(self, primary: FeatureSuggester | None, fallback: FeatureSuggester):
        self._primary, self._fallback = primary, fallback
        self.needs_selection = False  # benar hanya jika hasil terakhir berasal dari LLM
        self.used_fallback = primary is None

    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        if self._primary is not None:
            try:
                features = self._primary.suggest(catalog)
            except Exception as exc:
                log.warning("penyaran utama gagal: %s", exc)
                features = []
            if features:
                self.needs_selection, self.used_fallback = True, False
                return features
        self.needs_selection, self.used_fallback = False, True
        return self._fallback.suggest(catalog)
