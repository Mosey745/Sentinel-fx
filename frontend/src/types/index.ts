export type Trade = {
  id: string;
  symbol: string;
  timeframe: string;
  side: string;
  status: string;
  mode: string;
  quantity: number;
  entry_price: number;
  exit_price?: number | null;
  stop_loss: number;
  take_profit: number;
  trailing_stop?: number | null;
  partial_take_profit?: number | null;
  pnl?: number | null;
  ai_confidence?: number | null;
  notes?: string | null;
  opened_at: string;
  closed_at?: string | null;
};

export type Signal = {
  id: string;
  symbol: string;
  timeframe: string;
  signal_type: string;
  confidence: number;
  timestamp: string;
};

export type Prediction = {
  id: string;
  label: string;
  probability: number;
  confidence: number;
  predicted_at: string;
};

export type SummaryResponse = {
  bot_status: string;
  connection: {
    mt5_connected: boolean;
    paper_trading: boolean;
  };
  account: {
    balance: number;
    equity: number;
    profit: number;
  };
  risk: {
    daily_pnl: number;
    consecutive_losses: number;
    shutdown_triggered: boolean;
  };
  open_trades: string[];
  latest_signals: Signal[];
  latest_predictions: Prediction[];
};

export type Tick = {
  symbol: string;
  bid: number;
  ask: number;
  spread: number;
  timestamp: string;
};

export type Opportunity = {
  symbol: string;
  timeframe: string;
  signal: string;
  rank_score: number;
  confidence: number;
  ai_probability: number;
  ai_label: string;
  spread?: number | null;
  entry_price: number;
  stop_loss: number;
  take_profit: number;
  trend: string;
  pattern?: string | null;
};

export type BrokerPosition = {
  ticket: number;
  symbol: string;
  type: number;
  volume: number;
  price_open: number;
  price_current: number;
  sl: number;
  tp: number;
  profit: number;
  swap: number;
  comment: string;
  time: string;
};

export type TradeSyncResponse = {
  synced: number;
  updated: number;
  closed: number;
  partial: number;
};
