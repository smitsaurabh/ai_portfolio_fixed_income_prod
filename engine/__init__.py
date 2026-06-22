"""
Portfolio Construction Engine
------------------------------
Applies base allocations → overlays → normalisation → metric computation.

Overlay pipeline (applied in order):
  1. RBI rate view  — shifts duration exposure
  2. Investment horizon — shifts maturity bucket exposure
  3. Tax bracket   — tilts Debt MF vs FD/NCD mix
  4. Investor type — filters NRI-ineligible instruments, adds FAR route
  5. ESG preference — tilts toward green / infra bonds
  6. Eligibility filter — removes retail/corp-only products for wrong segments
"""

from __future__ import annotations

import logging
from copy import deepcopy

from india_fixed_income.config import PROFILE_TEMPLATES
from india_fixed_income.config.universe import INSTRUMENT_MAP
from india_fixed_income.models import (
    AssetCategory,
    Holding,
    Instrument,
    InvestmentHorizon,
    InvestorType,
    MaturityBucket,
    PortfolioMetrics,
    PortfolioRequest,
    PortfolioResponse,
    RBIRateView,
    TaxBracket,
    TaxSummary,
)

logger = logging.getLogger(__name__)

# isin_prefix aliases (resolve shorthand used in config)
_ISIN_ALIASES: dict[str, str] = {
    "NBFC_HY_NCD": "INE999Z07",
}

_STANDARD_DISCLAIMERS = [
    "This portfolio is indicative only and does not constitute SEBI-registered investment advice.",
    "Yields are indicative mid-market rates as of the model's last calibration date and may differ from live markets.",
    "Past performance of any instrument category does not guarantee future returns.",
    "Debt mutual fund taxation changed materially post 1 April 2023; consult a CA for your specific tax position.",
    "NRI investors must comply with FEMA, RBI master directions and applicable DTAA provisions.",
    "Instrument-level liquidity may differ significantly in stressed market conditions.",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resolve_isin(prefix: str) -> Instrument | None:
    key = _ISIN_ALIASES.get(prefix, prefix)
    inst = INSTRUMENT_MAP.get(key)
    if inst is None:
        logger.warning("Instrument '%s' not found in universe; skipping.", key)
    return inst


def _normalise_weights(alloc: list[dict]) -> list[dict]:
    """Scale weights so they sum to exactly 100."""
    total = sum(a["weight_pct"] for a in alloc)
    if total == 0:
        return alloc
    scaled = [
        {**a, "weight_pct": round(a["weight_pct"] / total * 100, 4)}
        for a in alloc
    ]
    # Fix floating-point residual on largest weight
    residual = 100.0 - sum(a["weight_pct"] for a in scaled)
    if scaled:
        scaled[0]["weight_pct"] = round(scaled[0]["weight_pct"] + residual, 4)
    return scaled


# ---------------------------------------------------------------------------
# Overlay: RBI rate view
# ---------------------------------------------------------------------------

def _apply_rate_view(alloc: list[dict], rate_view: RBIRateView) -> list[dict]:
    """
    Rate hike  → cut long-duration positions, boost <1yr bucket.
    Rate cut   → cut short-duration, boost long-duration G-Sec / Dynamic MF.
    Pause      → no change.
    """
    if rate_view == RBIRateView.PAUSE:
        return alloc

    result = deepcopy(alloc)

    if rate_view == RBIRateView.HIKE:
        # Trim anything > 5yr duration, add to short bucket
        trim_pool = 0.0
        liquid_idx = None
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            if inst.modified_duration > 5.0 and a["weight_pct"] > 5:
                cut = min(a["weight_pct"] * 0.30, 8.0)
                result[i]["weight_pct"] -= cut
                trim_pool += cut
            if inst.maturity_bucket == MaturityBucket.UNDER_ONE:
                liquid_idx = i
        # Redistribute to shortest duration position
        if liquid_idx is not None and trim_pool > 0:
            result[liquid_idx]["weight_pct"] += trim_pool
        elif trim_pool > 0 and result:
            # Add a T-Bill position if none exists
            result.append({"isin_prefix": "IN0020240001", "weight_pct": trim_pool})

    elif rate_view == RBIRateView.CUT:
        # Trim <1yr positions, add to dynamic gilt / long G-Sec
        trim_pool = 0.0
        long_idx = None
        dynbond_idx = None
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            if inst.maturity_bucket == MaturityBucket.UNDER_ONE and a["weight_pct"] > 5:
                cut = min(a["weight_pct"] * 0.40, 10.0)
                result[i]["weight_pct"] -= cut
                trim_pool += cut
            if a["isin_prefix"] == "MF-DYNBOND":
                dynbond_idx = i
            if a["isin_prefix"] in ("IN0020230159", "IN0020110051"):
                long_idx = i
        target = dynbond_idx if dynbond_idx is not None else long_idx
        if target is not None and trim_pool > 0:
            result[target]["weight_pct"] += trim_pool
        elif trim_pool > 0:
            result.append({"isin_prefix": "MF-DYNBOND", "weight_pct": trim_pool})

    return result


# ---------------------------------------------------------------------------
# Overlay: Investment horizon
# ---------------------------------------------------------------------------

def _apply_horizon(alloc: list[dict], horizon: InvestmentHorizon) -> list[dict]:
    result = deepcopy(alloc)

    if horizon == InvestmentHorizon.SHORT:
        # Aggressively shorten; cap any >5yr instrument at 10%
        overflow = 0.0
        tbill_idx = None
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            if inst.modified_duration > 5.0 and a["weight_pct"] > 10:
                overflow += a["weight_pct"] - 10
                result[i]["weight_pct"] = 10
            if inst.maturity_bucket == MaturityBucket.UNDER_ONE:
                tbill_idx = i
        if tbill_idx is not None and overflow > 0:
            result[tbill_idx]["weight_pct"] += overflow
        elif overflow > 0:
            result.append({"isin_prefix": "IN0020240001", "weight_pct": overflow})

    elif horizon == InvestmentHorizon.VERY_LONG:
        # Shift toward longer maturities
        trim_pool = 0.0
        long_idx = None
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            if inst.maturity_bucket == MaturityBucket.UNDER_ONE and a["weight_pct"] > 5:
                cut = min(a["weight_pct"] * 0.50, 10.0)
                result[i]["weight_pct"] -= cut
                trim_pool += cut
            if inst.maturity_bucket == MaturityBucket.OVER_TEN:
                long_idx = i
        if long_idx is not None and trim_pool > 0:
            result[long_idx]["weight_pct"] += trim_pool
        elif trim_pool > 0:
            result.append({"isin_prefix": "IN0020110051", "weight_pct": trim_pool})  # 30yr G-Sec

    return result


# ---------------------------------------------------------------------------
# Overlay: Tax bracket
# ---------------------------------------------------------------------------

def _apply_tax_overlay(alloc: list[dict], tax: TaxBracket) -> list[dict]:
    result = deepcopy(alloc)

    if tax == TaxBracket.HIGH:
        # Boost Debt MF (indexation gone but still more flexible than FD),
        # Boost InvIT/REIT (partial exemption), trim FDs
        mf_boost = 0.0
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            if inst.category == AssetCategory.BANK_FD and a["weight_pct"] > 5:
                cut = min(a["weight_pct"] * 0.40, 6.0)
                result[i]["weight_pct"] -= cut
                mf_boost += cut
        # Find a Debt MF slot to boost
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst and inst.category == AssetCategory.DEBT_MF:
                result[i]["weight_pct"] += mf_boost
                break
        else:
            if mf_boost > 0:
                result.append({"isin_prefix": "MF-SHORTDUR", "weight_pct": mf_boost})

    elif tax == TaxBracket.LOW:
        # Prefer high-coupon instruments; small savings attractive
        for i, a in enumerate(result):
            inst = _resolve_isin(a["isin_prefix"])
            if inst and inst.category == AssetCategory.SMALL_SAVINGS:
                result[i]["weight_pct"] = min(result[i]["weight_pct"] * 1.20, 20.0)

    return result


# ---------------------------------------------------------------------------
# Overlay: Investor type
# ---------------------------------------------------------------------------

def _apply_investor_type(alloc: list[dict], investor_type: InvestorType) -> list[dict]:
    result = deepcopy(alloc)
    removed_weight = 0.0

    for i, a in enumerate(result):
        inst = _resolve_isin(a["isin_prefix"])
        if inst is None:
            continue
        should_remove = False

        if investor_type == InvestorType.NRI and not inst.nri_eligible:
            should_remove = True
        elif investor_type == InvestorType.CORPORATE and not inst.corporate_eligible:
            should_remove = True
        elif investor_type == InvestorType.RETAIL and not inst.retail_eligible:
            should_remove = True

        if should_remove:
            removed_weight += a["weight_pct"]
            result[i]["weight_pct"] = 0.0

    # Filter out zeroed slots
    result = [a for a in result if a["weight_pct"] > 0]

    # Redistribute removed weight to eligible alternatives
    if removed_weight > 0 and result:
        if investor_type == InvestorType.NRI:
            # NRIs prefer G-Sec FAR / SDL; add 10y G-Sec if not present
            far_present = any(a["isin_prefix"] == "IN0020230159" for a in result)
            if not far_present:
                result.append({"isin_prefix": "IN0020230159", "weight_pct": removed_weight})
            else:
                for a in result:
                    if a["isin_prefix"] == "IN0020230159":
                        a["weight_pct"] += removed_weight
                        break
        else:
            # Distribute proportionally across remaining instruments
            existing_total = sum(a["weight_pct"] for a in result)
            for a in result:
                a["weight_pct"] += removed_weight * (a["weight_pct"] / existing_total)

    return result


# ---------------------------------------------------------------------------
# Overlay: ESG / green preference
# ---------------------------------------------------------------------------

_GREEN_INSTRUMENTS = {"INE756I23", "INE821I23", "INE040R23"}  # InvITs + REIT

def _apply_esg_overlay(alloc: list[dict], esg: bool) -> list[dict]:
    if not esg:
        return alloc
    result = deepcopy(alloc)
    boost_pool = 0.0

    for i, a in enumerate(result):
        inst = _resolve_isin(a["isin_prefix"])
        if inst and inst.category == AssetCategory.BANK_FD and a["weight_pct"] > 5:
            cut = min(a["weight_pct"] * 0.25, 5.0)
            result[i]["weight_pct"] -= cut
            boost_pool += cut

    infra_present = [i for i, a in enumerate(result) if a["isin_prefix"] in _GREEN_INSTRUMENTS]
    if infra_present and boost_pool > 0:
        # Spread boost across green positions
        per_pos = boost_pool / len(infra_present)
        for i in infra_present:
            result[i]["weight_pct"] += per_pos
    elif boost_pool > 0:
        result.append({"isin_prefix": "INE756I23", "weight_pct": boost_pool})

    return result


# ---------------------------------------------------------------------------
# Eligibility filter (remove products the investor cannot access)
# ---------------------------------------------------------------------------

def _filter_eligibility(alloc: list[dict], req: PortfolioRequest) -> list[dict]:
    """
    Hard filter: remove any instrument whose min_investment > portfolio_share,
    or that is flagged ineligible for the investor type.
    """
    result = []
    removed = 0.0
    for a in alloc:
        if a["weight_pct"] <= 0:
            continue
        inst = _resolve_isin(a["isin_prefix"])
        if inst is None:
            continue
        share = req.investment_amount_inr * a["weight_pct"] / 100
        if share < inst.min_investment:
            logger.info(
                "Dropping '%s': share ₹%.0f < min ₹%.0f",
                inst.name, share, inst.min_investment
            )
            removed += a["weight_pct"]
            continue
        result.append(a)

    # Redistribute removed weight proportionally
    if removed > 0 and result:
        total = sum(a["weight_pct"] for a in result)
        for a in result:
            a["weight_pct"] += removed * (a["weight_pct"] / total)

    return result


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def _compute_metrics(holdings: list[Holding], req: PortfolioRequest, max_drawdown: float) -> PortfolioMetrics:
    total = req.investment_amount_inr
    wy = sum(h.yield_contribution for h in holdings)
    wd = sum(h.duration_contribution for h in holdings)
    ai = total * wy / 100

    # Maturity bucket distribution
    bucket_labels = {
        MaturityBucket.UNDER_ONE: "<1 year",
        MaturityBucket.ONE_TO_FIVE: "1-5 years",
        MaturityBucket.FIVE_TO_TEN: "5-10 years",
        MaturityBucket.OVER_TEN: "10+ / perpetual",
    }
    bucket_dist: dict[str, float] = {v: 0.0 for v in bucket_labels.values()}
    for h in holdings:
        label = bucket_labels[h.instrument.maturity_bucket]
        bucket_dist[label] = round(bucket_dist[label] + h.weight_pct, 2)

    # Category distribution
    cat_dist: dict[str, float] = {}
    for h in holdings:
        cat = h.instrument.category.value
        cat_dist[cat] = round(cat_dist.get(cat, 0.0) + h.weight_pct, 2)

    return PortfolioMetrics(
        total_value_inr=total,
        weighted_yield_pct=round(wy, 3),
        annual_income_inr=round(ai, 2),
        weighted_duration_years=round(wd, 2),
        estimated_max_drawdown_pct=max_drawdown,
        number_of_instruments=len(holdings),
        yield_to_worst_pct=round(wy * 0.92, 3),  # conservative YTW proxy
        modified_duration_years=round(wd, 2),
        maturity_bucket_distribution=bucket_dist,
        category_distribution=cat_dist,
    )


# ---------------------------------------------------------------------------
# Tax summary
# ---------------------------------------------------------------------------

def _build_tax_summary(holdings: list[Holding], total_inr: float) -> list[TaxSummary]:
    rows = []
    for h in holdings:
        inst = h.instrument
        income = total_inr * h.weight_pct / 100 * inst.indicative_yield / 100
        rows.append(TaxSummary(
            instrument_name=inst.name,
            category=inst.category.value,
            estimated_annual_income_inr=round(income, 2),
            tax_treatment=inst.tax_treatment.value,
            notes=inst.notes[:120] if inst.notes else "",
        ))
    return rows


# ---------------------------------------------------------------------------
# Warnings generator
# ---------------------------------------------------------------------------

def _generate_warnings(holdings: list[Holding], req: PortfolioRequest) -> list[str]:
    warnings: list[str] = []

    # Concentration check — single instrument > 30%
    for h in holdings:
        if h.weight_pct > 30:
            warnings.append(
                f"High concentration: {h.instrument.name} at {h.weight_pct:.1f}%. "
                "Consider diversifying to reduce single-name risk."
            )

    # Credit risk warning for aggressive profiles
    hyi = [h for h in holdings if "HY" in h.instrument.name or "AT1" in h.instrument.name
           or "MLD" in h.instrument.name or h.instrument.credit_rating in ("ICRA A", "ICRA A-")]
    hy_wt = sum(h.weight_pct for h in hyi)
    if hy_wt > 40:
        warnings.append(
            f"{hy_wt:.0f}% in high-yield / subordinated / structured instruments. "
            "Significant credit and liquidity risk; suitable only for sophisticated investors."
        )

    # Duration warning vs rate view
    long_dur = [h for h in holdings if h.instrument.modified_duration > 7]
    if req.rbi_rate_view == RBIRateView.HIKE and sum(h.weight_pct for h in long_dur) > 20:
        warnings.append(
            "RBI rate hike view selected but >20% in long-duration instruments. "
            "Rising rates will cause mark-to-market losses on these positions."
        )

    # NRI + small savings
    if req.investor_type == InvestorType.NRI:
        warnings.append(
            "NRI investors: PPF, NSC, SCSS, Post Office schemes are not available. "
            "Repatriation of proceeds from G-Sec / NCDs requires RBI compliance."
        )

    # Liquidity check for short horizon
    illiquid = [h for h in holdings if h.instrument.liquidity in ("Low", "Very Low")]
    illiq_wt = sum(h.weight_pct for h in illiquid)
    if req.horizon == InvestmentHorizon.SHORT and illiq_wt > 30:
        warnings.append(
            f"{illiq_wt:.0f}% allocated to illiquid instruments, but short horizon selected. "
            "Premature redemption may incur penalties or market impact costs."
        )

    return warnings


# ---------------------------------------------------------------------------
# Main engine entry point
# ---------------------------------------------------------------------------

class PortfolioEngine:
    """
    Orchestrates the full portfolio construction pipeline.

    Usage:
        engine = PortfolioEngine()
        response = engine.build(request)
    """

    def build(self, req: PortfolioRequest) -> PortfolioResponse:
        logger.info("Building portfolio: profile=%s amount=%.0f", req.risk_profile, req.investment_amount_inr)

        template = PROFILE_TEMPLATES[req.risk_profile]
        alloc = deepcopy(template.base_allocations)

        # ----- Overlay pipeline -----
        alloc = _apply_rate_view(alloc, req.rbi_rate_view)
        alloc = _apply_horizon(alloc, req.horizon)
        alloc = _apply_tax_overlay(alloc, req.tax_bracket)
        alloc = _apply_investor_type(alloc, req.investor_type)
        alloc = _apply_esg_overlay(alloc, req.esg_preference)
        alloc = _filter_eligibility(alloc, req)

        # ----- Normalise to 100% -----
        alloc = _normalise_weights(alloc)

        # ----- Resolve instruments → Holdings -----
        holdings: list[Holding] = []
        for a in alloc:
            inst = _resolve_isin(a["isin_prefix"])
            if inst is None:
                continue
            w = a["weight_pct"]
            amount = req.investment_amount_inr * w / 100
            income = amount * inst.indicative_yield / 100
            holdings.append(Holding(
                instrument=inst,
                weight_pct=round(w, 2),
                amount_inr=round(amount, 2),
                estimated_annual_income_inr=round(income, 2),
            ))

        # Sort by weight descending for readability
        holdings.sort(key=lambda h: h.weight_pct, reverse=True)

        metrics = _compute_metrics(holdings, req, template.max_drawdown_pct)
        tax_summary = _build_tax_summary(holdings, req.investment_amount_inr)
        warnings = _generate_warnings(holdings, req)

        return PortfolioResponse(
            request=req,
            profile_label=template.label_english,
            profile_label_hindi=template.label_hindi,
            holdings=holdings,
            metrics=metrics,
            tax_summary=tax_summary,
            warnings=warnings,
            disclaimers=_STANDARD_DISCLAIMERS,
        )
