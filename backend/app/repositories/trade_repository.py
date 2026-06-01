from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.trade import Trade


class TradeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, trade: Trade) -> Trade:
        self.session.add(trade)
        await self.session.commit()
        await self.session.refresh(trade)
        return trade

    async def list_open(self) -> list[Trade]:
        result = await self.session.execute(
            select(Trade).where(Trade.status.in_(["open", "partial"])).order_by(desc(Trade.opened_at))
        )
        return list(result.scalars().all())

    async def latest(self, limit: int = 50) -> list[Trade]:
        result = await self.session.execute(select(Trade).order_by(desc(Trade.created_at)).limit(limit))
        return list(result.scalars().all())

    async def get(self, trade_id: str) -> Trade | None:
        result = await self.session.execute(select(Trade).where(Trade.id == trade_id))
        return result.scalar_one_or_none()

    async def get_by_broker_ticket(self, broker_ticket: int) -> Trade | None:
        result = await self.session.execute(select(Trade).where(Trade.broker_ticket == broker_ticket))
        return result.scalar_one_or_none()

    async def update(self, trade: Trade) -> Trade:
        self.session.add(trade)
        await self.session.commit()
        await self.session.refresh(trade)
        return trade
