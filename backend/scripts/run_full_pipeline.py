"""The full architecture, end to end: scan submissions from Moodle -> score them with
AES -> write the AES result back into Moodle's own gradebook -> read grade data back
out of Moodle -> feed the predictive risk model -> print a per-student risk summary.

Requires sage-ta's own Postgres running (`docker-compose up db` from sage-ta/) either
way, since AES scores and risk assessments are persisted to sage-ta's own DB regardless
of --dry-run.

Usage (from sage-ta/backend/):
    ./.venv/Scripts/python.exe scripts/run_full_pipeline.py --dry-run
    ./.venv/Scripts/python.exe scripts/run_full_pipeline.py --assignment-id 1 --course-ids 1

--dry-run swaps the real MoodleDBClient for a fixture-backed fake (scripts/fixtures/
sample_moodle_{submissions,grades}.json), so the AES + risk steps are fully exercisable
without a live Moodle instance — which this repo's `moodle/` checkout currently isn't
(no docker-compose/env present, see claude/CLAUDE.md's sage-ta integration section).
Live mode (no --dry-run) needs MOODLE_DB_* env vars pointing at a running instance and
is NOT currently verifiable end-to-end for that reason — it's wired against Moodle's
real, confirmed schema, but untested live. See claude/todos/sage-ta-aes-risk-integration.md.
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.schemas.aes import EssaySubmissionInCreate
from src.repository.crud.essay import EssayCRUDRepository
from src.repository.crud.risk import RiskAssessmentCRUDRepository
from src.repository.database import async_db
from src.services.aes.gemini_client import get_client as get_gemini_client
from src.services.aes.scorer import AESParsingError, score_essay
from src.services.moodle.client import MoodleDBClient
from src.services.moodle.feature_bridge import build_academic_features
from src.services.risk.model import RiskPredictor

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class FixtureMoodleClient:
    """Stands in for MoodleDBClient in --dry-run mode, reading scripts/fixtures/*.json
    instead of a live Moodle DB. Same method surface as the real client.
    """

    def __init__(self):
        self.submissions = json.loads((FIXTURES_DIR / "sample_moodle_submissions.json").read_text())
        self.grades = json.loads((FIXTURES_DIR / "sample_moodle_grades.json").read_text())

    async def fetch_essay_submissions(self, assignment_id: int) -> list[dict]:
        return [s for s in self.submissions if s["assignment_id"] == assignment_id]

    async def push_grade(self, assignment_id: int, user_id: int, grade: float, feedback: str = "") -> None:
        print(f"    [dry-run] would push grade {grade:.1f} to Moodle: assignment={assignment_id} user={user_id}")

    async def fetch_grade_records(self, user_id: int, course_ids: list[int]) -> list[dict]:
        return [r for r in self.grades if r["user_id"] == user_id and r["course_id"] in course_ids]

    async def close(self) -> None:
        pass


async def run(assignment_id: int, course_ids: list[int], dry_run: bool) -> None:
    moodle = FixtureMoodleClient() if dry_run else MoodleDBClient()
    gemini_client = get_gemini_client()
    predictor = RiskPredictor()

    session = async_db.async_sessionmaker()
    essay_repo = EssayCRUDRepository(async_session=session)
    risk_repo = RiskAssessmentCRUDRepository(async_session=session)

    submissions = await moodle.fetch_essay_submissions(assignment_id)
    print(f"Found {len(submissions)} submission(s) for assignment {assignment_id}.\n")

    summary = []
    for sub in submissions:
        print(f"--- user {sub['user_id']} (submission {sub['submission_id']}) ---")

        db_submission = await essay_repo.create_submission(
            EssaySubmissionInCreate(
                essay_text=sub["essay_text"],
                moodle_assignment_id=assignment_id,
                moodle_submission_id=sub["submission_id"],
                moodle_user_id=sub["user_id"],
            ),
            source="moodle",
        )

        try:
            score = score_essay(sub["essay_text"], client=gemini_client)
        except AESParsingError as e:
            await essay_repo.mark_submission_failed(db_submission.id)
            print(f"  AES scoring failed: {e}\n")
            continue

        db_score = await essay_repo.create_score(db_submission.id, score)
        print(f"  AES holistic score: {score.holistic_score:.1f}/{score.max_score:g}")

        await moodle.push_grade(assignment_id, sub["user_id"], score.holistic_score, score.feedback_text)
        await essay_repo.mark_score_pushed_to_moodle(db_score.id)

        grade_rows = await moodle.fetch_grade_records(user_id=sub["user_id"], course_ids=course_ids)
        features = build_academic_features(
            grade_rows,
            previous_qualification=sub["previous_qualification"],
            previous_qualification_grade=sub["previous_qualification_grade"],
            admission_grade=sub["admission_grade"],
        )
        prediction = predictor.predict(features)
        await risk_repo.create_assessment(
            features=features,
            prediction=prediction,
            moodle_user_id=sub["user_id"],
            course_id=course_ids[0] if course_ids else None,
            feature_source="moodle",
        )
        print(f"  Risk: {prediction.predicted_label} (p={prediction.dropout_probability:.3f}, tier={prediction.risk_tier})\n")

        summary.append((sub["user_id"], score.holistic_score, prediction.risk_tier, prediction.dropout_probability))

    await moodle.close()
    await session.close()

    print("Summary:")
    print(f"{'user_id':>8} {'aes_score':>10} {'risk_tier':>10} {'dropout_prob':>13}")
    for user_id, aes_score, tier, prob in summary:
        print(f"{user_id:>8} {aes_score:>10.1f} {tier:>10} {prob:>13.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--assignment-id", type=int, default=1)
    parser.add_argument("--course-ids", type=int, nargs="+", default=[1])
    parser.add_argument("--dry-run", action="store_true", help="Use fixture data instead of a live Moodle DB.")
    args = parser.parse_args()

    if not args.dry_run:
        print(
            "WARNING: live mode needs a running Moodle instance (MOODLE_DB_* env vars) — "
            "this repo's local Moodle checkout doesn't have one yet. See "
            "claude/todos/sage-ta-aes-risk-integration.md.\n"
        )

    asyncio.run(run(args.assignment_id, args.course_ids, args.dry_run))


if __name__ == "__main__":
    main()
