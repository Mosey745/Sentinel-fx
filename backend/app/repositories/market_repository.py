from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.market_data import MarketCandle


class MarketDataRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_candles(self, symbol: str, timeframe: str, limit: int = 250) -> list[MarketCandle]:
        statement = (
            select(MarketCandle)
            .where(MarketCandle.symbol == symbol, MarketCandle.timeframe == timeframe)
            .order_by(desc(MarketCandle.timestamp))
            .limit(limit)
        )
        result = await self.session.execute(statement)
        candles = list(result.scalars().all())
        candles.reverse()
        return candles

    async def save_candles(self, candles: list[MarketCandle]) -> None:
        self.session.add_all(candles)
        await self.session.commit()

