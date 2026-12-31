import sqlalchemy

from src.models.db.risk_assessment import RiskAssessment
from src.repository.crud.base import BaseCRUDRepository
from src.services.risk.model import RiskPrediction
from src.utilities.exceptions.database import EntityDoesNotExist


class RiskAssessmentCRUDRepository(BaseCRUDRepository):
    async def create_assessment(
        self,
        features: dict,
        prediction: RiskPrediction,
        *,
        moodle_user_id: int | None = None,
        account_id: int | None = None,
        course_id: int | None = None,
        feature_source: str = "manual",
    ) -> RiskAssessment:
        new_assessment = RiskAssessment(
            moodle_user_id=moodle_user_id,
            account_id=account_id,
            course_id=course_id,
            features_json=features,
            predicted_label=prediction.predicted_label,
            dropout_probability=prediction.dropout_probability,
            risk_tier=prediction.risk_tier,
            model_version=prediction.model_version,
            feature_source=feature_source,
        )

        self.async_session.add(instance=new_assessment)
        await self.async_session.commit()
        await self.async_session.refresh(instance=new_assessment)

        return new_assessment

    async def read_assessment_by_id(self, id: int) -> RiskAssessment:
        stmt = sqlalchemy.select(RiskAssessment).where(RiskAssessment.id == id)
        query = await self.async_session.execute(statement=stmt)
        db_assessment = query.scalar()

        if not db_assessment:
            raise EntityDoesNotExist(f"Risk assessment with id `{id}` does not exist!")

        return db_assessment

    async def read_latest_by_moodle_user_id(self, moodle_user_id: int) -> RiskAssessment:
        stmt = (
            sqlalchemy.select(RiskAssessment)
            .where(RiskAssessment.moodle_user_id == moodle_user_id)
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )
        query = await self.async_session.execute(statement=stmt)
        db_assessment = query.scalar()

        if not db_assessment:
            raise EntityDoesNotExist(f"No risk assessment exists for Moodle user `{moodle_user_id}`!")

        return db_assessment
