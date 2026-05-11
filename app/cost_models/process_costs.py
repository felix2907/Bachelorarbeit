"""
Category B – Process Costs (Hidden Data Factory).

Theoretical basis:
  tbd.

Anti-duplication rule (mirrors Category A restriction):
  This category captures ONLY the extra effort caused by bad master data
  within a process run. Support tickets and direct error costs belong to
  Category A and must not be re-entered here.

Formula per process:
  cost = runs_per_year × error_rate × extra_hours_per_error × hourly_rate_eur
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.data_model import ProcessCosts, ProcessEntry


@dataclass
class CostLineItem:
    name: str
    amount_eur: float
    category: str
    source: str


def calculate(costs: "ProcessCosts") -> list[CostLineItem]:
    """
    Calculate process rework costs.
    Empty fields → 0; no benchmark substitution.
    """
    return [_calc(p) for p in costs.processes]


def _calc(proc: "ProcessEntry") -> CostLineItem:
    runs   = _f(proc.runs_per_year)
    rate   = _clamp(proc.error_rate)
    hours  = _f(proc.extra_hours_per_error)
    hourly = _f(proc.hourly_rate_eur)

    return CostLineItem(
        name=proc.name or "Prozess",
        amount_eur=runs * rate * hours * hourly,
        category="Prozesskosten",
        source="***",
    )


def _f(v) -> float:
    if v is not None and float(v) >= 0:
        return float(v)
    return 0.0


def _clamp(v) -> float:
    """Return value clamped to [0, 1], or 0 if None."""
    if v is not None:
        return max(0.0, min(1.0, float(v)))
    return 0.0
