from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.app.db.base import Base
from backend.app.models import signal  # noqa: F401
from backend.app.models.trade import Trade
from backend.app.repositories.trade_repository import TradeRepository
from backend.app.core.config import Settings
from backend.app.services.execution.lifecycle import TradeLifecycleManager
from backend.app.services.risk.manager import RiskManager


class FakeGateway:
    async def account_info(self) -> dict:
        return {"balance": 10_000.0, "equity": 10_000.0, "profit": 0.0}

    async def symbol_details(self, symbol: str) -> dict:
        return {"digits": 5, "point": 0.00001, "contract_size": 100000.0}

    async def get_position(self, ticket: int):
        return None

    async def get_deal_history(self, **kwargs):
        return []

    async def close_position(self, **kwargs):
        return {"success": True, "price": 1.1020}

    async def modify_position(self, **kwargs):
        return {"success": True}


class FakeMarketDataEngine:
    def __init__(self, tick: dict) -> None:
        self.tick = tick

    async def latest_tick(self, symbol: str) -> dict:
        return self.tick


class FakeNotifier:
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(self, message: str) -> bool:
        self.messages.append(message)
        return True


class FakeModelService:
    def __init__(self) -> None:
        self.trained_samples: list[tuple[list[dict[str, float]], list[int]]] = []

    def partial_fit(self, samples: list[dict[str, float]], labels: list[int]) -> None:
        self.trained_samples.append((samples, labels))


def build_settings() -> Settings:
    return Settings(
        SECRET_KEY="secret",
        ENCRYPTION_KEY="MDEyMzQ1Njc4OUFCQ0RFRjAxMjM0NTY3ODlBQkNERUY=",
    )


@pytest.mark.asyncio
async def test_trade_lifecycle_closes_paper_trade_and_trains_model():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        trade = Trade(
            symbol="EURUSD",
            timeframe="M15",
            side="buy",
            status="open",
            mode="paper",
            quantity=1.0,
            entry_price=1.1000,
            stop_loss=1.0980,
            take_profit=1.1020,
            strategy="test",
            metadata_json={"ai_features": {"close": 1.1}},
            opened_at=datetime.now(UTC),
        )
        await TradeRepository(session).create(trade)

    model = FakeModelService()
    manager = TradeLifecycleManager(
        settings=build_settings(),
        gateway=FakeGateway(),
        market_data_engine=FakeMarketDataEngine(
            {"symbol": "EURUSD", "bid": 1.1025, "ask": 1.1027, "spread": 0.0002, "timestamp": datetime.now(UTC)}
        ),
        risk_manager=RiskManager(settings=build_settings()),
        trade_quality_model=model,
        telegram_notifier=FakeNotifier(),
        session_factory=session_factory,
    )

    stats = await manager.sync_once()
    assert stats["closed"] == 1

    async with session_factory() as session:
        stored = await TradeRepository(session).latest(limit=1)
        assert stored[0].status == "closed"
        assert stored[0].exit_price == 1.1020
        assert stored[0].pnl == 200.0

    assert model.trained_samples[0][1] == [1]
    await engine.dispose()


@pytest.mark.asyncio
async def test_trade_lifecycle_handles_partial_take_profit_and_trailing_stop():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        trade = Trade(
            symbol="EURUSD",
            timeframe="M15",
            side="buy",
            status="open",
            mode="paper",
            quantity=1.0,
            entry_price=1.1000,
            stop_loss=1.0980,
            take_profit=1.1050,
            trailing_stop=0.0005,
            partial_take_profit=1.1010,
            strategy="test",
            metadata_json={},
            opened_at=datetime.now(UTC),
        )
        await TradeRepository(session).create(trade)

    manager = TradeLifecycleManager(
        settings=build_settings(),
        gateway=FakeGateway(),
        market_data_engine=FakeMarketDataEngine(
            {"symbol": "EURUSD", "bid": 1.1015, "ask": 1.1017, "spread": 0.0002, "timestamp": datetime.now(UTC)}
        ),
        risk_manager=RiskManager(settings=build_settings()),
        trade_quality_model=FakeModelService(),
        telegram_notifier=FakeNotifier(),
        session_factory=session_factory,
    )

    stats = await manager.sync_once()
    assert stats["partial"] == 1

    async with session_factory() as session:
        stored = await TradeRepository(session).latest(limit=1)
        assert stored[0].status == "partial"
        assert stored[0].quantity == 0.5
        assert stored[0].stop_loss == 1.101
        assert stored[0].metadata_json["partial_tp_done"] is True
        assert stored[0].metadata_json["realized_pnl"] == 50.0

    await engine.dispose()
