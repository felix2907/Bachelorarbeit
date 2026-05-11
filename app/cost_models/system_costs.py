"""
Category C – System / IT Costs.

Theoretical basis (synthesis – no single source provides this formula in closed form):
  - Eppler & Helfert (2004): information quality degrades system output proportionally
  - Moody & Walsh (1999):    data has economic value; poor quality reduces that value
  - Loshin (2011):           IT system costs partially attributable to data quality failures

User input:
  dq_rate_pct  – Data Quality Rate as percentage (e.g. 92 %).
  Rationale: managers know their DQ score from MDM dashboards; asking for
  an error rate directly inverts the natural measurement direction.

Internal conversion:
  error_rate = 1 − (dq_rate_pct / 100)

Synthesis formula:
  cost = annual_opex_eur × data_dependency × error_rate

Rationale for synthesis:
  Eppler & Helfert establish proportional quality–output degradation.
  Moody & Walsh supply the economic valuation principle (value ∝ quality).
  Loshin maps this to IT budgets. The three-factor product is the minimal
  closed-form expression consistent with all three frameworks.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.data_model import SystemCosts, SystemEntry


@dataclass
class CostLineItem:
    name: str
    amount_eur: float
    category: str
    source: str
    dq_rate_pct: float = 0.0      # stored for result display
    error_rate: float = 0.0       # derived: 1 − dq_rate/100


def calculate(costs: "SystemCosts") -> list[CostLineItem]:
    """
    Calculate IT system cost waste for every system entry.
    Empty fields → 0; no benchmark substitution.
    """
    return [_calc(s) for s in costs.systems]


def _calc(sys_entry: "SystemEntry") -> CostLineItem:
    opex = _f(sys_entry.annual_opex_eur)
    dep  = _clamp(sys_entry.data_dependency)

    # Convert DQ rate to error rate; treat None/0 as "not entered" → error_rate = 0
    dq_pct = _f(sys_entry.dq_rate_pct)
    if sys_entry.dq_rate_pct is not None:
        # clamp DQ rate to [0, 100], then derive error rate
        dq_pct = max(0.0, min(100.0, dq_pct))
        error_rate = 1.0 - dq_pct / 100.0
    else:
        dq_pct = 0.0
        error_rate = 0.0

    return CostLineItem(
        name=sys_entry.name or "IT-System",
        amount_eur=opex * dep * error_rate,
        category="Systemkosten",
        source="Synthese: Eppler & Helfert (2004); Moody & Walsh (1999); Loshin (2011)",
        dq_rate_pct=dq_pct,
        error_rate=error_rate,
    )


def _f(v) -> float:
    if v is not None and float(v) >= 0:
        return float(v)
    return 0.0


def _clamp(v) -> float:
    if v is not None:
        return max(0.0, min(1.0, float(v)))
    return 0.0
