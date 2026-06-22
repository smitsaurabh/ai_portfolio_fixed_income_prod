#!/usr/bin/env python3
"""
India Fixed Income Portfolio Builder — entry point.

Run API server:
    python main.py serve

Run CLI demo:
    python main.py demo

Run tests:
    pytest tests/ -v
"""

from __future__ import annotations

import json
import sys


def serve():
    import uvicorn
    uvicorn.run(
        "india_fixed_income.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )


def demo():
    """Run a quick CLI demo of the portfolio engine."""
    from india_fixed_income.engine import PortfolioEngine
    from india_fixed_income.models import (
        InvestmentHorizon,
        InvestorType,
        PortfolioRequest,
        RBIRateView,
        RiskProfile,
        TaxBracket,
    )

    engine = PortfolioEngine()

    scenarios = [
        PortfolioRequest(
            risk_profile=RiskProfile.CONSERVATIVE,
            investment_amount_inr=500_000,
            horizon=InvestmentHorizon.SHORT,
            rbi_rate_view=RBIRateView.HIKE,
            tax_bracket=TaxBracket.HIGH,
            investor_type=InvestorType.RETAIL,
        ),
        PortfolioRequest(
            risk_profile=RiskProfile.BALANCED,
            investment_amount_inr=2_000_000,
            horizon=InvestmentHorizon.MEDIUM,
            rbi_rate_view=RBIRateView.PAUSE,
            tax_bracket=TaxBracket.HIGH,
            investor_type=InvestorType.HNI,
            esg_preference=True,
        ),
        PortfolioRequest(
            risk_profile=RiskProfile.MODERATE,
            investment_amount_inr=10_000_000,
            horizon=InvestmentHorizon.LONG,
            rbi_rate_view=RBIRateView.CUT,
            tax_bracket=TaxBracket.MEDIUM,
            investor_type=InvestorType.NRI,
        ),
    ]

    for i, req in enumerate(scenarios, 1):
        resp = engine.build(req)
        m = resp.metrics
        print(f"\n{'='*65}")
        print(f"Scenario {i}: {resp.profile_label} | {resp.profile_label_hindi}")
        print(f"  Investment  : ₹{req.investment_amount_inr:>13,.0f}")
        print(f"  Wtd Yield   : {m.weighted_yield_pct:.2f}%")
        print(f"  Annual Inc  : ₹{m.annual_income_inr:>13,.0f}")
        print(f"  Duration    : {m.weighted_duration_years:.1f}y")
        print(f"  Max Drawdown: ~{m.estimated_max_drawdown_pct:.1f}%")
        print(f"  Instruments : {m.number_of_instruments}")
        print(f"\n  Holdings:")
        for h in resp.holdings:
            print(f"    {h.instrument.name[:45]:<45} "
                  f"{h.weight_pct:>5.1f}%  "
                  f"₹{h.amount_inr:>12,.0f}  "
                  f"yield {h.instrument.indicative_yield:.1f}%")
        if resp.warnings:
            print(f"\n  Warnings:")
            for w in resp.warnings:
                print(f"    ⚠  {w}")

    print(f"\n{'='*65}")
    print("Demo complete. Run `python main.py serve` to start the API.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if cmd == "serve":
        serve()
    elif cmd == "demo":
        demo()
    else:
        print(f"Unknown command: {cmd}. Use 'serve' or 'demo'.")
        sys.exit(1)
