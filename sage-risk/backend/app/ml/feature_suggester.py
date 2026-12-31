"""Where derived features come from: an LLM with an OpenAI-compatible API, or the fixed credit ratio.

The LLM only receives feature descriptions (name, meaning, range). Student rows are never sent.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Sequence

import httpx

from ..core.exceptions import UnsafeExpression
from ..model.derived_feature import CREDIT_RATIO, DerivedFeature, FeatureDescription, validate

log = logging.getLogger(__name__)

PROMPT = (
    "You help predict student dropout. The table has these numeric columns (name, meaning, range):\n{catalog}\n"
    "Propose up to 3 new features. Each feature is an arithmetic expression over the column names using only "
    "+, -, *, / and numeric constants. Reply with JSON only: "
    '{{"features":[{{"name":"snake_case_name","expression":"..."}}]}}'
)


class LLMFeatureSuggester:
    """Asks the LLM several rounds and keeps every safe, distinct formula."""

    needs_selection = True

    def __init__(self, base_url: str, model: str, api_key: str = "", rounds: int = 3, timeout: float = 60.0, client: httpx.Client | None = None):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._api_key = api_key
        self._rounds = max(1, rounds)
        self._client = client or httpx.Client(timeout=timeout)

    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        catalog_text = "\n".join(f"- {c.name}: {c.meaning}, {c.minimum:g} to {c.maximum:g}" for c in catalog)
        allowed_names = {c.name for c in catalog}
        by_expression: dict[str, DerivedFeature] = {}

        for _ in range(self._rounds):
            try:
                answer = self._ask(PROMPT.format(catalog=catalog_text))
            except Exception as exc:  # LLM down or the answer is broken: skip this round
                log.warning("pemanggilan LLM gagal: %s", exc)
                continue
            for feature in answer:
                try:
                    validate(feature, allowed_names)
                except UnsafeExpression as exc:
                    log.warning("fitur dari LLM ditolak: %s", exc)
                    continue
                by_expression.setdefault(feature.expression, feature)

        unique, seen_names = [], set()
        for feature in by_expression.values():
            if feature.name not in seen_names:
                seen_names.add(feature.name)
                unique.append(feature)
        return unique

    def _ask(self, prompt: str) -> list[DerivedFeature]:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        body = {"model": self._model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.4}
        response = self._client.post(f"{self._base_url}/chat/completions", headers=headers, json=body)
        response.raise_for_status()

        content = response.json()["choices"][0]["message"]["content"]
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            return []
        items = json.loads(match.group(0)).get("features", [])
        return [
            DerivedFeature(str(item["name"]), str(item["expression"]))
            for item in items
            if isinstance(item, dict) and "name" in item and "expression" in item
        ]


class CreditRatioSuggester:
    """Fixed fallback: the credit progress ratio, the feature the LLM found most often in Chapter IV."""

    needs_selection = False

    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        return [CREDIT_RATIO]


class ChainedSuggester:
    """Tries the LLM first. If there is no LLM, or it gives nothing, uses the fallback."""

    def __init__(self, primary: LLMFeatureSuggester | None, fallback: CreditRatioSuggester):
        self._primary = primary
        self._fallback = fallback
        self.needs_selection = False  # True only when the last answer came from the LLM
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
