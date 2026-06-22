"""
India Debt Market Universe
--------------------------
Comprehensive instrument registry covering all fixed income asset classes
available to Indian investors as of 2025-26.

Yields are indicative mid-market rates and must be refreshed from live
feeds (RBI, CCIL, NSE, BSE) before use in production.
"""

from __future__ import annotations

from india_fixed_income.models import (
    AssetCategory,
    Instrument,
    MaturityBucket,
    TaxTreatment,
)

# ---------------------------------------------------------------------------
# Government Securities (G-Sec)
# ---------------------------------------------------------------------------

GSEC_91D = Instrument(
    isin_prefix="IN0020220001",
    name="RBI T-Bill 91-day",
    category=AssetCategory.TBILL,
    indicative_yield=6.85,
    modified_duration=0.25,
    maturity_bucket=MaturityBucket.UNDER_ONE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.STCG_SLAB,
    min_investment=25000,
    liquidity="Very High",
    notes="Auctioned every Wednesday by RBI; accessible via RBI Retail Direct / NSE goBID",
)

GSEC_182D = Instrument(
    isin_prefix="IN0020230001",
    name="RBI T-Bill 182-day",
    category=AssetCategory.TBILL,
    indicative_yield=6.90,
    modified_duration=0.50,
    maturity_bucket=MaturityBucket.UNDER_ONE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.STCG_SLAB,
    min_investment=25000,
    liquidity="Very High",
    notes="Auctioned every Wednesday by RBI",
)

GSEC_364D = Instrument(
    isin_prefix="IN0020240001",
    name="RBI T-Bill 364-day",
    category=AssetCategory.TBILL,
    indicative_yield=6.95,
    modified_duration=0.98,
    maturity_bucket=MaturityBucket.UNDER_ONE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.STCG_SLAB,
    min_investment=25000,
    liquidity="Very High",
)

GSEC_2Y = Instrument(
    isin_prefix="IN0020220100",
    name="Dated G-Sec 2-year",
    category=AssetCategory.GSEC,
    indicative_yield=7.05,
    modified_duration=1.90,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
    notes="Coupon taxable at slab; capital gains LTCG if held >1yr",
)

GSEC_5Y = Instrument(
    isin_prefix="IN0020190100",
    name="Dated G-Sec 5-year",
    category=AssetCategory.GSEC,
    indicative_yield=7.15,
    modified_duration=4.40,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
)

GSEC_10Y = Instrument(
    isin_prefix="IN0020230159",
    name="Benchmark G-Sec 10-year (7.10% GS 2034)",
    category=AssetCategory.GSEC,
    indicative_yield=7.20,
    modified_duration=7.10,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Very High",
    notes="Most liquid G-Sec; benchmark rate; accessible via FAR route for FPIs",
)

GSEC_30Y = Instrument(
    isin_prefix="IN0020110051",
    name="Dated G-Sec 30-year",
    category=AssetCategory.GSEC,
    indicative_yield=7.40,
    modified_duration=14.50,
    maturity_bucket=MaturityBucket.OVER_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
    notes="High interest rate sensitivity; suited for long-horizon ALM",
)

# ---------------------------------------------------------------------------
# State Development Loans (SDL)
# ---------------------------------------------------------------------------

SDL_3Y = Instrument(
    isin_prefix="IN2420240001",
    name="State Dev. Loan (SDL) 3-year — Blended",
    category=AssetCategory.SDL,
    indicative_yield=7.40,
    modified_duration=2.75,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV (State)",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
    notes="~25-35 bps spread over comparable G-Sec; quarterly RBI auctions",
)

SDL_5Y = Instrument(
    isin_prefix="IN2420220001",
    name="State Dev. Loan (SDL) 5-year — Blended",
    category=AssetCategory.SDL,
    indicative_yield=7.50,
    modified_duration=4.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV (State)",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
)

SDL_10Y = Instrument(
    isin_prefix="IN2420190001",
    name="State Dev. Loan (SDL) 10-year — Blended",
    category=AssetCategory.SDL,
    indicative_yield=7.60,
    modified_duration=7.80,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="SOV (State)",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Low-Medium",
    notes="Blended rate across states; individual state creditworthiness varies",
)

# ---------------------------------------------------------------------------
# PSU / AAA Bonds
# ---------------------------------------------------------------------------

NHAI_5Y = Instrument(
    isin_prefix="INE906B07",
    name="NHAI Bond 5-year (AAA)",
    category=AssetCategory.PSU_BOND,
    indicative_yield=7.55,
    modified_duration=4.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
    notes="National Highways Authority of India; quasi-sovereign",
)

REC_5Y = Instrument(
    isin_prefix="INE020B07",
    name="REC Ltd Bond 5-year (AAA)",
    category=AssetCategory.PSU_BOND,
    indicative_yield=7.60,
    modified_duration=4.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
    notes="Rural Electrification Corporation; Navratna PSU",
)

PFC_5Y = Instrument(
    isin_prefix="INE134E08",
    name="Power Finance Corp Bond 5-year (AAA)",
    category=AssetCategory.PSU_BOND,
    indicative_yield=7.62,
    modified_duration=4.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
)

NABARD_3Y = Instrument(
    isin_prefix="INE261F08",
    name="NABARD Bond 3-year (AAA)",
    category=AssetCategory.PSU_BOND,
    indicative_yield=7.45,
    modified_duration=2.80,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="High",
    notes="National Bank for Agriculture & Rural Development",
)

# ---------------------------------------------------------------------------
# NCDs — Investment Grade
# ---------------------------------------------------------------------------

HDFC_NCD_AAA = Instrument(
    isin_prefix="INE001A07",
    name="HDFC Ltd NCD 3-year (AAA)",
    category=AssetCategory.NCD,
    indicative_yield=7.80,
    modified_duration=2.75,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
    notes="Listed on BSE/NSE; TDS applicable on coupon",
)

TATA_CAPITAL_NCD = Instrument(
    isin_prefix="INE306N07",
    name="Tata Capital NCD 3-year (AA+)",
    category=AssetCategory.NCD,
    indicative_yield=8.20,
    modified_duration=2.75,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AA+",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
)

LT_FINANCE_NCD = Instrument(
    isin_prefix="INE523H07",
    name="L&T Finance NCD 3-year (AA)",
    category=AssetCategory.NCD,
    indicative_yield=8.60,
    modified_duration=2.75,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="ICRA AA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Medium",
)

MUTHOOT_NCD = Instrument(
    isin_prefix="INE414G07",
    name="Muthoot Finance NCD 2-year (AA)",
    category=AssetCategory.NCD,
    indicative_yield=9.00,
    modified_duration=1.85,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="ICRA AA",
    tax_treatment=TaxTreatment.LTCG_10,
    min_investment=10000,
    liquidity="Low-Medium",
    notes="Gold loan NBFC; secured NCD",
)

NBFC_HY_NCD = Instrument(
    isin_prefix="INE999Z07",
    name="NBFC High-Yield NCD 2-year (A/A-)",
    category=AssetCategory.NCD,
    indicative_yield=10.50,
    modified_duration=1.85,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="ICRA A / CRISIL A-",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=10000,
    liquidity="Low",
    notes="Represents basket of A-rated NBFC NCDs; higher default risk",
)

# ---------------------------------------------------------------------------
# Debt Mutual Funds (SEBI categories post Apr 2023)
# ---------------------------------------------------------------------------

LIQUID_MF = Instrument(
    isin_prefix="MF-LIQUID",
    name="Liquid Fund (Debt MF) — top-tier AMCs",
    category=AssetCategory.DEBT_MF,
    indicative_yield=7.00,
    modified_duration=0.08,
    maturity_bucket=MaturityBucket.UNDER_ONE,
    credit_rating="AAA portfolio",
    tax_treatment=TaxTreatment.DEBT_MF_SLAB,
    min_investment=500,
    liquidity="Very High",
    notes="T+1 redemption; SEBI mandates max 91-day maturity; no exit load after 7 days",
)

OVERNIGHT_MF = Instrument(
    isin_prefix="MF-OVERNIGHT",
    name="Overnight Fund (Debt MF)",
    category=AssetCategory.DEBT_MF,
    indicative_yield=6.75,
    modified_duration=0.003,
    maturity_bucket=MaturityBucket.UNDER_ONE,
    credit_rating="SOV / AAA",
    tax_treatment=TaxTreatment.DEBT_MF_SLAB,
    min_investment=500,
    liquidity="Very High",
    notes="Invests in TREPS / repo; near-zero credit and duration risk",
)

SHORT_DURATION_MF = Instrument(
    isin_prefix="MF-SHORTDUR",
    name="Short Duration Fund (Debt MF)",
    category=AssetCategory.DEBT_MF,
    indicative_yield=7.30,
    modified_duration=2.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA+ avg portfolio",
    tax_treatment=TaxTreatment.DEBT_MF_SLAB,
    min_investment=500,
    liquidity="High",
    notes="Macaulay duration 1-3 years; good for 1-3yr horizon investors",
)

DYNAMIC_GILT_MF = Instrument(
    isin_prefix="MF-DYNBOND",
    name="Dynamic Bond / Gilt Fund (Debt MF)",
    category=AssetCategory.DEBT_MF,
    indicative_yield=7.60,
    modified_duration=6.50,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.DEBT_MF_SLAB,
    min_investment=500,
    liquidity="High",
    notes="Fund manager adjusts duration actively; benefits in rate cut cycles",
)

CREDIT_RISK_MF = Instrument(
    isin_prefix="MF-CREDITRISK",
    name="Credit Risk Fund (Debt MF)",
    category=AssetCategory.DEBT_MF,
    indicative_yield=9.20,
    modified_duration=2.50,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA- / A avg portfolio",
    tax_treatment=TaxTreatment.DEBT_MF_SLAB,
    min_investment=500,
    liquidity="Medium",
    notes="Min 65% in AA and below; higher credit risk; past IL&FS/DHFL events — choose AMC carefully",
)

# ---------------------------------------------------------------------------
# Bank FD / Certificates of Deposit
# ---------------------------------------------------------------------------

BANK_FD_1Y = Instrument(
    isin_prefix="FD-BANK-1Y",
    name="Bank FD 1-year (Top PSU / Pvt Banks)",
    category=AssetCategory.BANK_FD,
    indicative_yield=7.00,
    modified_duration=1.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA / AAA (implicit DICGC cover ₹5L)",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Medium",
    notes="DICGC insures up to ₹5 lakh per depositor per bank; TDS @10% if interest >₹40k/yr",
)

BANK_FD_3Y = Instrument(
    isin_prefix="FD-BANK-3Y",
    name="Bank FD 3-year (Top PSU / Pvt Banks)",
    category=AssetCategory.BANK_FD,
    indicative_yield=7.25,
    modified_duration=3.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA / AAA",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="Premature withdrawal penalty typically 0.5-1%; 80C benefit on 5yr tax-saver FD",
)

SENIOR_CITIZEN_FD = Instrument(
    isin_prefix="FD-SENIOR",
    name="Senior Citizen FD (additional 0.5% p.a.)",
    category=AssetCategory.BANK_FD,
    indicative_yield=7.75,
    modified_duration=2.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA / AAA",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="For investors aged 60+; TDS threshold ₹50k/yr for senior citizens",
    retail_eligible=True,
    corporate_eligible=False,
)

CORP_FD_AAA = Instrument(
    isin_prefix="FD-CORP-AAA",
    name="Corporate FD — AAA rated (HDFC / Bajaj Finance)",
    category=AssetCategory.BANK_FD,
    indicative_yield=7.80,
    modified_duration=2.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="CRISIL AAA / FAAA",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=5000,
    liquidity="Low",
    notes="No DICGC cover; rely on issuer credit; Bajaj Finance / Mahindra Finance popular choices",
)

# ---------------------------------------------------------------------------
# Small Savings Schemes
# ---------------------------------------------------------------------------

NSC = Instrument(
    isin_prefix="SS-NSC",
    name="National Savings Certificate (NSC) 5-year",
    category=AssetCategory.SMALL_SAVINGS,
    indicative_yield=7.70,
    modified_duration=5.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="Sec 80C deduction up to ₹1.5L; interest auto-reinvested and taxable; NRI not eligible",
    nri_eligible=False,
)

POST_OFFICE_MIS = Instrument(
    isin_prefix="SS-MIS",
    name="Post Office Monthly Income Scheme (MIS) 5-year",
    category=AssetCategory.SMALL_SAVINGS,
    indicative_yield=7.40,
    modified_duration=5.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="Monthly income; max ₹9L single / ₹15L joint; NRI not eligible",
    nri_eligible=False,
)

SCSS = Instrument(
    isin_prefix="SS-SCSS",
    name="Senior Citizen Savings Scheme (SCSS) 5-year",
    category=AssetCategory.SMALL_SAVINGS,
    indicative_yield=8.20,
    modified_duration=5.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="Best risk-free rate; max ₹30L; 60+ yr only; Sec 80C eligible; TDS applicable",
    nri_eligible=False,
    retail_eligible=True,
    corporate_eligible=False,
)

RBI_FRSB = Instrument(
    isin_prefix="SS-FRSB",
    name="RBI Floating Rate Savings Bond 7-year",
    category=AssetCategory.SMALL_SAVINGS,
    indicative_yield=8.05,
    modified_duration=7.0,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=1000,
    liquidity="Low",
    notes="Rate = NSC rate + 35 bps; resets every 6 months; no premature withdrawal except 60+",
    nri_eligible=False,
)

PPF = Instrument(
    isin_prefix="SS-PPF",
    name="Public Provident Fund (PPF) 15-year",
    category=AssetCategory.SMALL_SAVINGS,
    indicative_yield=7.10,
    modified_duration=15.0,
    maturity_bucket=MaturityBucket.OVER_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SGB_EXEMPT,
    min_investment=500,
    liquidity="Very Low",
    notes="EEE status — contribution, interest, maturity all tax exempt; Sec 80C; max ₹1.5L/yr",
    nri_eligible=False,
)

# ---------------------------------------------------------------------------
# Sovereign Gold Bond (SGB)
# ---------------------------------------------------------------------------

SGB = Instrument(
    isin_prefix="IN0020230SGB",
    name="Sovereign Gold Bond (SGB) 8-year",
    category=AssetCategory.SGB,
    indicative_yield=8.0,  # 2.5% coupon + ~5.5% avg gold price return (10yr CAGR proxy)
    modified_duration=8.0,
    maturity_bucket=MaturityBucket.OVER_TEN,
    credit_rating="SOV",
    tax_treatment=TaxTreatment.SGB_EXEMPT,
    min_investment=5000,
    liquidity="Low",
    notes="2.5% p.a. coupon (taxable) + gold price return; CG exempt on RBI maturity; "
          "tradeable on exchange after 5yr lock-in; denominated in grams of gold",
    nri_eligible=False,
)

# ---------------------------------------------------------------------------
# InvIT / REIT
# ---------------------------------------------------------------------------

POWERGRID_INVIT = Instrument(
    isin_prefix="INE756I23",
    name="Powergrid Infrastructure InvIT",
    category=AssetCategory.INVIT_REIT,
    indicative_yield=9.20,
    modified_duration=7.0,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="AAA (assets)",
    tax_treatment=TaxTreatment.INVIT_PARTIAL,
    min_investment=10000,
    liquidity="Medium",
    notes="Listed on NSE; distributions ~quarterly; partly return-of-capital (exempt), "
          "interest (taxable), dividend (taxable) — varies each quarter",
)

IRB_INVIT = Instrument(
    isin_prefix="INE821I23",
    name="IRB Infrastructure InvIT",
    category=AssetCategory.INVIT_REIT,
    indicative_yield=10.00,
    modified_duration=7.0,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="AA (assets)",
    tax_treatment=TaxTreatment.INVIT_PARTIAL,
    min_investment=10000,
    liquidity="Medium",
    notes="Toll road InvIT; traffic risk; regulated by SEBI InvIT Regulations 2014",
)

EMBASSY_REIT = Instrument(
    isin_prefix="INE040R23",
    name="Embassy Office Parks REIT",
    category=AssetCategory.INVIT_REIT,
    indicative_yield=8.50,
    modified_duration=7.0,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="AAA (assets)",
    tax_treatment=TaxTreatment.INVIT_PARTIAL,
    min_investment=10000,
    liquidity="High",
    notes="India's largest office REIT; mandatory 90% income distribution; "
          "SEBI-regulated; lower yield vs InvIT but more liquid",
)

# ---------------------------------------------------------------------------
# Subordinated / AT1 Bonds
# ---------------------------------------------------------------------------

SBI_AT1 = Instrument(
    isin_prefix="INE062A08",
    name="SBI Additional Tier 1 (AT1) Bond — perpetual",
    category=AssetCategory.SUBORDINATED,
    indicative_yield=8.50,
    modified_duration=5.0,  # effective — call date proxy
    maturity_bucket=MaturityBucket.OVER_TEN,
    credit_rating="CRISIL AA+",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=10000,
    liquidity="Low-Medium",
    notes="Perpetual; RBI can write down principal in stress; call option typically at 5/10yr; "
          "listed on BSE; min lot ₹10L in primary; secondary market accessible",
)

BANK_TIER2 = Instrument(
    isin_prefix="INE999B08",
    name="Private Bank Tier 2 Bond 10-year",
    category=AssetCategory.SUBORDINATED,
    indicative_yield=9.00,
    modified_duration=5.0,
    maturity_bucket=MaturityBucket.FIVE_TO_TEN,
    credit_rating="ICRA AA",
    tax_treatment=TaxTreatment.SLAB_RATE,
    min_investment=10000,
    liquidity="Low",
    notes="Basel III compliant; subordinated to depositors; loss absorption at PONV",
)

# ---------------------------------------------------------------------------
# Structured Products
# ---------------------------------------------------------------------------

MLD_PRINCIPAL_PROTECTED = Instrument(
    isin_prefix="MLD-PP",
    name="Market Linked Debenture (MLD) — Principal Protected",
    category=AssetCategory.STRUCTURED,
    indicative_yield=11.50,
    modified_duration=3.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AAA (structure)",
    tax_treatment=TaxTreatment.MLD_SPECIAL,
    min_investment=1000000,
    liquidity="Low",
    notes="Return linked to index / rate benchmark; principal protected by bond strip; "
          "SEBI mandates 100% listing; HNI / institutional product",
    retail_eligible=False,
)

MLD_NON_PP = Instrument(
    isin_prefix="MLD-NPP",
    name="Market Linked Debenture (MLD) — Non-Principal Protected",
    category=AssetCategory.STRUCTURED,
    indicative_yield=13.50,
    modified_duration=3.0,
    maturity_bucket=MaturityBucket.ONE_TO_FIVE,
    credit_rating="AA (issuer)",
    tax_treatment=TaxTreatment.MLD_SPECIAL,
    min_investment=1000000,
    liquidity="Very Low",
    notes="Higher potential return; principal at risk; suitable only for sophisticated HNI/Family Office",
    retail_eligible=False,
)


# ---------------------------------------------------------------------------
# Master registry lookup
# ---------------------------------------------------------------------------

ALL_INSTRUMENTS: list[Instrument] = [
    GSEC_91D, GSEC_182D, GSEC_364D,
    GSEC_2Y, GSEC_5Y, GSEC_10Y, GSEC_30Y,
    SDL_3Y, SDL_5Y, SDL_10Y,
    NHAI_5Y, REC_5Y, PFC_5Y, NABARD_3Y,
    HDFC_NCD_AAA, TATA_CAPITAL_NCD, LT_FINANCE_NCD, MUTHOOT_NCD, NBFC_HY_NCD,
    LIQUID_MF, OVERNIGHT_MF, SHORT_DURATION_MF, DYNAMIC_GILT_MF, CREDIT_RISK_MF,
    BANK_FD_1Y, BANK_FD_3Y, SENIOR_CITIZEN_FD, CORP_FD_AAA,
    NSC, POST_OFFICE_MIS, SCSS, RBI_FRSB, PPF,
    SGB,
    POWERGRID_INVIT, IRB_INVIT, EMBASSY_REIT,
    SBI_AT1, BANK_TIER2,
    MLD_PRINCIPAL_PROTECTED, MLD_NON_PP,
]

INSTRUMENT_MAP: dict[str, Instrument] = {i.isin_prefix: i for i in ALL_INSTRUMENTS}
