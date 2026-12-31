"""Multi-trait AES rubric + prompt construction.

Per research report 6 (`claude/research-reports/6-Systematic Literature Review of
AES.md`): decompose scoring into traits (grammar, organization, coherence,
vocabulary, syntactic complexity) rather than one holistic number, then align
those trait scores against an overall holistic score. This is raw prompting —
report 6 found standalone prompting on closed models underperforms RAG-grounded
grounding (rubric/exemplar retrieval), which is flagged here as a documented
future upgrade, not built in this pass.
"""

RUBRIC_VERSION = "v1"

TRAITS = ("grammar", "organization", "coherence", "vocabulary", "syntactic_complexity")

RUBRIC_DESCRIPTIONS = {
    "grammar": "Correctness of grammar, spelling, and punctuation.",
    "organization": "Logical structure: clear introduction, body, and conclusion; ideas flow in a sensible order.",
    "coherence": "How well ideas connect to and build on each other; use of transitions; overall clarity of argument.",
    "vocabulary": "Range and precision of word choice; avoidance of repetition; appropriateness to register.",
    "syntactic_complexity": "Variety and sophistication of sentence structures.",
}


def build_scoring_prompt(essay_text: str, max_score: float = 100.0, assignment_context: str | None = None) -> str:
    trait_lines = "\n".join(f'- "{t}": {desc}' for t, desc in RUBRIC_DESCRIPTIONS.items())
    context_line = f"\nAssignment context: {assignment_context}\n" if assignment_context else ""

    return f"""You are an experienced academic essay grader. Score the student essay below on a
0-{max_score:g} scale, broken down by trait, per this rubric:

{trait_lines}
{context_line}
Essay:
\"\"\"
{essay_text}
\"\"\"

Score each trait on the same 0-{max_score:g} scale, then give one holistic score on the
same scale that reflects your overall judgment (it does not have to be a simple
average of the traits — use your judgment, but keep it consistent with them).

Respond with ONLY a single JSON object, no other text, no markdown fences, in exactly
this shape:
{{
  "grammar": <number>,
  "organization": <number>,
  "coherence": <number>,
  "vocabulary": <number>,
  "syntactic_complexity": <number>,
  "holistic_score": <number>,
  "feedback": "<2-4 sentences of specific, actionable feedback for the student>"
}}"""
