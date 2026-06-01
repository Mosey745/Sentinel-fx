from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.signal import Signal


class SignalRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, signal: Signal) -> Signal:
        self.session.add(signal)
        await self.session.commit()
        await self.session.refresh(signal)
        return signal

    async def latest(self, limit: int = 50) -> list[Signal]:
        result = await self.session.execute(select(Signal).order_by(desc(Signal.timestamp)).limit(limit))
        return list(result.scalars().all())

