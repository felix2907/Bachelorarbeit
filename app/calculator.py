"""
Calculator – orchestrates the four cost modules and derives all KPIs.

Theoretical basis:
  - COPQ category totals:   Eppler & Helfert (2004)
  - Cost-Tradeoff Model:    Loshin (2011) – economic optimum between
                            residual damage and investment/maintenance cost
  - Net-Benefit Framework:  Even, Shankaranarayanan & Berger (2007)
  - Output structure:       O'Brien Financial & Management Control Framework

Investment scenario formulas (Loshin 2011):
  effectiveness    = quality_target_pct / 100
  annual_savings   = total_damage × effectiveness
  residual_damage  = total_damage × (1 − effectiveness)
  2-yr ROI (%)     = ((sav×2) − invest − opex×2) / (invest + opex×2) × 100
  break_even (mo)  = invest / ((annual_savings − annual_opex) / 12)
  total_2yr_costs  = residual_damage×2 + invest + opex×2   ← optimum criterion

Economic optimum: scenario with lowest total_2yr_costs.

Validation rules (raise ValueError):
  - Rates / probabilities / dependencies outside [0, 1]
  - Negative EUR values
  - DQ rate outside [0, 100]
  - Support/ticket costs entered in Category B (anti-duplication)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.cost_models import direct_costs, process_costs, system_costs, risk_costs
from app.cost_models.direct_costs import CostLineItem

if TYPE_CHECKING:
    from app.data_model import ROIInput


# ── Result dataclasses ────────────────────────────────────────────────────────

@dataclass
class CategorySummary:
    name: str
    total_eur: float
    items: list[CostLineItem]
    share_pct: float = 0.0


@dataclass
class ScenarioResult:
    """KPIs for one investment scenario (Loshin 2011 Cost-Tradeoff Model)."""
    name: str
    quality_target_pct: float      # e.g. 80.0
    effectiveness: float           # = quality_target_pct / 100
    investment_eur: float
    annual_opex_eur: float

    annual_savings_eur: float      # total_damage × effectiveness
    residual_damage_eur: float     # total_damage × (1 − effectiveness)
    roi_2yr_pct: float | None      # None when invest + opex = 0
    break_even_months: float | None  # None when net savings ≤ 0
    total_2yr_costs_eur: float     # residual×2 + invest + opex×2

    is_optimum: bool = False       # marked after all scenarios are compared


@dataclass
class ROIResult:
    """
    Complete calculation result passed to the result template and PDF exporter.
    """
    domain: str

    # ── Category breakdown ───────────────────────────────────────────────────
    categories: list[CategorySummary]
    total_damage_eur: float

    # ── Investment scenarios ──────────────────────────────────────────────────
    scenarios: list[ScenarioResult]

    # ── Top-5 cost drivers ───────────────────────────────────────────────────
    top5_drivers: list[CostLineItem]

    # ── Warnings (non-fatal) ──────────────────────────────────────────────────
    warnings: list[str] = field(default_factory=list)


# ── Public API ────────────────────────────────────────────────────────────────

def calculate(roi_input: "ROIInput") -> ROIResult:
    """
    Run the full ROI calculation pipeline.

    Args:
        roi_input: Populated (possibly partially) ROIInput dataclass.

    Returns:
        ROIResult with category breakdown, scenario KPIs, and top-5 drivers.

    Raises:
        ValueError: On any hard validation violation.
    """
    _validate(roi_input)

    # ── Cost modules ─────────────────────────────────────────────────────────
    d_items = direct_costs.calculate(roi_input.direct)
    p_items = process_costs.calculate(roi_input.process)
    s_items = system_costs.calculate(roi_input.system)
    r_items = risk_costs.calculate(roi_input.risk)

    all_items = d_items + p_items + s_items + r_items

    # ── Category summaries ───────────────────────────────────────────────────
    categories = [
        CategorySummary("Direkte Kosten", _sum(d_items), d_items),
        CategorySummary("Prozesskosten",  _sum(p_items), p_items),
        CategorySummary("Systemkosten",   _sum(s_items), s_items),
        CategorySummary("Risikokosten",   _sum(r_items), r_items),
    ]

    total = sum(c.total_eur for c in categories)

    for cat in categories:
        cat.share_pct = (cat.total_eur / total * 100) if total else 0.0

    # ── Scenario KPIs (Loshin 2011 Cost-Tradeoff Model) ──────────────────────
    scenario_results: list[ScenarioResult] = []
    for scen in roi_input.investment.scenarios:
        scenario_results.append(_calc_scenario(scen, total))

    # Mark economic optimum: lowest total 2-year costs
    if scenario_results:
        best = min(scenario_results, key=lambda s: s.total_2yr_costs_eur)
        best.is_optimum = True

    # ── Top-5 cost drivers ───────────────────────────────────────────────────
    top5 = sorted(all_items, key=lambda x: x.amount_eur, reverse=True)[:5]

    return ROIResult(
        domain=roi_input.domain,
        categories=categories,
        total_damage_eur=total,
        scenarios=scenario_results,
        top5_drivers=top5,
    )


# ── Scenario calculator ───────────────────────────────────────────────────────

def _calc_scenario(scen, total_damage: float) -> ScenarioResult:
    """Apply Loshin (2011) Cost-Tradeoff formulas to one scenario."""
    target = float(scen.quality_target_pct or 0)
    effectiveness = max(0.0, min(1.0, target / 100.0))

    invest = float(scen.investment_eur or 0)
    opex   = float(scen.annual_opex_eur or 0)

    annual_savings  = total_damage * effectiveness
    residual_damage = total_damage * (1.0 - effectiveness)

    # 2-year ROI: ((savings×2) − invest − opex×2) / (invest + opex×2) × 100
    total_invest_2yr = invest + opex * 2
    if total_invest_2yr > 0:
        roi_2yr = ((annual_savings * 2) - invest - (opex * 2)) / total_invest_2yr * 100
    else:
        roi_2yr = None

    # Break-even: invest / ((annual_savings − opex) / 12)
    net_annual = annual_savings - opex
    if net_annual > 0:
        break_even = invest / (net_annual / 12)
    else:
        break_even = None

    # Total 2-year costs (optimum criterion)
    total_2yr = residual_damage * 2 + invest + opex * 2

    return ScenarioResult(
        name=scen.name or "Szenario",
        quality_target_pct=target,
        effectiveness=effectiveness,
        investment_eur=invest,
        annual_opex_eur=opex,
        annual_savings_eur=annual_savings,
        residual_damage_eur=residual_damage,
        roi_2yr_pct=roi_2yr,
        break_even_months=break_even,
        total_2yr_costs_eur=total_2yr,
    )


# ── Validation ────────────────────────────────────────────────────────────────

def _validate(roi_input: "ROIInput") -> None:
    errors: list[str] = []

    # Category A – negative EUR values
    dc = roi_input.direct
    for label, val in [
        ("Stundensatz Fehler",       dc.errors.hourly_rate_eur),
        ("Stunden/Fehlerfall",       dc.errors.hours_per_case),
        ("Stundensatz Korrekturen",  dc.corrections.hourly_rate_eur),
        ("Stunden/Korrektur",        dc.corrections.hours_per_correction),
        ("Stundensatz Tickets",      dc.tickets.hourly_rate_eur),
        ("Stunden/Ticket",           dc.tickets.hours_per_ticket),
    ]:
        if val is not None and float(val) < 0:
            errors.append(f"{label} darf nicht negativ sein.")
    for item in dc.other_items:
        if item.amount_per_year_eur is not None and float(item.amount_per_year_eur) < 0:
            errors.append(f"Sonstiger Posten '{item.label}' darf nicht negativ sein.")

    # Category B – rate [0,1], hours/costs ≥ 0
    # Anti-duplication check: warn if process name suggests ticket costs
    ticket_keywords = {"ticket", "support", "helpdesk", "service desk"}
    for proc in roi_input.process.processes:
        if proc.error_rate is not None and not (0 <= float(proc.error_rate) <= 1):
            errors.append(f"Fehlerquote '{proc.name}' muss zwischen 0 und 1 liegen.")
        if proc.hourly_rate_eur is not None and float(proc.hourly_rate_eur) < 0:
            errors.append(f"Stundensatz '{proc.name}' darf nicht negativ sein.")
        if proc.extra_hours_per_error is not None and float(proc.extra_hours_per_error) < 0:
            errors.append(f"Mehraufwand '{proc.name}' darf nicht negativ sein.")
        # Anti-duplication: ticket costs belong exclusively in Category A
        if any(kw in proc.name.lower() for kw in ticket_keywords):
            errors.append(
                f"Prozess '{proc.name}': Support-/Ticketkosten gehören ausschließlich "
                f"in Kategorie A und dürfen hier nicht nochmals erfasst werden."
            )

    # Category C – dependency [0,1], DQ rate [0,100], opex ≥ 0
    for sys in roi_input.system.systems:
        if sys.data_dependency is not None and not (0 <= float(sys.data_dependency) <= 1):
            errors.append(f"Datenabhängigkeit '{sys.name}' muss zwischen 0 und 1 liegen.")
        if sys.dq_rate_pct is not None and not (0 <= float(sys.dq_rate_pct) <= 100):
            errors.append(f"DQ-Rate '{sys.name}' muss zwischen 0 und 100 % liegen.")
        if sys.annual_opex_eur is not None and float(sys.annual_opex_eur) < 0:
            errors.append(f"Systemkosten '{sys.name}' dürfen nicht negativ sein.")

    # Category D – probability [0,1], damage ≥ 0
    for risk in roi_input.risk.risks:
        if risk.probability_per_year is not None and not (0 <= float(risk.probability_per_year) <= 1):
            errors.append(f"Eintrittswahrscheinlichkeit '{risk.name}' muss zwischen 0 und 1 liegen.")
        if risk.max_damage_eur is not None and float(risk.max_damage_eur) < 0:
            errors.append(f"Schadenshöhe '{risk.name}' darf nicht negativ sein.")

    # Scenarios – quality target [0,100], invest/opex ≥ 0
    for scen in roi_input.investment.scenarios:
        if scen.quality_target_pct is not None and not (0 <= float(scen.quality_target_pct) <= 100):
            errors.append(f"Qualitätsziel '{scen.name}' muss zwischen 0 und 100 % liegen.")
        if scen.investment_eur is not None and float(scen.investment_eur) < 0:
            errors.append(f"Investition '{scen.name}' darf nicht negativ sein.")
        if scen.annual_opex_eur is not None and float(scen.annual_opex_eur) < 0:
            errors.append(f"Betriebskosten '{scen.name}' dürfen nicht negativ sein.")

    if errors:
        raise ValueError("\n".join(errors))


def _sum(items: list[CostLineItem]) -> float:
    return sum(i.amount_eur for i in items)
