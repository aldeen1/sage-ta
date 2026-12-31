"""Orchestrates prompt-building + the Gemini call + response parsing for AES."""
import dataclasses
import json
import re

from google import genai

from src.config.manager import settings
from src.services.aes.gemini_client import call_gemini, get_client
from src.services.aes.prompts import RUBRIC_VERSION, TRAITS, build_scoring_prompt


class AESParsingError(Exception):
    """Raised when Gemini's response can't be parsed into a valid score."""


@dataclasses.dataclass
class EssayScoreResult:
    trait_grammar: float
    trait_organization: float
    trait_coherence: float
    trait_vocabulary: float
    trait_syntactic_complexity: float
    holistic_score: float
    max_score: float
    feedback_text: str
    rubric_version: str
    gemini_model: str
    raw_response: str


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not match:
        raise AESParsingError(f"No JSON object found in Gemini response: {text!r}")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as e:
        raise AESParsingError(f"Gemini response was not valid JSON: {text!r}") from e


def _coerce_score(parsed: dict, key: str, max_score: float) -> float:
    if key not in parsed:
        raise AESParsingError(f"Gemini response is missing required key {key!r}: {parsed!r}")
    try:
        value = float(parsed[key])
    except (TypeError, ValueError) as e:
        raise AESParsingError(f"Gemini response key {key!r} is not numeric: {parsed[key]!r}") from e
    return max(0.0, min(max_score, value))


def score_essay(
    essay_text: str,
    rubric_version: str = RUBRIC_VERSION,
    max_score: float = 100.0,
    assignment_context: str | None = None,
    client: genai.Client | None = None,
) -> EssayScoreResult:
    """Scores one essay via Gemini using the multi-trait rubric in prompts.py.
    Raises AESParsingError if the model's response can't be parsed into a valid score
    (caller decides whether to retry, escalate to a human grader, or fail the submission).
    """
    client = client or get_client()
    prompt = build_scoring_prompt(essay_text, max_score=max_score, assignment_context=assignment_context)
    raw_response = call_gemini(client, prompt, max_output_tokens=512)

    parsed = _extract_json(raw_response)

    trait_scores = {trait: _coerce_score(parsed, trait, max_score) for trait in TRAITS}
    holistic_score = _coerce_score(parsed, "holistic_score", max_score)
    feedback_text = str(parsed.get("feedback", "")).strip()

    return EssayScoreResult(
        trait_grammar=trait_scores["grammar"],
        trait_organization=trait_scores["organization"],
        trait_coherence=trait_scores["coherence"],
        trait_vocabulary=trait_scores["vocabulary"],
        trait_syntactic_complexity=trait_scores["syntactic_complexity"],
        holistic_score=holistic_score,
        max_score=max_score,
        feedback_text=feedback_text,
        rubric_version=rubric_version,
        gemini_model=settings.AES_GEMINI_MODEL,
        raw_response=raw_response,
    )
