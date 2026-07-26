"""Standalone smoke test for the AES module — one Gemini call, no DB, no Moodle.

Usage (from sage-ta/backend/):
    ./.venv/Scripts/python.exe scripts/test_aes_module.py
    ./.venv/Scripts/python.exe scripts/test_aes_module.py --text-file path/to/essay.txt

Requires GEMINI_API_KEY set in sage-ta/.env — use your own key here, separate from
penelitian/experiments' (see .env.example for why).
"""
import argparse
import dataclasses
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

SAMPLE_ESSAY = """
Technology has changed how student learn in many way. In the past, student only
have textbook and teacher to help them, but now there is internet, so student can
find information much faster than before. However, this also bring some problem,
because not all student know how to use internet properly, and some of them just
copy answer without understanding it. In conclusion, technology is good for
education, but school need to teach student how to use it wisely, otherwise the
benefit will not be fully use.
""".strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text-file", type=Path, default=None, help="Path to a .txt file with the essay to score.")
    args = parser.parse_args()

    from src.services.aes.scorer import score_essay

    essay_text = args.text_file.read_text(encoding="utf-8") if args.text_file else SAMPLE_ESSAY

    print(f"Scoring essay ({len(essay_text)} chars)...\n")
    result = score_essay(essay_text)

    for field in dataclasses.fields(result):
        if field.name == "raw_response":
            continue
        print(f"  {field.name}: {getattr(result, field.name)}")


if __name__ == "__main__":
    main()
