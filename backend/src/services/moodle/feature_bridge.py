"""Maps Moodle grade data onto the 9 UCI academic-only/running columns the risk
model expects (see services/risk/features.py). This is the "bridge" flagged in
claude/CLAUDE.md's "Relationship to sage-ta's AES pipeline" section: a UCI-trained
model applied to LMS-derived features is a cold-start/bootstrap prior, not a
validated final model, and this mapping is explicitly approximate in places.

Confidence per feature (see claude/CLAUDE.md's sage-ta integration section for the
full table and rationale):
  - Solid: enrolled, evaluations, grade, without_evaluations (computed directly
    from grade_items/grade_grades rows).
  - Solid-ish (documented fallback): approved (uses gradepass, falling back to a
    0.6*grademax heuristic when gradepass is unset/0, which is common in default
    Moodle setups).
  - Approximate/unavailable — NOT computed here, must be supplied by the caller:
    previous_qualification, previous_qualification_grade, admission_grade, credited.
    None of these are native LMS concepts (they're admissions-office data); a real
    deployment needs a custom Moodle profile field or an institution-provided
    default. This function raises rather than silently defaulting them, so gaps
    stay visible instead of quietly degrading predictions.
"""
import statistics

PASS_FALLBACK_RATIO = 0.6  # used when a grade_item's gradepass is 0/unset

# UCI's curricular-unit grades are on a 0-20 scale.
UCI_GRADE_SCALE = 20.0


class MissingAdmissionFeatures(Exception):
    """Raised when the non-LMS-derivable features aren't supplied by the caller."""


def build_academic_features(
    grade_rows: list[dict],
    *,
    previous_qualification: float | None = None,
    previous_qualification_grade: float | None = None,
    admission_grade: float | None = None,
    credited: float = 0.0,
) -> dict:
    """grade_rows: output of MoodleDBClient.fetch_grade_records(), already filtered to
    the relevant term's courses by the caller (see the "term 1 filtering" note below).

    credited defaults to 0.0 since Moodle has no native "recognized prior learning
    credit" concept by default — override if the institution tracks this some other way.
    """
    if previous_qualification is None or previous_qualification_grade is None or admission_grade is None:
        raise MissingAdmissionFeatures(
            "previous_qualification, previous_qualification_grade, and admission_grade "
            "aren't derivable from Moodle grade data — supply them explicitly (e.g. from a "
            "custom Moodle profile field or an institution-provided default), or the "
            "prediction will silently rest on missing information."
        )

    enrolled = len(grade_rows)
    graded_rows = [r for r in grade_rows if r.get("finalgrade") is not None]
    evaluations = len(graded_rows)
    without_evaluations = enrolled - evaluations

    approved = 0
    scaled_grades = []
    for row in graded_rows:
        grademax = row.get("grademax") or 0
        finalgrade = row["finalgrade"]
        gradepass = row.get("gradepass") or 0

        threshold = gradepass if gradepass > 0 else PASS_FALLBACK_RATIO * grademax
        if finalgrade >= threshold:
            approved += 1

        if grademax:
            scaled_grades.append((finalgrade / grademax) * UCI_GRADE_SCALE)

    mean_grade = statistics.mean(scaled_grades) if scaled_grades else 0.0

    return {
        "Previous qualification": previous_qualification,
        "Previous qualification (grade)": previous_qualification_grade,
        "Admission grade": admission_grade,
        "Curricular units 1st sem (credited)": credited,
        "Curricular units 1st sem (enrolled)": float(enrolled),
        "Curricular units 1st sem (evaluations)": float(evaluations),
        "Curricular units 1st sem (approved)": float(approved),
        "Curricular units 1st sem (grade)": mean_grade,
        "Curricular units 1st sem (without evaluations)": float(without_evaluations),
    }
