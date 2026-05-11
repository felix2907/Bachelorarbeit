"""
Data model for the Stammdaten ROI Calculator V3.

All input fields are Optional so that empty form fields become None.
Empty fields calculate as 0 – benchmarks are shown as UI hints only.

Theoretical basis:
  - COPQ classification:    Eppler & Helfert (2004), English (1999)
  - Hard-cost taxonomy:     Loshin (2011), Haug et al. (2011)
  - Process costs:          Redman (1998) Hidden Data Factory
  - System costs:           Moody & Walsh (1999), synthesis
  - Risk costs:             Otto & Österle (2016), Haug et al. (2011)
  - Investment scenarios:   Loshin (2011) Cost-Tradeoff model
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


# ── Domain selection ──────────────────────────────────────────────────────────
# Drives placeholder text in the UI; calculation logic is domain-independent.

DOMAINS = [
    "Lieferant",
    "Werk",
    "Personal",
    "Logistik",
    "Finance",
    "Einkauf",
    "IT",
]


# ── Category A – Direct Costs ─────────────────────────────────────────────────
# Source: Loshin (2011); English (1999); Haug et al. (2011)
# Rule: Support/ticket costs belong EXCLUSIVELY here – never in Category B.

@dataclass
class ErrorCosts:
    """
    Costs from incorrect master data causing downstream errors.
    Formula: cases_per_month × 12 × hours_per_case × hourly_rate_eur
    """
    cases_per_month: Optional[int] = None
    hours_per_case: Optional[float] = None
    hourly_rate_eur: Optional[float] = None


@dataclass
class CorrectionCosts:
    """
    Manual data-correction labour costs.
    Formula: corrections_per_month × 12 × hours_per_correction × hourly_rate_eur
    """
    corrections_per_month: Optional[int] = None
    hours_per_correction: Optional[float] = None
    hourly_rate_eur: Optional[float] = None


@dataclass
class TicketCosts:
    """
    Data-related support and key-user ticket costs.
    Formula: tickets_per_month × 12 × hours_per_ticket × hourly_rate_eur
    Note: captured EXCLUSIVELY in Category A; never double-counted in B.
    Source: Loshin (2011)
    """
    tickets_per_month: Optional[int] = None
    hours_per_ticket: Optional[float] = None
    hourly_rate_eur: Optional[float] = None


@dataclass
class OtherDirectCost:
    """Free-text additional direct cost position."""
    label: str = ""
    amount_per_year_eur: Optional[float] = None


@dataclass
class DirectCosts:
    """
    Category A – Direct / Hard Costs.
    Eppler & Helfert (2004): internal failure costs and appraisal costs.
    """
    errors: ErrorCosts = field(default_factory=ErrorCosts)
    corrections: CorrectionCosts = field(default_factory=CorrectionCosts)
    tickets: TicketCosts = field(default_factory=TicketCosts)
    other_items: list[OtherDirectCost] = field(default_factory=list)


# ── Category B – Process Costs ────────────────────────────────────────────────
# Source: Eppler & Helfert (2004); Redman (1998) Hidden Data Factory
# Rule: captures ONLY rework caused by bad data – NOT ticket or direct error costs.

@dataclass
class ProcessEntry:
    """
    Rework cost within a single business process.
    Formula: runs_per_year × error_rate × extra_hours_per_error × hourly_rate_eur
    """
    name: str = ""
    runs_per_year: Optional[int] = None
    error_rate: Optional[float] = None           # fraction [0–1]
    extra_hours_per_error: Optional[float] = None
    hourly_rate_eur: Optional[float] = None      # defaults: clerk 75 €, specialist 120 €


@dataclass
class ProcessCosts:
    """Category B – Process rework costs. Default rows are domain-driven (set in JS)."""
    processes: list[ProcessEntry] = field(default_factory=list)


# ── Category C – System Costs ─────────────────────────────────────────────────
# Source: Synthesis – Eppler & Helfert (2004), Moody & Walsh (1999), Loshin (2011)
#
# Input: dq_rate_pct (data quality rate, 0–100 %) – manager-friendly metric.
# Internally: error_rate = 1 − (dq_rate_pct / 100)
# Formula:    cost = annual_opex_eur × data_dependency × error_rate

@dataclass
class SystemEntry:
    """
    IT system cost fraction attributable to master data errors.
    User inputs DQ rate (e.g. 92 %), tool converts to error rate (8 %).
    """
    name: str = ""
    annual_opex_eur: Optional[float] = None
    data_dependency: Optional[float] = None   # [0–1] – share of system value driven by master data
    dq_rate_pct: Optional[float] = None       # data quality rate [0–100 %]; error_rate = 1 − dq/100


@dataclass
class SystemCosts:
    """
    Category C – System / IT Costs.
    Default systems: SAP MM, ERP-Module, BI-Tool, MDM-System.
    """
    systems: list[SystemEntry] = field(default_factory=lambda: [
        SystemEntry(name="SAP MM"),
        SystemEntry(name="ERP-Module"),
        SystemEntry(name="BI-Tool"),
        SystemEntry(name="MDM-System"),
    ])


# ── Category D – Risk Costs ───────────────────────────────────────────────────
# Source: Otto & Österle (2016); Haug et al. (2011) Base Rate Reasoning
#
# Methodology: probabilities should be grounded in historical incident data
# rather than pure estimation (Base Rate Reasoning, Haug et al. 2011).
# Reputation damage is excluded: not reliably quantifiable (methodological decision).

@dataclass
class RiskEntry:
    """
    Expected-value calculation for a single risk scenario.
    Formula: max_damage_eur × probability_per_year
    Source:  Otto & Österle (2016)
    """
    name: str = ""
    max_damage_eur: Optional[float] = None
    probability_per_year: Optional[float] = None   # [0–1], grounded in historical data
    historical_note: Optional[str] = None          # optional: documents past incidents


@dataclass
class RiskCosts:
    """
    Category D – Risk / Compliance Costs.
    Default risks: DSGVO-Verstoß, Lieferantenausfall, Auditfinding.
    Reputation damage excluded (Haug et al. 2011: not reliably quantifiable).
    """
    risks: list[RiskEntry] = field(default_factory=lambda: [
        RiskEntry(name="DSGVO-Verstoß"),
        RiskEntry(name="Lieferantenausfall durch falsche Daten"),
        RiskEntry(name="Auditfinding"),
    ])


# ── Investment Scenarios – Cost-Tradeoff Model ────────────────────────────────
# Source: Loshin (2011) Cost-Tradeoff Model
#
# Multiple scenarios allow comparison of economic optimum.
# Investment and annual opex are kept SEPARATE to avoid ROI distortion.
# effectiveness = quality_target_pct / 100  (direct mapping per Loshin 2011)

@dataclass
class InvestmentScenario:
    """
    Single investment scenario.
    2-year ROI = ((sav_y1 + sav_y2) − invest − opex×2) / (invest + opex×2) × 100
    Break-Even  = invest / ((annual_savings − annual_opex) / 12)
    Total 2-yr  = residual_damage×2 + invest + opex×2  (for optimum comparison)
    """
    name: str = ""
    quality_target_pct: Optional[float] = None   # e.g. 80 → 80 % damage reduction
    investment_eur: Optional[float] = None        # one-time capex
    annual_opex_eur: Optional[float] = None       # recurring annual operating cost


@dataclass
class InvestmentData:
    """
    Container for all investment scenarios.
    Default: three standard scenarios after Loshin (2011) Cost-Tradeoff Model.
    """
    scenarios: list[InvestmentScenario] = field(default_factory=lambda: [
        InvestmentScenario(name="Basisbereinigung",  quality_target_pct=40),
        InvestmentScenario(name="Zielbereinigung",   quality_target_pct=80),
        InvestmentScenario(name="Vollbereinigung",   quality_target_pct=100),
    ])


# ── Top-level Input Container ─────────────────────────────────────────────────

@dataclass
class ROIInput:
    """Aggregates domain selection, all four cost categories and investment scenarios."""
    domain: str = "Lieferant"
    direct: DirectCosts = field(default_factory=DirectCosts)
    process: ProcessCosts = field(default_factory=ProcessCosts)
    system: SystemCosts = field(default_factory=SystemCosts)
    risk: RiskCosts = field(default_factory=RiskCosts)
    investment: InvestmentData = field(default_factory=InvestmentData)
    # Optional free-text comments per category (keys: "a", "b", "c", "d")
    comments: dict = field(default_factory=dict)
