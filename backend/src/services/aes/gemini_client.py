"""Shared Gemini client + rate-limit-aware call helper for the AES module.

Mirrors `penelitian/experiments/_common/llm_config.py`'s pacing/backoff design (15
req/min free-tier cap, paced calls instead of bursting) but reads sage-ta's own
settings — this module intentionally uses a *separate* GEMINI_API_KEY from the
thesis experiments so AES testing doesn't compete for the same 500 req/day
free-tier quota discovered there (see claude/CLAUDE.md's sage-ta integration
section).
"""
import re
import time

from google import genai
from google.genai import types

from src.config.manager import settings

MIN_SECONDS_BETWEEN_CALLS = 4.1  # 60/15 + a small buffer, to stay under the 15 req/min cap

_last_call_time = 0.0


def get_client() -> genai.Client:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to sage-ta/.env (a key of your own, separate "
            "from penelitian/experiments' — see .env.example)."
        )
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _parse_retry_delay(error_message: str) -> float | None:
    m = re.search(r"retry in ([\d.]+)s", error_message)
    return float(m.group(1)) + 0.5 if m else None


def call_gemini(
    client: genai.Client,
    prompt: str,
    model: str | None = None,
    max_output_tokens: int = 512,
    temperature: float = 0.0,
    retries: int = 5,
) -> str:
    """Blocking, rate-limit-paced call. Sleeps as needed before each call to stay under
    ~15 req/min, and on a 429 sleeps the server-suggested retryDelay (falling back to
    exponential backoff) before retrying.
    """
    global _last_call_time
    model = model or settings.AES_GEMINI_MODEL

    last_exc: Exception | None = None
    for attempt in range(retries):
        elapsed = time.time() - _last_call_time
        if elapsed < MIN_SECONDS_BETWEEN_CALLS:
            time.sleep(MIN_SECONDS_BETWEEN_CALLS - elapsed)

        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature, max_output_tokens=max_output_tokens),
            )
            _last_call_time = time.time()
            return resp.text or ""
        except Exception as e:  # noqa: BLE001 - genai raises a mix of exception types on HTTP errors
            _last_call_time = time.time()
            last_exc = e
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                delay = _parse_retry_delay(msg) or (5 * (attempt + 1))
                time.sleep(delay)
                continue
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Gemini call failed after {retries} attempts") from last_exc
