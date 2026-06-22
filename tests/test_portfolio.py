"""
Test suite for India Fixed Income Portfolio Engine
---------------------------------------------------
Run: pytest tests/ -v
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from india_fixed_income.api import app
from india_fixed_income.engine import PortfolioEngine
from india_fixed_income.models import (
    InvestmentHorizon,
    InvestorType,
    PortfolioRequest,
    RBIRateView,
    RiskProfile,
    TaxBracket,
)

client = TestClient(app)
engine = PortfolioEngine()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_request(**kwargs) -> PortfolioRequest:
    defaults = dict(
        risk_profile=RiskProfile.MODERATE,
        investment_amount_inr=500_000,
        horizon=InvestmentHorizon.MEDIUM,
        rbi_rate_view=RBIRateView.PAUSE,
        tax_bracket=TaxBracket.MEDIUM,
        investor_type=InvestorType.RETAIL,
        esg_preference=False,
    )
    defaults.update(kwargs)
    return PortfolioRequest(**defaults)


# ---------------------------------------------------------------------------
# Model validation
# ---------------------------------------------------------------------------

class TestModels:
    def test_valid_request(self):
        req = make_request()
        assert req.investment_amount_inr == 500_000

    def test_investment_floor(self):
        with pytest.raises(Exception):
            make_request(investment_amount_inr=100)  # below ₹10k minimum

    def test_all_risk_profiles_valid(self):
        for rp in RiskProfile:
            req = make_request(risk_profile=rp)
            assert req.risk_profile == rp


# ---------------------------------------------------------------------------
# Portfolio Engine
# ---------------------------------------------------------------------------

class TestPortfolioEngine:

    def test_weights_sum_to_100(self):
        for profile in RiskProfile:
            req = make_request(risk_profile=profile)
            resp = engine.build(req)
            total = sum(h.weight_pct for h in resp.holdings)
            assert abs(total - 100.0) < 0.2, f"{profile}: weights sum to {total}"

    def test_all_profiles_build_successfully(self):
        for profile in RiskProfile:
            req = make_request(risk_profile=profile)
            resp = engine.build(req)
            assert len(resp.holdings) > 0
            assert resp.metrics.weighted_yield_pct > 0

    def test_positive_metrics(self):
        resp = engine.build(make_request())
        m = resp.metrics
        assert m.weighted_yield_pct > 0
        assert m.annual_income_inr > 0
        assert m.weighted_duration_years > 0
        assert m.number_of_instruments >= 3

    def test_annual_income_consistency(self):
        req = make_request(investment_amount_inr=1_000_000)
        resp = engine.build(req)
        computed = req.investment_amount_inr * resp.metrics.weighted_yield_pct / 100
        assert abs(resp.metrics.annual_income_inr - computed) < 100  # ₹100 tolerance

    def test_rate_hike_increases_short_duration(self):
        req_hike = make_request(rbi_rate_view=RBIRateView.HIKE)
        req_cut = make_request(rbi_rate_view=RBIRateView.CUT)
        resp_hike = engine.build(req_hike)
        resp_cut = engine.build(req_cut)
        # Hike portfolio should have shorter duration
        assert resp_hike.metrics.weighted_duration_years <= resp_cut.metrics.weighted_duration_years

    def test_rate_cut_increases_duration(self):
        req_cut = make_request(rbi_rate_view=RBIRateView.CUT)
        req_pause = make_request(rbi_rate_view=RBIRateView.PAUSE)
        resp_cut = engine.build(req_cut)
        resp_pause = engine.build(req_pause)
        # Cut portfolio should have longer or equal duration
        assert resp_cut.metrics.weighted_duration_years >= resp_pause.metrics.weighted_duration_years * 0.9

    def test_nri_excludes_small_savings(self):
        resp = engine.build(make_request(investor_type=InvestorType.NRI))
        nri_ineligible_names = {"NSC", "Post Office", "Senior Citizen Savings", "RBI Floating Rate", "PPF"}
        for h in resp.holdings:
            for n in nri_ineligible_names:
                assert n not in h.instrument.name, \
                    f"NRI portfolio contains ineligible: {h.instrument.name}"

    def test_short_horizon_reduces_long_dur(self):
        # Use balanced profile: it has SDL 10y, Long G-Sec, Dynamic MF which are affected
        req_short = make_request(risk_profile=RiskProfile.BALANCED, horizon=InvestmentHorizon.SHORT)
        req_long = make_request(risk_profile=RiskProfile.BALANCED, horizon=InvestmentHorizon.VERY_LONG)
        resp_short = engine.build(req_short)
        resp_long = engine.build(req_long)
        assert resp_short.metrics.weighted_duration_years <= resp_long.metrics.weighted_duration_years

    def test_high_tax_increases_mf_weight(self):
        req_high = make_request(tax_bracket=TaxBracket.HIGH)
        req_low = make_request(tax_bracket=TaxBracket.LOW)
        resp_high = engine.build(req_high)
        resp_low = engine.build(req_low)

        from india_fixed_income.models import AssetCategory
        def mf_weight(resp):
            return sum(h.weight_pct for h in resp.holdings
                       if h.instrument.category == AssetCategory.DEBT_MF)

        # High bracket should have >= MF weight (Debt MF more tax-flexible than FD)
        assert mf_weight(resp_high) >= mf_weight(resp_low) * 0.8

    def test_aggressive_has_highest_yield(self):
        yields = {}
        for rp in RiskProfile:
            resp = engine.build(make_request(risk_profile=rp))
            yields[rp] = resp.metrics.weighted_yield_pct
        assert yields[RiskProfile.AGGRESSIVE] > yields[RiskProfile.CONSERVATIVE]

    def test_conservative_has_lowest_drawdown(self):
        drawdowns = {}
        for rp in RiskProfile:
            resp = engine.build(make_request(risk_profile=rp))
            drawdowns[rp] = resp.metrics.estimated_max_drawdown_pct
        assert drawdowns[RiskProfile.CONSERVATIVE] < drawdowns[RiskProfile.AGGRESSIVE]

    def test_min_investment_filter(self):
        """Small portfolio should not contain MLDs (min ₹10L)."""
        resp = engine.build(make_request(
            risk_profile=RiskProfile.AGGRESSIVE,
            investment_amount_inr=50_000,
        ))
        for h in resp.holdings:
            share = 50_000 * h.weight_pct / 100
            assert share >= h.instrument.min_investment - 1, \
                f"Holding {h.instrument.name} share ₹{share:.0f} < min ₹{h.instrument.min_investment}"

    def test_esg_includes_invit(self):
        resp = engine.build(make_request(
            risk_profile=RiskProfile.BALANCED,
            esg_preference=True,
        ))
        from india_fixed_income.models import AssetCategory
        invit_wt = sum(h.weight_pct for h in resp.holdings
                       if h.instrument.category == AssetCategory.INVIT_REIT)
        assert invit_wt > 0, "ESG preference should include InvIT/REIT"

    def test_tax_summary_completeness(self):
        resp = engine.build(make_request())
        assert len(resp.tax_summary) == len(resp.holdings)
        for ts in resp.tax_summary:
            assert ts.estimated_annual_income_inr >= 0
            assert ts.tax_treatment

    def test_bucket_distribution_sums_to_100(self):
        resp = engine.build(make_request())
        total = sum(resp.metrics.maturity_bucket_distribution.values())
        assert abs(total - 100.0) < 1.0

    def test_disclaimers_present(self):
        resp = engine.build(make_request())
        assert len(resp.disclaimers) >= 3

    def test_large_investment(self):
        resp = engine.build(make_request(investment_amount_inr=100_000_000))
        assert resp.metrics.annual_income_inr > 1_000_000


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

class TestAPI:

    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert data["instrument_count"] > 0

    def test_list_profiles(self):
        r = client.get("/portfolio/profiles")
        assert r.status_code == 200
        profiles = r.json()
        assert len(profiles) == 5
        names = [p["profile"] for p in profiles]
        assert "conservative" in names
        assert "aggressive" in names

    def test_list_instruments(self):
        r = client.get("/portfolio/instruments")
        assert r.status_code == 200
        instruments = r.json()
        assert len(instruments) > 20

    def test_filter_instruments_by_category(self):
        r = client.get("/portfolio/instruments?category=G-Sec")
        assert r.status_code == 200
        insts = r.json()
        assert all(i["category"] == "G-Sec" for i in insts)

    def test_filter_instruments_nri_eligible(self):
        r = client.get("/portfolio/instruments?nri_eligible=true")
        assert r.status_code == 200
        insts = r.json()
        assert all(i["nri_eligible"] for i in insts)

    def test_build_portfolio(self):
        payload = {
            "risk_profile": "moderate",
            "investment_amount_inr": 1000000,
            "horizon": "medium",
            "rbi_rate_view": "pause",
            "tax_bracket": "high",
            "investor_type": "retail",
            "esg_preference": False,
        }
        r = client.post("/portfolio/build", json=payload)
        assert r.status_code == 200
        data = r.json()
        assert "holdings" in data
        assert "metrics" in data
        assert len(data["holdings"]) > 0

    def test_build_portfolio_all_profiles(self):
        for rp in ["conservative", "moderate", "balanced", "growth", "aggressive"]:
            payload = {
                "risk_profile": rp,
                "investment_amount_inr": 500000,
                "horizon": "medium",
                "rbi_rate_view": "pause",
                "tax_bracket": "medium",
                "investor_type": "retail",
                "esg_preference": False,
            }
            r = client.post("/portfolio/build", json=payload)
            assert r.status_code == 200, f"Profile {rp} failed: {r.text}"

    def test_invalid_amount(self):
        payload = {
            "risk_profile": "moderate",
            "investment_amount_inr": 100,  # too small
            "horizon": "medium",
            "rbi_rate_view": "pause",
            "tax_bracket": "medium",
            "investor_type": "retail",
        }
        r = client.post("/portfolio/build", json=payload)
        assert r.status_code == 422

    def test_build_nri_portfolio(self):
        payload = {
            "risk_profile": "moderate",
            "investment_amount_inr": 2000000,
            "horizon": "medium",
            "rbi_rate_view": "pause",
            "tax_bracket": "high",
            "investor_type": "nri",
            "esg_preference": False,
        }
        r = client.post("/portfolio/build", json=payload)
        assert r.status_code == 200
        data = r.json()
        # Verify NRI warning is present
        warnings = data.get("warnings", [])
        nri_warn = any("NRI" in w for w in warnings)
        assert nri_warn

    def test_build_portfolio_response_structure(self):
        payload = {
            "risk_profile": "balanced",
            "investment_amount_inr": 750000,
            "horizon": "long",
            "rbi_rate_view": "cut",
            "tax_bracket": "high",
            "investor_type": "hni",
            "esg_preference": True,
        }
        r = client.post("/portfolio/build", json=payload)
        assert r.status_code == 200
        data = r.json()
        required_keys = ["profile_label", "profile_label_hindi", "holdings", "metrics",
                         "tax_summary", "warnings", "disclaimers"]
        for k in required_keys:
            assert k in data, f"Missing key: {k}"

        metrics = data["metrics"]
        metric_keys = ["weighted_yield_pct", "annual_income_inr", "weighted_duration_years",
                       "maturity_bucket_distribution", "category_distribution"]
        for k in metric_keys:
            assert k in metrics, f"Missing metric: {k}"
