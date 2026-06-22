"""Base allocation templates and profile metadata."""

from __future__ import annotations

from dataclasses import dataclass, field

from india_fixed_income.models import RiskProfile


@dataclass
class ProfileMeta:
    label_english: str
    label_hindi: str
    max_drawdown_pct: float
    base_allocations: list[dict]  # [{isin_prefix, weight_pct}]


# Weights must sum to 100 for each profile.
# isin_prefix values must match keys in config.universe.INSTRUMENT_MAP

PROFILE_TEMPLATES: dict[RiskProfile, ProfileMeta] = {

    RiskProfile.CONSERVATIVE: ProfileMeta(
        label_english="Conservative",
        label_hindi="Rakshak (रक्षक)",
        max_drawdown_pct=2.5,
        base_allocations=[
            {"isin_prefix": "IN0020240001",  "weight_pct": 20},  # T-Bill 364d
            {"isin_prefix": "IN0020220001",  "weight_pct": 10},  # T-Bill 91d
            {"isin_prefix": "IN0020220100",  "weight_pct": 20},  # G-Sec 2y
            {"isin_prefix": "IN2420240001",  "weight_pct": 15},  # SDL 3y
            {"isin_prefix": "MF-LIQUID",     "weight_pct": 10},  # Liquid MF
            {"isin_prefix": "FD-BANK-1Y",    "weight_pct": 10},  # Bank FD 1y
            {"isin_prefix": "SS-NSC",        "weight_pct":  5},  # NSC
            {"isin_prefix": "SS-MIS",        "weight_pct":  5},  # PO MIS
            {"isin_prefix": "INE261F08",     "weight_pct":  5},  # NABARD
        ],
    ),

    RiskProfile.MODERATE: ProfileMeta(
        label_english="Moderate",
        label_hindi="Santulit (संतुलित)",
        max_drawdown_pct=5.5,
        base_allocations=[
            {"isin_prefix": "IN0020190100",  "weight_pct": 15},  # G-Sec 5y
            {"isin_prefix": "IN2420220001",  "weight_pct": 10},  # SDL 5y
            {"isin_prefix": "INE906B07",     "weight_pct": 15},  # NHAI
            {"isin_prefix": "INE020B07",     "weight_pct": 10},  # REC
            {"isin_prefix": "MF-SHORTDUR",   "weight_pct": 15},  # Short Dur MF
            {"isin_prefix": "FD-CORP-AAA",   "weight_pct": 10},  # Corp FD
            {"isin_prefix": "SS-FRSB",       "weight_pct": 10},  # RBI FRSB
            {"isin_prefix": "IN0020230SGB",  "weight_pct":  5},  # SGB
            {"isin_prefix": "IN0020240001",  "weight_pct":  5},  # T-Bill 364d
            {"isin_prefix": "INE001A07",     "weight_pct":  5},  # HDFC NCD AAA
        ],
    ),

    RiskProfile.BALANCED: ProfileMeta(
        label_english="Balanced Growth",
        label_hindi="Vikassheel (विकासशील)",
        max_drawdown_pct=9.0,
        base_allocations=[
            {"isin_prefix": "IN0020230159",  "weight_pct": 10},  # G-Sec 10y
            {"isin_prefix": "IN2420190001",  "weight_pct": 10},  # SDL 10y
            {"isin_prefix": "INE001A07",     "weight_pct": 15},  # HDFC NCD AAA
            {"isin_prefix": "INE306N07",     "weight_pct": 10},  # Tata Cap NCD AA+
            {"isin_prefix": "INE523H07",     "weight_pct": 10},  # L&T Fin NCD AA
            {"isin_prefix": "MF-DYNBOND",    "weight_pct": 15},  # Dynamic Bond MF
            {"isin_prefix": "INE756I23",     "weight_pct": 10},  # Powergrid InvIT
            {"isin_prefix": "IN0020230SGB",  "weight_pct": 10},  # SGB
            {"isin_prefix": "SS-SCSS",       "weight_pct":  5},  # SCSS
            {"isin_prefix": "INE040R23",     "weight_pct":  5},  # Embassy REIT
        ],
    ),

    RiskProfile.GROWTH: ProfileMeta(
        label_english="Growth",
        label_hindi="Labhdayak (लाभदायक)",
        max_drawdown_pct=14.0,
        base_allocations=[
            {"isin_prefix": "INE523H07",     "weight_pct": 15},  # L&T Fin NCD AA
            {"isin_prefix": "INE414G07",     "weight_pct": 15},  # Muthoot NCD AA
            {"isin_prefix": "NBFC_HY_NCD",   "weight_pct": 15},  # NBFC HY NCD — alias
            {"isin_prefix": "MF-CREDITRISK", "weight_pct": 15},  # Credit Risk MF
            {"isin_prefix": "INE756I23",     "weight_pct": 15},  # Powergrid InvIT
            {"isin_prefix": "INE821I23",     "weight_pct": 10},  # IRB InvIT
            {"isin_prefix": "INE062A08",     "weight_pct": 10},  # SBI AT1
            {"isin_prefix": "IN2420240001",  "weight_pct":  5},  # SDL 3y (buffer)
        ],
    ),

    RiskProfile.AGGRESSIVE: ProfileMeta(
        label_english="Aggressive",
        label_hindi="Utsahi (उत्साही)",
        max_drawdown_pct=22.0,
        base_allocations=[
            {"isin_prefix": "INE999Z07",     "weight_pct": 25},  # NBFC HY NCD
            {"isin_prefix": "MLD-NPP",       "weight_pct": 15},  # MLD Non-PP
            {"isin_prefix": "MF-CREDITRISK", "weight_pct": 15},  # Credit Risk MF
            {"isin_prefix": "INE062A08",     "weight_pct": 15},  # SBI AT1
            {"isin_prefix": "INE999B08",     "weight_pct": 10},  # Bank Tier 2
            {"isin_prefix": "INE821I23",     "weight_pct": 10},  # IRB InvIT
            {"isin_prefix": "IN0020240001",  "weight_pct": 10},  # T-Bill (liquidity)
        ],
    ),
}
