"""Pydantic request/response models shared across routers."""
from typing import Optional, List, Literal
from pydantic import BaseModel, EmailStr, Field


# ── Auth ──────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    country: Literal["CA", "US"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ── Investment profile ───────────────────────────────────────────────────
class ProfileUpsert(BaseModel):
    experience_level: Optional[Literal["beginner", "intermediate", "advanced"]] = None
    risk_tolerance: Optional[Literal["conservative", "balanced", "growth", "aggressive"]] = None
    investment_goal: Optional[Literal["long_term_growth", "dividend", "safe_wealth", "aggressive", "learning"]] = None
    time_horizon: Optional[Literal["under_1yr", "1_3yr", "3_5yr", "5_plus_yr"]] = None
    monthly_contribution: Optional[int] = None
    preferred_assets: Optional[List[Literal["stocks", "etfs", "both"]]] = None
    restricted_industries: Optional[List[str]] = None
    loss_scenario_answer: Optional[Literal["A", "B", "C", "D"]] = None
    onboarding_step: Optional[int] = None


# ── Accounts / Holdings ───────────────────────────────────────────────────
class AccountCreate(BaseModel):
    source: Literal["manual", "ibkr", "questrade", "wealthsimple", "robinhood", "schwab", "fidelity"]
    label: str


class HoldingCreate(BaseModel):
    account_id: str
    ticker: str
    quantity: float = Field(gt=0)
    avg_price: float = Field(gt=0)


class HoldingUpdate(BaseModel):
    quantity: Optional[float] = Field(default=None, gt=0)
    avg_price: Optional[float] = Field(default=None, gt=0)


# ── Watchlist ─────────────────────────────────────────────────────────────
class WatchlistCreate(BaseModel):
    ticker: str
    note: Optional[str] = None


# ── AI ────────────────────────────────────────────────────────────────────
class AnalyzeStockRequest(BaseModel):
    ticker: str


class InsightStatusUpdate(BaseModel):
    status: Literal["saved", "dismissed", "simulated"]


# ── Paper trading ─────────────────────────────────────────────────────────
class PaperTradeRequest(BaseModel):
    ticker: str
    action: Literal["buy", "sell"]
    quantity: int = Field(gt=0)
    trade_reason: Optional[str] = None


# ── Simulation ────────────────────────────────────────────────────────────
class SimulateRequest(BaseModel):
    ticker: str
    amount_cad: float = Field(gt=0)


# ── Journal ───────────────────────────────────────────────────────────────
class JournalEntryCreate(BaseModel):
    ticker: str
    action: Literal["buy", "sell", "watch"]
    reasons: List[str]
    notes: Optional[str] = None
    entry_price: Optional[float] = None
