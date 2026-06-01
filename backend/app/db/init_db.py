from sqlalchemy.ext.asyncio import AsyncEngine

from backend.app.db.base import Base
from backend.app.models import ai_prediction, market_data, performance_metric, signal, trade, user_setting


async def create_database(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

