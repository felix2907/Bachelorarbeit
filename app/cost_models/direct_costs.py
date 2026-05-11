"""
Category A – Direct / Hard Costs.

Theoretical basis:
Please define

Anti-duplication rule (enforced by calculator):
  Support/ticket costs are captured EXCLUSIVELY in this category.
  They must never appear in Category B (process costs).

Formulas:
  error_costs       = cases_per_month × 12 × hours_per_case × hourly_rate_eur
  correction_costs  = corrections_per_month × 12 × hours_per_correction × hourly_rate_eur
  ticket_costs      = tickets_per_month × 12 × hours_per_ticket × hourly_rate_eur
  other             = amount_per_year_eur  (direct pass-through)
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.data_model import DirectCosts


@dataclass
class CostLineItem:
    name: str
    amount_eur: float          # annual EUR amount
    category: str
    source: str


def calculate(costs: "DirectCosts") -> list[CostLineItem]:
    """
    Calculate all direct cost line items.
    Empty fields → 0; no benchmark substitution in calculation.
    """
    items: list[CostLineItem] = []

    # ── Errors caused by wrong master data ───────────────────────────────────
    # Source: Haug et al. (2011); Loshin (2011)
    e = costs.errors
    err_annual = _f(e.cases_per_month) * 12 * _f(e.hours_per_case) * _f(e.hourly_rate_eur)
    items.append(CostLineItem(
        name="Fehler durch falsche Stammdaten",
        amount_eur=err_annual,
        category="Direkte Kosten",
        source="***",
    ))

    # ── Manual data corrections ───────────────────────────────────────────────
    # Source: English (1999); Eppler & Helfert (2004)
    c = costs.corrections
    cor_annual = _f(c.corrections_per_month) * 12 * _f(c.hours_per_correction) * _f(c.hourly_rate_eur)
    items.append(CostLineItem(
        name="Manuelle Datenkorrekturen",
        amount_eur=cor_annual,
        category="Direkte Kosten",
        source="***",
    ))

    # ── Support / ticket costs (EXCLUSIVELY here, never in Cat. B) ────────────
    # Source: Loshin (2011)
    t = costs.tickets
    tkt_annual = _f(t.tickets_per_month) * 12 * _f(t.hours_per_ticket) * _f(t.hourly_rate_eur)
    items.append(CostLineItem(
        name="Support- und Ticketkosten",
        amount_eur=tkt_annual,
        category="Direkte Kosten",
        source="***",
    ))

    # ── Other direct cost items ───────────────────────────────────────────────
    for item in costs.other_items:
        amount = _f(item.amount_per_year_eur)
        if amount > 0:
            items.append(CostLineItem(
                name=item.label or "Sonstige Direktkosten",
                amount_eur=amount,
                category="Direkte Kosten",
                source="***",
            ))

    return items


def _f(v) -> float:
    """Return float value or 0 if None/negative."""
    if v is not None and float(v) >= 0:
        return float(v)
    return 0.0
