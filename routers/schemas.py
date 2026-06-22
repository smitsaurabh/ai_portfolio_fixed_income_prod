"""Shared response schemas used across routers."""
from __future__ import annotations
from pydantic import BaseModel


class ProfileSummary(BaseModel):
    profile:          str
    label_english:    str
    label_hindi:      str
    max_drawdown_pct: float
    instrument_count: int


class InstrumentSummary(BaseModel):
    isin_prefix:       str
    name:              str
    category:          str
    indicative_yield:  float
    modified_duration: float
    credit_rating:     str
    min_investment:    float
    liquidity:         str
    nri_eligible:      bool


class PortfolioResponseEnvelope(BaseModel):
    """Thin envelope — actual data inside PortfolioResponse."""
    success:   bool = True
    request_id: str = ""


class ErrorResponse(BaseModel):
    error:   str
    message: str
    detail:  object = None
