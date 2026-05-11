"""
Benchmark Engine – loads config/benchmarks.json and exposes hint values
for use as form placeholder text.

Benchmarks are NOT used in calculations (empty fields → 0).
They appear as grey placeholder text in the form to give managers
a reference point (Orientierungswert) from literature / industry data.

Usage:
    engine = BenchmarkEngine()
    hints  = engine.get_ui_hints()   # flat dict for Jinja2 template
    all_bm = engine.all_entries_flat()  # for PDF appendix
"""

from __future__ import annotations
import json
import pathlib
from dataclasses import dataclass

_BENCHMARKS_PATH = pathlib.Path(__file__).parent.parent / "config" / "benchmarks.json"


@dataclass
class BenchmarkEntry:
    """A single benchmark entry with provenance, used in the PDF appendix."""
    key: str
    value: float
    source: str
    comment: str


class BenchmarkEngine:

    def __init__(self, path: pathlib.Path = _BENCHMARKS_PATH) -> None:
        with open(path, encoding="utf-8") as fh:
            self._data: dict = json.load(fh)

    # ── Public API ────────────────────────────────────────────────────────────

    def get_ui_hints(self) -> dict:
        """
        Returns all benchmark hint values as a flat, template-friendly dict.

        Structure:
          hints["direct"]["errors"]["cases_per_month"]  → float
          hints["process"]["Lieferantenanlage"]["runs_per_year"] → float
          hints["system"]["SAP MM"]["dq_rate_pct"]      → float
          hints["risk"]["DSGVO-Verstoß"]["max_damage"]  → float
          hints["investment"]["Basisbereinigung"]["invest"] → float
        """
        d = self._data

        def v(*keys):
            """Navigate nested dict and return the 'value' leaf, or '' if missing."""
            cur = d
            for k in keys:
                if not isinstance(cur, dict):
                    return ""
                cur = cur.get(k, {})
            return cur.get("value", "") if isinstance(cur, dict) else ""

        # ── Category A ────────────────────────────────────────────────────────
        direct = {
            "errors": {
                "cases_per_month": v("direct", "errors", "cases_per_month"),
                "hours_per_case":  v("direct", "errors", "hours_per_case"),
                "hourly_rate_eur": v("direct", "errors", "hourly_rate_eur"),
            },
            "corrections": {
                "corrections_per_month": v("direct", "corrections", "corrections_per_month"),
                "hours_per_correction":  v("direct", "corrections", "hours_per_correction"),
                "hourly_rate_eur":       v("direct", "corrections", "hourly_rate_eur"),
            },
            "tickets": {
                "tickets_per_month": v("direct", "tickets", "tickets_per_month"),
                "hours_per_ticket":  v("direct", "tickets", "hours_per_ticket"),
                "hourly_rate_eur":   v("direct", "tickets", "hourly_rate_eur"),
            },
        }

        # ── Category B ────────────────────────────────────────────────────────
        proc_def = d.get("process", {}).get("_defaults", {})
        proc_per = d.get("process", {}).get("per_process", {})

        def proc_hint(name: str, field: str) -> float | str:
            """Per-process override, falling back to _defaults."""
            if name in proc_per and field in proc_per[name]:
                return proc_per[name][field].get("value", "")
            return proc_def.get(field, {}).get("value", "")

        def frac_to_pct(val):
            """Convert 0-1 fraction benchmark value to 0-100 % for display."""
            return round(val * 100, 4) if isinstance(val, (int, float)) else val

        process_defaults = {
            "runs_per_year":         proc_def.get("runs_per_year", {}).get("value", ""),
            "error_rate":            frac_to_pct(proc_def.get("error_rate", {}).get("value", "")),
            "extra_hours_per_error": proc_def.get("extra_hours_per_error", {}).get("value", ""),
            "hourly_rate_eur":       proc_def.get("hourly_rate_eur", {}).get("value", ""),
        }
        process_named = {
            name: {
                "runs_per_year":         proc_hint(name, "runs_per_year"),
                "error_rate":            frac_to_pct(proc_hint(name, "error_rate")),
                "extra_hours_per_error": proc_hint(name, "extra_hours_per_error"),
                "hourly_rate_eur":       proc_hint(name, "hourly_rate_eur"),
            }
            for name in proc_per
        }

        # ── Category C ────────────────────────────────────────────────────────
        sys_def = d.get("system", {}).get("_defaults", {})
        sys_per = d.get("system", {}).get("per_system", {})

        def sys_hint(name: str, field: str) -> float | str:
            if name in sys_per and field in sys_per[name]:
                return sys_per[name][field].get("value", "")
            return sys_def.get(field, {}).get("value", "")

        system_named = {
            name: {
                "annual_opex_eur": sys_hint(name, "annual_opex_eur"),
                "data_dependency": frac_to_pct(sys_hint(name, "data_dependency")),
                "dq_rate_pct":     sys_hint(name, "dq_rate_pct"),
            }
            for name in sys_per
        }
        system_defaults = {
            "annual_opex_eur": sys_def.get("annual_opex_eur", {}).get("value", ""),
            "data_dependency": frac_to_pct(sys_def.get("data_dependency", {}).get("value", "")),
            "dq_rate_pct":     sys_def.get("dq_rate_pct", {}).get("value", ""),
        }

        # ── Category D ────────────────────────────────────────────────────────
        risk_def = d.get("risk", {}).get("_defaults", {})
        risk_per = d.get("risk", {}).get("per_risk", {})

        def risk_hint(name: str, field: str) -> float | str:
            if name in risk_per and field in risk_per[name]:
                return risk_per[name][field].get("value", "")
            return risk_def.get(field, {}).get("value", "")

        risk_named = {
            name: {
                "max_damage_eur":       risk_hint(name, "max_damage_eur"),
                "probability_per_year": frac_to_pct(risk_hint(name, "probability_per_year")),
            }
            for name in risk_per
        }
        risk_defaults = {
            "max_damage_eur":       risk_def.get("max_damage_eur", {}).get("value", ""),
            "probability_per_year": frac_to_pct(risk_def.get("probability_per_year", {}).get("value", "")),
        }

        # ── Investment scenarios ───────────────────────────────────────────────
        scen_data = d.get("investment", {}).get("scenarios", {})
        investment_scenarios = {
            name: {
                "investment_eur":  vals.get("investment_eur",  {}).get("value", ""),
                "annual_opex_eur": vals.get("annual_opex_eur", {}).get("value", ""),
            }
            for name, vals in scen_data.items()
        }

        return {
            "direct":   direct,
            "process":  {"_defaults": process_defaults, **process_named},
            "system":   {"_defaults": system_defaults,  **system_named},
            "risk":     {"_defaults": risk_defaults,     **risk_named},
            "investment": investment_scenarios,
        }

    def all_entries_flat(self) -> list[BenchmarkEntry]:
        """
        Returns every benchmark entry as a flat list for the PDF appendix.
        """
        entries: list[BenchmarkEntry] = []
        self._flatten(self._data, entries, prefix="")
        return entries

    # ── Internal ──────────────────────────────────────────────────────────────

    def _flatten(self, node: dict, out: list[BenchmarkEntry], prefix: str) -> None:
        if isinstance(node, dict) and "value" in node and "source" in node:
            out.append(BenchmarkEntry(
                key=prefix,
                value=float(node["value"]),
                source=node.get("source", ""),
                comment=node.get("comment", ""),
            ))
            return
        if isinstance(node, dict):
            for k, v in node.items():
                if k.startswith("_"):
                    continue
                self._flatten(v, out, f"{prefix}.{k}" if prefix else k)
