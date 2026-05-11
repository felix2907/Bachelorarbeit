"""
Form parser – converts Flask request.form into a ROIInput dataclass.

Field naming convention (mirrors input.html):
  Category A:  err_cases, err_cost, cor_hours, cor_rate, tkt_count, tkt_cost,
               other_label_N, other_amount_N
  Category B:  process_name_N, process_runs_N, process_error_rate_N,
               process_extra_hours_N, process_hourly_rate_N
  Category C:  system_name_N, system_opex_N, system_dep_N, system_dq_N
  Category D:  risk_name_N, risk_damage_N, risk_prob_N, risk_note_N
  Scenarios:   scen_name_N, scen_target_N, scen_invest_N, scen_opex_N
  Domain:      domain
"""

from __future__ import annotations
from typing import Any

from app.data_model import (
    ROIInput,
    DirectCosts, ErrorCosts, CorrectionCosts, TicketCosts, OtherDirectCost,
    ProcessCosts, ProcessEntry,
    SystemCosts, SystemEntry,
    RiskCosts, RiskEntry,
    InvestmentData, InvestmentScenario,
)


def parse(form: Any) -> ROIInput:
    """Parse Flask request.form → ROIInput. Missing/empty fields become None."""
    return ROIInput(
        domain=form.get("domain", "Lieferant").strip() or "Lieferant",
        direct=_parse_direct(form),
        process=_parse_process(form),
        system=_parse_system(form),
        risk=_parse_risk(form),
        investment=_parse_investment(form),
        comments=_parse_comments(form),
    )


# ── Category parsers ──────────────────────────────────────────────────────────

def _parse_direct(form) -> DirectCosts:
    other_items: list[OtherDirectCost] = []
    i = 0
    while form.get(f"other_label_{i}") is not None:
        label  = form.get(f"other_label_{i}", "").strip()
        amount = _float(form.get(f"other_amount_{i}"))
        if label or amount is not None:
            other_items.append(OtherDirectCost(label=label, amount_per_year_eur=amount))
        i += 1

    return DirectCosts(
        errors=ErrorCosts(
            cases_per_month=_int(form.get("err_cases")),
            hours_per_case=_min_to_h(form.get("err_hours")),
            hourly_rate_eur=_float(form.get("err_rate")),
        ),
        corrections=CorrectionCosts(
            corrections_per_month=_int(form.get("cor_count")),
            hours_per_correction=_min_to_h(form.get("cor_hours")),
            hourly_rate_eur=_float(form.get("cor_rate")),
        ),
        tickets=TicketCosts(
            tickets_per_month=_int(form.get("tkt_count")),
            hours_per_ticket=_min_to_h(form.get("tkt_hours")),
            hourly_rate_eur=_float(form.get("tkt_rate")),
        ),
        other_items=other_items,
    )


def _parse_process(form) -> ProcessCosts:
    processes: list[ProcessEntry] = []
    absolute_mode = form.get("process_mode") == "absolute"
    i = 0
    while form.get(f"process_name_{i}") is not None:
        if absolute_mode:
            # Absolute mode: errors_per_year provided directly → runs=errors, rate=1
            errors_per_year = _int(form.get(f"process_errors_abs_{i}"))
            processes.append(ProcessEntry(
                name=form.get(f"process_name_{i}", "").strip(),
                runs_per_year=errors_per_year,
                error_rate=1.0 if errors_per_year is not None else None,
                extra_hours_per_error=_min_to_h(form.get(f"process_extra_hours_{i}")),
                hourly_rate_eur=_float(form.get(f"process_hourly_rate_{i}")),
            ))
        else:
            processes.append(ProcessEntry(
                name=form.get(f"process_name_{i}", "").strip(),
                runs_per_year=_int(form.get(f"process_runs_{i}")),
                error_rate=_pct_to_frac(form.get(f"process_error_rate_{i}")),
                extra_hours_per_error=_min_to_h(form.get(f"process_extra_hours_{i}")),
                hourly_rate_eur=_float(form.get(f"process_hourly_rate_{i}")),
            ))
        i += 1
    return ProcessCosts(processes=processes)


def _parse_system(form) -> SystemCosts:
    systems: list[SystemEntry] = []
    i = 0
    while form.get(f"system_name_{i}") is not None:
        systems.append(SystemEntry(
            name=form.get(f"system_name_{i}", "").strip(),
            annual_opex_eur=_float(form.get(f"system_opex_{i}")),
            data_dependency=_pct_to_frac(form.get(f"system_dep_{i}")),
            dq_rate_pct=_float(form.get(f"system_dq_{i}")),
        ))
        i += 1
    if not systems:
        return SystemCosts()
    return SystemCosts(systems=systems)


def _parse_risk(form) -> RiskCosts:
    risks: list[RiskEntry] = []
    i = 0
    while form.get(f"risk_name_{i}") is not None:
        risks.append(RiskEntry(
            name=form.get(f"risk_name_{i}", "").strip(),
            max_damage_eur=_float(form.get(f"risk_damage_{i}")),
            probability_per_year=_pct_to_frac(form.get(f"risk_prob_{i}")),
            historical_note=form.get(f"risk_note_{i}", "").strip() or None,
        ))
        i += 1
    if not risks:
        return RiskCosts()
    return RiskCosts(risks=risks)


def _parse_investment(form) -> InvestmentData:
    scenarios: list[InvestmentScenario] = []
    i = 0
    while form.get(f"scen_name_{i}") is not None:
        scenarios.append(InvestmentScenario(
            name=form.get(f"scen_name_{i}", "").strip(),
            quality_target_pct=_float(form.get(f"scen_target_{i}")),
            investment_eur=_float(form.get(f"scen_invest_{i}")),
            annual_opex_eur=_float(form.get(f"scen_opex_{i}")),
        ))
        i += 1
    if not scenarios:
        return InvestmentData()
    return InvestmentData(scenarios=scenarios)


def _parse_comments(form) -> dict:
    """Parse optional category comment fields (a, b, c, d)."""
    return {
        key: form.get(f"comment_{key}", "").strip()[:200]
        for key in ("a", "b", "c", "d")
    }


# ── Coercion helpers ──────────────────────────────────────────────────────────

def _min_to_h(raw: str | None) -> float | None:
    """Parse minutes input and convert to hours."""
    val = _float(raw)
    return val / 60.0 if val is not None else None


def _float(raw: str | None) -> float | None:
    if raw is None:
        return None
    raw = raw.strip()
    if not raw:
        return None
    # German format: 1.234.567,89 or 1.234,56 → contains both . and ,
    if "." in raw and "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    # Only comma (German decimal): 1234,56 → 1234.56
    elif "," in raw:
        raw = raw.replace(",", ".")
    # Only dots: could be thousands separator (1.234) or decimal (1.234)
    # Heuristic: if the rightmost dot is followed by exactly 3 digits and no comma → thousands
    elif "." in raw:
        parts = raw.split(".")
        # Multiple dots → all are thousands separators: 1.234.567
        if len(parts) > 2:
            raw = raw.replace(".", "")
        # Single dot: if followed by exactly 3 digits → thousands separator
        elif len(parts) == 2 and len(parts[1]) == 3:
            raw = raw.replace(".", "")
        # else: treat as decimal point (e.g. 1.5, 75.50)
    try:
        return float(raw)
    except ValueError:
        return None


def _int(raw: str | None) -> int | None:
    val = _float(raw)
    return int(val) if val is not None else None


def _pct_to_frac(raw: str | None) -> float | None:
    """Parse a 0–100 % input and convert to 0–1 fraction."""
    val = _float(raw)
    return val / 100.0 if val is not None else None
