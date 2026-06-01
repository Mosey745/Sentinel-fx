from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.ai_prediction import AIPrediction


class AIPredictionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, prediction: AIPrediction) -> AIPrediction:
        self.session.add(prediction)
        await self.session.commit()
        await self.session.refresh(prediction)
        return prediction

    async def latest(self, limit: int = 50) -> list[AIPrediction]:
        result = await self.session.execute(
            select(AIPrediction).order_by(desc(AIPrediction.predicted_at)).limit(limit)
        )
        return list(result.scalars().all())

