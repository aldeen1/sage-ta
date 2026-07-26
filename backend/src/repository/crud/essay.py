import typing

import sqlalchemy

from src.models.db.essay_score import EssayScore
from src.models.db.essay_submission import EssaySubmission
from src.models.schemas.aes import EssaySubmissionInCreate
from src.repository.crud.base import BaseCRUDRepository
from src.services.aes.scorer import EssayScoreResult
from src.utilities.exceptions.database import EntityDoesNotExist


class EssayCRUDRepository(BaseCRUDRepository):
    async def create_submission(
        self, submission_create: EssaySubmissionInCreate, source: str = "manual"
    ) -> EssaySubmission:
        new_submission = EssaySubmission(
            moodle_assignment_id=submission_create.moodle_assignment_id,
            moodle_submission_id=submission_create.moodle_submission_id,
            moodle_user_id=submission_create.moodle_user_id,
            essay_text=submission_create.essay_text,
            source=source,
            status="pending",
        )

        self.async_session.add(instance=new_submission)
        await self.async_session.commit()
        await self.async_session.refresh(instance=new_submission)

        return new_submission

    async def create_score(self, submission_id: int, score: EssayScoreResult) -> EssayScore:
        new_score = EssayScore(
            submission_id=submission_id,
            trait_grammar=score.trait_grammar,
            trait_organization=score.trait_organization,
            trait_coherence=score.trait_coherence,
            trait_vocabulary=score.trait_vocabulary,
            trait_syntactic_complexity=score.trait_syntactic_complexity,
            holistic_score=score.holistic_score,
            max_score=score.max_score,
            feedback_text=score.feedback_text,
            rubric_version=score.rubric_version,
            gemini_model=score.gemini_model,
            raw_response=score.raw_response,
        )
        self.async_session.add(instance=new_score)

        update_stmt = (
            sqlalchemy.update(table=EssaySubmission)
            .where(EssaySubmission.id == submission_id)
            .values(status="scored")
        )
        await self.async_session.execute(statement=update_stmt)

        await self.async_session.commit()
        await self.async_session.refresh(instance=new_score)

        return new_score

    async def mark_submission_failed(self, submission_id: int) -> None:
        update_stmt = (
            sqlalchemy.update(table=EssaySubmission)
            .where(EssaySubmission.id == submission_id)
            .values(status="failed")
        )
        await self.async_session.execute(statement=update_stmt)
        await self.async_session.commit()

    async def read_score_by_submission_id(self, submission_id: int) -> EssayScore:
        stmt = sqlalchemy.select(EssayScore).where(EssayScore.submission_id == submission_id)
        query = await self.async_session.execute(statement=stmt)
        db_score = query.scalar()

        if not db_score:
            raise EntityDoesNotExist(f"No score exists for submission `{submission_id}`!")

        return db_score

    async def read_submission_by_id(self, id: int) -> EssaySubmission:
        stmt = sqlalchemy.select(EssaySubmission).where(EssaySubmission.id == id)
        query = await self.async_session.execute(statement=stmt)
        db_submission = query.scalar()

        if not db_submission:
            raise EntityDoesNotExist(f"Essay submission with id `{id}` does not exist!")

        return db_submission

    async def read_submissions_by_status(self, status: str) -> typing.Sequence[EssaySubmission]:
        stmt = sqlalchemy.select(EssaySubmission).where(EssaySubmission.status == status)
        query = await self.async_session.execute(statement=stmt)
        return query.scalars().all()

    async def mark_score_pushed_to_moodle(self, score_id: int) -> None:
        update_stmt = (
            sqlalchemy.update(table=EssayScore)
            .where(EssayScore.id == score_id)
            .values(pushed_to_moodle=True, moodle_push_at=sqlalchemy.func.now())
        )
        await self.async_session.execute(statement=update_stmt)
        await self.async_session.commit()
