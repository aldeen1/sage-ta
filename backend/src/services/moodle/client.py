"""Direct-DB client for Moodle.

This is the MVP integration shortcut, not the "correct" production pattern:
research report 3 (`claude/research-reports/3-Technical Architecture and
Regulatory Compliance...md`) recommends LTI 1.3 Advantage's AGS (Assignment and
Grade Services) for grade passback instead of writing Moodle's tables directly
— report 6 explicitly warns decoupled LTI 1.3 avoids the "bottlenecks at exam
time" that DB-coupled plugins hit. Direct DB access is used here because it's
what's buildable without standing up a full LTI registration/OIDC handshake;
migrating `push_grade` to AGS is tracked in claude/todos/sage-ta-aes-risk-integration.md.

Moodle is a SEPARATE database from sage-ta's own (see MOODLE_DB_* settings) —
this client owns its own engine and is NOT a BaseCRUDRepository (that base
class is wired to sage-ta's own async_session via get_repository/get_async_session).

None of this has been exercised against a live Moodle instance — recon found the
local `moodle/` checkout has no docker-compose/env and cannot currently boot (see
claude/CLAUDE.md's sage-ta integration section). Built against the real, verified
schema (table prefix `m_`, confirmed via that checkout) so it's ready once Moodle
is up; verification is deferred to the TODO checklist.
"""
import datetime
import typing

from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from src.config.manager import settings as app_settings


class MoodleGradeItemNotFound(Exception):
    """Raised when push_grade can't find a matching grade_item for the assignment."""


class MoodleDBClient:
    def __init__(self, settings=None):
        self.settings = settings or app_settings
        self.prefix = self.settings.MOODLE_DB_TABLE_PREFIX
        self.engine: AsyncEngine = create_async_engine(self._build_url(), echo=False)

    def _build_url(self) -> str:
        s = self.settings
        if s.MOODLE_DB_TYPE == "mariadb":
            dialect = "mysql+aiomysql"
        else:
            dialect = "postgresql+asyncpg"
        return f"{dialect}://{s.MOODLE_DB_USERNAME}:{s.MOODLE_DB_PASSWORD}@{s.MOODLE_DB_HOST}:{s.MOODLE_DB_PORT}/{s.MOODLE_DB_NAME}"

    async def close(self) -> None:
        await self.engine.dispose()

    async def fetch_essay_submissions(self, assignment_id: int) -> list[dict]:
        """Submitted (not draft) online-text submissions for one mod_assign instance."""
        query = text(
            f"""
            SELECT s.id AS submission_id, s.userid AS user_id, s.assignment AS assignment_id,
                   ot.onlinetext AS essay_text, s.status AS status
            FROM {self.prefix}assign_submission s
            JOIN {self.prefix}assignsubmission_onlinetext ot
              ON ot.submission = s.id AND ot.assignment = s.assignment
            WHERE s.assignment = :assignment_id AND s.status = 'submitted' AND s.latest = 1
            """
        )
        async with self.engine.connect() as conn:
            result = await conn.execute(query, {"assignment_id": assignment_id})
            return [dict(row._mapping) for row in result]

    async def push_grade(self, assignment_id: int, user_id: int, grade: float, feedback: str = "") -> None:
        """Writes an AES score into Moodle's gradebook for one (assignment, user) pair.

        MVP shortcut: upserts m_assign_grades and m_grade_grades.finalgrade directly.
        Assumes the assignment's grade_item already exists (Moodle creates it when the
        assignment activity is created) — raises MoodleGradeItemNotFound otherwise rather
        than silently fabricating one, since grade_item creation has side effects (gradebook
        category placement, etc.) this client isn't set up to handle correctly.
        """
        now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())

        async with self.engine.begin() as conn:
            grade_item = (
                await conn.execute(
                    text(
                        f"SELECT id FROM {self.prefix}grade_items "
                        "WHERE itemmodule = 'assign' AND iteminstance = :assignment_id"
                    ),
                    {"assignment_id": assignment_id},
                )
            ).first()
            if grade_item is None:
                raise MoodleGradeItemNotFound(
                    f"No grade_item for assignment {assignment_id} — has the activity been created in Moodle?"
                )
            grade_item_id = grade_item.id

            existing = (
                await conn.execute(
                    text(
                        f"SELECT id FROM {self.prefix}assign_grades "
                        "WHERE assignment = :assignment_id AND userid = :user_id"
                    ),
                    {"assignment_id": assignment_id, "user_id": user_id},
                )
            ).first()

            if existing is None:
                await conn.execute(
                    text(
                        f"INSERT INTO {self.prefix}assign_grades "
                        "(assignment, userid, timecreated, timemodified, grader, grade, attemptnumber) "
                        "VALUES (:assignment_id, :user_id, :now, :now, 0, :grade, 0)"
                    ),
                    {"assignment_id": assignment_id, "user_id": user_id, "now": now, "grade": grade},
                )
            else:
                await conn.execute(
                    text(
                        f"UPDATE {self.prefix}assign_grades SET grade = :grade, timemodified = :now "
                        "WHERE id = :id"
                    ),
                    {"grade": grade, "now": now, "id": existing.id},
                )

            existing_grade_grade = (
                await conn.execute(
                    text(f"SELECT id FROM {self.prefix}grade_grades WHERE itemid = :item_id AND userid = :user_id"),
                    {"item_id": grade_item_id, "user_id": user_id},
                )
            ).first()

            if existing_grade_grade is None:
                await conn.execute(
                    text(
                        f"INSERT INTO {self.prefix}grade_grades "
                        "(itemid, userid, rawgrade, finalgrade, feedback, timecreated, timemodified) "
                        "VALUES (:item_id, :user_id, :grade, :grade, :feedback, :now, :now)"
                    ),
                    {"item_id": grade_item_id, "user_id": user_id, "grade": grade, "feedback": feedback, "now": now},
                )
            else:
                await conn.execute(
                    text(
                        f"UPDATE {self.prefix}grade_grades "
                        "SET rawgrade = :grade, finalgrade = :grade, feedback = :feedback, timemodified = :now "
                        "WHERE id = :id"
                    ),
                    {"grade": grade, "feedback": feedback, "now": now, "id": existing_grade_grade.id},
                )

    async def fetch_grade_records(self, user_id: int, course_ids: typing.Sequence[int]) -> list[dict]:
        """Raw grade_items x grade_grades rows for a student across the given courses —
        input to services/moodle/feature_bridge.py.
        """
        if not course_ids:
            return []
        query = text(
            f"""
            SELECT gi.id AS grade_item_id, gi.courseid AS course_id, gi.itemname AS item_name,
                   gi.grademax AS grademax, gi.gradepass AS gradepass, gg.finalgrade AS finalgrade
            FROM {self.prefix}grade_items gi
            LEFT JOIN {self.prefix}grade_grades gg ON gg.itemid = gi.id AND gg.userid = :user_id
            WHERE gi.courseid IN :course_ids AND gi.itemtype = 'mod'
            """
        ).bindparams(bindparam("course_ids", expanding=True))
        async with self.engine.connect() as conn:
            result = await conn.execute(query, {"user_id": user_id, "course_ids": list(course_ids)})
            return [dict(row._mapping) for row in result]
