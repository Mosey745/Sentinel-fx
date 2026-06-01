from pydantic import BaseModel


class SystemSummaryResponse(BaseModel):
    bot_status: str
    connection: dict
    account: dict
    risk: dict
    open_trades: list[str]
    latest_signals: list[dict]
    latest_predictions: list[dict]

