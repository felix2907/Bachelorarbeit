"""
Central UI string dictionary (German).
Injected into every template via Flask context processor.
Swap values here for translations without touching templates.

Formulierungen sind domänenagnostisch – gültig für Einkauf, Logistik,
HR, Finance, IT, Werke und alle weiteren Stammdatenbereiche.
"""

UI = {
    # ── App general ──────────────────────────────────────────────────────────
    "app_title":        "Stammdaten ROI Calculator",
    "app_subtitle":     "Monetarisierungsframework",
    "nav_input":        "Eingabe",
    "nav_result":       "Ergebnis",
    "btn_calculate":    "ROI berechnen",
    "btn_add_row":      "+ Zeile hinzufügen",
    "btn_export_pdf":   "Business-Case als PDF exportieren",
    "btn_back":         "Neue Berechnung",
    "label_optional":   "optional – Richtwert wird verwendet wenn leer",
    "label_benchmark":  "* Richtwert (Schätzwert)",

    # ── Section headers ───────────────────────────────────────────────────────
    "sec_a_title":      "A – Direkte Kosten",
    "sec_a_desc":       "Fehlerfolgekosten, manuelle Korrekturen, datenbezogene Support-Aufwände",
    "sec_b_title":      "B – Prozesskosten",
    "sec_b_desc":       "Mehraufwand durch fehlerhafte Stammdaten in Geschäftsprozessen",
    "sec_c_title":      "C – Systemkosten",
    "sec_c_desc":       "IT-Systemkosten anteilig verursacht durch Stammdatenfehler",
    "sec_d_title":      "D – Risikokosten",
    "sec_d_desc":       "Erwartungswert aus Eintrittswahrscheinlichkeit × max. Schadenshöhe",
    "sec_inv_title":    "Investition",
    "sec_inv_desc":     "Geplante Investitionssumme und erwartete Wirksamkeit der Maßnahme",

    # ── Field labels – Category A ─────────────────────────────────────────────
    "rec_count":        "Fehlerfälle / Jahr",
    "rec_cost":         "Bearbeitungskosten pro Fehlerfall (EUR)",
    "cor_count":        "Manuelle Korrekturen / Jahr",
    "cor_cost":         "Korrekturaufwand pro Vorfall (EUR)",
    "compliance":       "Compliance-/Strafzahlungen / Jahr (EUR)",
    "other_label":      "Bezeichnung",
    "other_amount":     "Betrag (EUR/Jahr)",

    # ── Field labels – Category B ─────────────────────────────────────────────
    "proc_name":        "Prozessbezeichnung",
    "proc_runs":        "Durchläufe / Jahr",
    "proc_error_rate":  "Fehlerquote (0–1)",
    "proc_hours":       "Mehraufwand pro Fehler (h)",
    "proc_rate":        "Stundensatz (EUR/h)",

    # ── Field labels – Category C ─────────────────────────────────────────────
    "sys_name":         "Systembezeichnung",
    "sys_opex":         "Jährl. Betriebskosten (EUR)",
    "sys_dep":          "Datenabhängigkeit (0–1)",
    "sys_err":          "Rate fehlerhafter Daten (%)",

    # ── Field labels – Category D ─────────────────────────────────────────────
    "risk_name":        "Risikobezeichnung",
    "risk_damage":      "Max. Schaden (EUR)",
    "risk_prob":        "Eintrittswahrsch. / Jahr (0–1)",

    # ── Field labels – Investment ─────────────────────────────────────────────
    "inv_amount":       "Investitionssumme (EUR)",
    "inv_effect":       "Erwartete Wirksamkeit (0–1)",

    # ── Result page ───────────────────────────────────────────────────────────
    "kpi_damage":       "Jährlicher Gesamtschaden",
    "kpi_savings":      "Jährliche Einsparung",
    "kpi_breakeven":    "Break-Even",
    "kpi_roi":          "2-Jahres-ROI",
    "kpi_months":       "Monate",
    "kpi_pct":          "%",
    "res_categories":   "Schadensaufschlüsselung nach Kategorie",
    "res_top5":         "Top-5 Schadenstreiber",
    "res_sensitivity":  "Datenbasis",
    "res_user_share":   "Eigene Eingaben",
    "res_bm_share":     "Richtwert-Schätzwerte",
    "res_bm_notes":     "Verwendete Richtwerte",
    "col_position":     "Position",
    "col_category":     "Kategorie",
    "col_amount":       "Betrag (EUR/Jahr)",
    "col_source":       "Quelle",

    # ── Info-icon tooltips ────────────────────────────────────────────────────
    "info_rec":         "Quelle: Loshin (2011); Haug et al. (2011)\nFormel: Anzahl Fehlerfälle × Kosten/Vorfall",
    "info_cor":         "Quelle: Eppler & Helfert (2004); English (1999)\nFormel: Anzahl Korrekturen × Aufwand/Vorfall",
    "info_compliance":  "Quelle: Loshin (2011)\nJährliche Compliance- und Strafzahlungen als Direktkosten",
    "info_process":     "Quelle: Eppler & Helfert (2004); Redman (1998) Hidden Data Factory\nFormel: Durchläufe × Fehlerquote × Mehraufwand × Stundensatz",
    "info_system":      "Quelle: Synthese Eppler & Helfert (2004), Moody & Walsh (1999), Loshin (2011)\nFormel: Betriebskosten × Datenabhängigkeit × Fehlerquote",
    "info_risk":        "Quelle: Otto & Österle (2016)\nFormel: Max. Schaden × Eintrittswahrscheinlichkeit (Erwartungswert)",
    "info_investment":  "Quelle: Even, Shankaranarayanan & Berger (2007) Net-Benefit Framework",
    "info_effect":      "Quelle: Beek (2013) MDM-Kosten-Meta-Modell\nDefault 60 % = konservativer Median aus MDM-Implementierungen",
}
