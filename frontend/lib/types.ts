export interface StockQuote {
  ticker: string;
  price: number;
  change_pct: number;
  market_cap: number | null;
  volume: number | null;
}

export interface StockFundamentals {
  ticker: string;
  name: string;
  pe_ratio: number | null;
  forward_pe: number | null;
  revenue_growth: number | null;
  earnings_growth: number | null;
  profit_margin: number | null;
  roe: number | null;
  dividend_yield: number | null;
  debt_to_equity: number | null;
  beta: number | null;
  short_ratio: number | null;
  analyst_target: number | null;
  recommendation_mean: number | null;
  num_analysts: number | null;
  fifty_two_week_high: number | null;
  fifty_two_week_low: number | null;
  sector: string | null;
  country: string | null;
}

export interface Holding {
  id: string;
  account_id: string;
  ticker: string;
  quantity: number;
  avg_price: number;
  current_price?: number;
  market_value?: number;
}

export interface Account {
  id: string;
  source: "manual" | "ibkr" | "questrade" | "wealthsimple" | "robinhood" | "schwab" | "fidelity";
  label: string;
  sync_enabled: boolean;
}

export interface PortfolioAllocationItem {
  sector: string;
  value: number;
  pct: number;
}

export interface PortfolioRisk {
  risk_score: number;
  risk_flags: string[];
  diversification_score: number;
  concentration_warnings: string[];
  allocation: PortfolioAllocationItem[];
}

export interface AiInsight {
  id: string;
  kind: string;
  ticker: string | null;
  confidence: "high" | "medium" | "low";
  content: Record<string, unknown>;
  status: string;
  created_at: string;
}

export interface StockThesis {
  ticker: string;
  bull_case: string[];
  bear_case: string[];
  fair_value_estimate_low: number;
  fair_value_estimate_high: number;
  confidence: number;
  confidence_bucket: "high" | "medium" | "low";
  stance: "bullish_case" | "bearish_case" | "mixed";
  disclaimer: string;
}

export interface TrackedInvestor {
  id: string;
  name: string;
  entity_name: string;
  cik: string;
}

export interface PaperPosition {
  id: string;
  ticker: string;
  quantity_held: number;
  avg_cost: number;
  current_price: number;
  market_value: number;
  unrealized_gain_pct: number;
}

export interface PaperPortfolio {
  virtual_cash_cad: number;
  total_value: number;
  total_return_pct: number;
  positions: PaperPosition[];
  best_performer: PaperPosition | null;
  worst_performer: PaperPosition | null;
}

export interface JournalEntry {
  id: string;
  ticker: string;
  action: "buy" | "sell" | "watch";
  reasons: string[];
  notes: string | null;
  entry_price: number | null;
  created_at: string;
  last_reviewed_at: string | null;
  last_review_verdict: string | null;
}
