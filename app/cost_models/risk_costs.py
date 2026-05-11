"""
Category D – Risk / Compliance Costs.

Theoretical basis:
  - Otto & Österle (2016): risk-management approach for master data governance
  - Haug et al. (2011): Base Rate Reasoning – empirical incident history yields
    more reliable probability estimates than subjective point estimates

Methodological note:
  Probability inputs should be grounded in historical incident data
  (Base Rate Reasoning, Haug et al. 2011). The optional `historical_note`
  field lets managers document past incidents as justification for their
  probability estimate, making the business case auditable.

Reputation damage is explicitly excluded:
  Not reliably quantifiable with an actuarial formula (methodological decision
  aligned with Haug et al. 2011 guidance on avoiding ungrounded estimates).

Formula per risk:
  expected_cost = max_damage_eur × probability_per_year
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.data_model import RiskCosts, RiskEntry


@dataclass
class CostLineItem:
    name: str
    amount_eur: float
    category: str
    source: str
    historical_note: str = ""    # passed through for display in result / PDF


def calculate(costs: "RiskCosts") -> list[CostLineItem]:
    """
    Calculate expected risk cost for every risk entry.
    Empty fields → 0; no benchmark substitution.
    """
    return [_calc(r) for r in costs.risks]


def _calc(risk: "RiskEntry") -> CostLineItem:
    damage = _f(risk.max_damage_eur)
    prob   = _clamp(risk.probability_per_year)

    return CostLineItem(
        name=risk.name or "Risiko",
        amount_eur=damage * prob,
        category="Risikokosten",
        source="Otto & Österle (2016); Haug et al. (2011)",
        historical_note=risk.historical_note or "",
    )


def _f(v) -> float:
    if v is not None and float(v) >= 0:
        return float(v)
    return 0.0


def _clamp(v) -> float:
    if v is not None:
        return max(0.0, min(1.0, float(v)))
    return 0.0
