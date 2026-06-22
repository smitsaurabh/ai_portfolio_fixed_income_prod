"""Domain models for the India fixed income portfolio engine."""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class RiskProfile(str, Enum):
    CONSERVATIVE = "conservative"   # Rakshak
    MODERATE = "moderate"           # Santulit
    BALANCED = "balanced"           # Vikassheel
    GROWTH = "growth"               # Labhdayak
    AGGRESSIVE = "aggressive"       # Utsahi


class InvestmentHorizon(str, Enum):
    SHORT = "short"       # 1-3 years
    MEDIUM = "medium"     # 3-7 years
    LONG = "long"         # 7-15 years
    VERY_LONG = "very_long"  # 15+ years


class RBIRateView(str, Enum):
    HIKE = "hike"
    PAUSE = "pause"
    CUT = "cut"


class TaxBracket(str, Enum):
    HIGH = "high"    # 30%+
    MEDIUM = "medium"  # 20-30%
    LOW = "low"      # exempt / low bracket


class InvestorType(str, Enum):
    RETAIL = "retail"
    HNI = "hni"
    CORPORATE = "corporate"
    NRI = "nri"


class AssetCategory(str, Enum):
    GSEC = "G-Sec"
    TBILL = "T-Bill"
    SDL = "SDL"
    PSU_BOND = "PSU Bond"
    NCD = "NCD / Corp Bond"
    DEBT_MF = "Debt Mutual Fund"
    BANK_FD = "Bank FD / CD"
    SMALL_SAVINGS = "Small Savings"
    SGB = "Sovereign Gold Bond"
    INVIT_REIT = "InvIT / REIT"
    SUBORDINATED = "Subordinated / AT1"
    STRUCTURED = "Structured / MLD"


class MaturityBucket(int, Enum):
    UNDER_ONE = 0    # < 1 year
    ONE_TO_FIVE = 1  # 1-5 years
    FIVE_TO_TEN = 2  # 5-10 years
    OVER_TEN = 3     # 10+ years / perpetual


class TaxTreatment(str, Enum):
    SLAB_RATE = "Taxable at slab rate"
    LTCG_10 = "LTCG @ 10% (listed, >1yr)"
    LTCG_20_INDEXED = "LTCG @ 20% with indexation"
    STCG_SLAB = "STCG at slab rate (<1yr)"
    DEBT_MF_SLAB = "Taxable at slab (Debt MF, post Apr 2023)"
    SGB_EXEMPT = "Capital gain exempt on RBI maturity; coupon taxable"
    INVIT_PARTIAL = "Partially exempt (return of capital)"
    DTAA = "DTAA relief applicable (NRI)"
    MLD_SPECIAL = "STCG 30% or LTCG 10% (MLD)"


# ---------------------------------------------------------------------------
# Instrument definition
# ---------------------------------------------------------------------------

class Instrument(BaseModel):
    """A single fixed income instrument in the universe."""

    isin_prefix: str = Field(description="ISIN prefix or instrument code")
    name: str
    category: AssetCategory
    indicative_yield: float = Field(ge=0, le=30, description="Annualised yield in %")
    modified_duration: float = Field(ge=0, le=30, description="In years; 0 for perpetual")
    maturity_bucket: MaturityBucket
    credit_rating: str = Field(default="SOV", description="CRISIL / ICRA rating")
    tax_treatment: TaxTreatment
    min_investment: float = Field(default=1000, ge=0, description="Minimum investment in INR")
    liquidity: str = Field(default="High", description="High / Medium / Low")
    nri_eligible: bool = Field(default=True)
    retail_eligible: bool = Field(default=True)
    corporate_eligible: bool = Field(default=True)
    notes: str = Field(default="")

    @model_validator(mode="after")
    def validate_duration_vs_bucket(self) -> "Instrument":
        dur = self.modified_duration
        bucket = self.maturity_bucket
        if bucket == MaturityBucket.UNDER_ONE and dur > 1.5:
            raise ValueError(f"Duration {dur}y inconsistent with <1yr bucket for {self.name}")
        return self


# ---------------------------------------------------------------------------
# Portfolio holding (instrument + allocation)
# ---------------------------------------------------------------------------

class Holding(BaseModel):
    instrument: Instrument
    weight_pct: Annotated[float, Field(ge=0, le=100)]
    amount_inr: float = Field(ge=0)
    estimated_annual_income_inr: float = Field(ge=0)

    @property
    def yield_contribution(self) -> float:
        return self.weight_pct * self.instrument.indicative_yield / 100

    @property
    def duration_contribution(self) -> float:
        return self.weight_pct * self.instrument.modified_duration / 100


# ---------------------------------------------------------------------------
# Portfolio request / response
# ---------------------------------------------------------------------------

class PortfolioRequest(BaseModel):
    risk_profile: RiskProfile
    investment_amount_inr: float = Field(ge=10_000, le=1_000_000_000)
    horizon: InvestmentHorizon = InvestmentHorizon.MEDIUM
    rbi_rate_view: RBIRateView = RBIRateView.PAUSE
    tax_bracket: TaxBracket = TaxBracket.MEDIUM
    investor_type: InvestorType = InvestorType.RETAIL
    esg_preference: bool = False
    include_ai_analysis: bool = False


class PortfolioMetrics(BaseModel):
    total_value_inr: float
    weighted_yield_pct: float
    annual_income_inr: float
    weighted_duration_years: float
    estimated_max_drawdown_pct: float
    number_of_instruments: int
    yield_to_worst_pct: float
    modified_duration_years: float
    maturity_bucket_distribution: dict[str, float]
    category_distribution: dict[str, float]


class TaxSummary(BaseModel):
    instrument_name: str
    category: str
    estimated_annual_income_inr: float
    tax_treatment: str
    notes: str = ""


class PortfolioResponse(BaseModel):
    request: PortfolioRequest
    profile_label: str
    profile_label_hindi: str
    holdings: list[Holding]
    metrics: PortfolioMetrics
    tax_summary: list[TaxSummary]
    ai_analysis: str | None = None
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
