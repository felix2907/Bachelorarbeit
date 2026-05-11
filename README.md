# Stammdaten ROI Calculator V3

Praktischer Artefakt der Bachelorarbeit **„Monetarisierungsframework für Stammdatenqualität"**.  
Das Tool berechnet die jährlichen Schadenskosten durch schlechte Lieferantenstammdatenqualität
und stellt diesen Schaden einer geplanten Investition gegenüber.
Output sind Break-Even-Punkt und 3-Jahres-ROI als belastbare Kennzahlen für eine
Investitionsentscheidung auf C-Level-Niveau bei Daimler Truck.

---

## Installation & Start

**Voraussetzungen:** Python 3.10 oder neuer

```bash
# 1. Abhängigkeiten installieren
pip install -r requirements.txt

# 2. Tool starten
python run.py
```

Der Entwicklungsserver ist erreichbar unter **http://localhost:5000**.

### Abhängigkeiten (`requirements.txt`)

| Paket | Zweck |
|---|---|
| Flask 3.0 | Web-Framework, Routing, Templating (Jinja2) |
| ReportLab 4.2 | PDF-Generierung |

Kein npm, kein Build-Schritt, keine Datenbank.

---

## Bedienung

1. **Eingabeseite** – vier ausklappbare Sektionen (A–D) plus Investitionsdaten.
   Jedes Feld ist optional. Leere Felder werden durch Benchmark-Werte ersetzt
   und im Ergebnis als **\*** markiert.
2. **„ROI berechnen"** – führt zur Ergebnisseite.
3. **Ergebnisseite** – zeigt Gesamtschaden, Break-Even, 3-Jahres-ROI,
   Kategorie-Balkendiagramm, Top-5-Treiber und Sensitivitätsaufteilung.
4. **„Business-Case als PDF exportieren"** – lädt einen vollständigen
   Report mit Quellenverzeichnis und Benchmark-Anhang herunter.

---

## Architektur

```
roi_tool_v3/
├── run.py                    # Einstiegspunkt: python run.py
├── requirements.txt
├── README.md
├── app/
│   ├── __init__.py
│   ├── app.py                # Flask-Factory, Routen, Jinja2-Filter
│   ├── data_model.py         # Dataclasses für alle vier Kostenkategorien + Investition
│   ├── form_parser.py        # Flask-POST → ROIInput (inkl. indexierte Zeilen)
│   ├── benchmark_engine.py   # Lädt benchmarks.json, liefert kategorienspezifische Dicts
│   ├── calculator.py         # Orchestrierung, KPI-Formeln, Validierung → ROIResult
│   ├── export.py             # ReportLab-PDF-Generator (5 Sektionen)
│   ├── ui_strings.py         # Alle deutschen UI-Strings zentral (übersetzbar)
│   └── cost_models/
│       ├── __init__.py
│       ├── direct_costs.py   # Kategorie A: Anzahl × Kosten/Vorfall
│       ├── process_costs.py  # Kategorie B: Runs × Fehlerquote × Stunden × Stundensatz
│       ├── system_costs.py   # Kategorie C: Opex × Datenabhängigkeit × Fehlerquote
│       └── risk_costs.py     # Kategorie D: Max. Schaden × Wahrscheinlichkeit
├── config/
│   └── benchmarks.json       # Default-Werte mit Quelle und Kommentar (editierbar)
├── templates/
│   ├── base.html             # Basis-Layout mit Header/Footer
│   ├── input.html            # Eingabemaske mit Info-Icons und dynamischen Zeilen
│   └── result.html           # Ergebnisseite mit KPI-Karten und PDF-Export
└── static/
    └── style.css             # Vollständiges CSS (Daimler-Truck-Navy-Palette)
```

### Datenfluss

```
Browser POST /calculate
  → form_parser.parse(request.form)  → ROIInput
  → BenchmarkEngine.for_*()          → Benchmark-Dicts
  → calculator.calculate()           → ROIResult
  → render_template("result.html")

Browser POST /export/pdf
  → result_json (aus result.html JS) → generate_pdf()  → PDF-Download
```

### Erweiterung: Neue Kostenposition

1. Dataclass in `data_model.py` ergänzen.
2. Berechnung in zugehörigem `cost_models/`-Modul hinzufügen.
3. Formularfeld in `input.html` eintragen.
4. Benchmark-Default in `benchmarks.json` eintragen.

---

## Theoretisches Fundament

Das Tool implementiert fünf etablierte Modelle aus dem systematischen Literaturreview
(32 Paper, 21 Methoden, 5 Modellfamilien).
Jede Säule ist im Code an einer identifizierbaren Stelle verankert und
im UI über Info-Icons mit Quelle nachvollziehbar.

### 1. COPQ-Kostenklassifikation — Schadenskategorien

**Quellen:** Eppler & Helfert (2004); English (1999)

Die vier Schadenskategorien Direkte Kosten, Prozesskosten, Systemkosten und Risikokosten
folgen der Cost-of-Poor-Quality-Klassifikation. Direkte Kosten entsprechen den
„internal failure costs", Prozesskosten der „Hidden Data Factory" nach Redman (1998).

**Verankerung im Code:** `app/cost_models/` — je ein Modul pro Kategorie mit
Quellenkommentar im Docstring.

### 2. Net-Benefit-Framework — ROI-Logik

**Quelle:** Even, Shankaranarayanan & Berger (2007)

Das Framework stellt vermiedenen Schaden (Benefit) gegen die Investition und
liefert damit die Grundstruktur für ROI-Berechnung und Entscheidungsempfehlung.

```
Jährliche Einsparung  = S × w
3-Jahres-ROI (%)      = ((S × w × 3) − I) / I × 100
```

**Verankerung im Code:** `app/calculator.py` — Abschnitt „KPIs".

### 3. MDM-Kosten-Meta-Modell — Break-Even & Wirksamkeitsdefault

**Quelle:** Beek (2013)

Das Meta-Modell setzt Ist-Kosten zu Soll-Kosten in Beziehung und leitet daraus
den Break-Even-Punkt ab. Der Default-Wirksamkeitsfaktor von **60 %** ist der
konservative Median aus Beeks Datensatz (Spanne 40–80 %).

```
Break-Even (Monate) = I / (S × w / 12)
```

**Verankerung im Code:** `app/calculator.py`; Default in `config/benchmarks.json`
unter `investment.effectiveness`.

### 4. MDM Business Value Assessment — Benchmark-Engine

**Quelle:** Zoder (53 Industrieengagements)

Die Benchmark-Engine substituiert fehlende Manager-Inputs durch empirisch
belegte Default-Werte. Alle Werte sind in `config/benchmarks.json` dokumentiert
und ohne Codeänderung anpassbar.

**Verankerung im Code:** `app/benchmark_engine.py`; `config/benchmarks.json`.

### 5. Financial & Management Control Framework — Output-Struktur

**Quelle:** O'Brien

Die Ergebnisseite und der PDF-Report orientieren sich an diesem Framework:
ROI, Cost-per-Data-Object (als Kategorienanteil) und eine Aufschlüsselung
nach Schadensklassen als Steuerungsgrößen für das C-Level.

**Verankerung im Code:** `app/calculator.py` — `ROIResult`-Dataclass;
`app/export.py` — Report-Struktur.

---

## Benchmark-Datei

`config/benchmarks.json` ist das zentrale Konfigurationsobjekt für alle Default-Werte.
Es kann ohne Codeänderung direkt bearbeitet werden.

### Struktur

```json
{
  "_meta": { "description": "...", "basis": "...", "currency": "EUR" },

  "direct": {
    "reclamation_count_per_year": {
      "value": 50,
      "source": "Haug et al. (2011); Loshin (2011)",
      "comment": "Erläuterung zum Unternehmenskontext"
    }
  },

  "process": {
    "_defaults": { "runs_per_year": { "value": 2000, "source": "...", "comment": "..." } },
    "per_process": {
      "Lieferantenanlage": { "runs_per_year": { "value": 400, ... } }
    }
  },

  "system":  { "_defaults": { ... }, "per_system":  { "SAP MM": { ... } } },
  "risk":    { "_defaults": { ... }, "per_risk":    { "DSGVO-Verstoß": { ... } } },
  "investment": { "effectiveness": { "value": 0.60, "source": "Beek (2013)", ... } }
}
```

### Lookup-Reihenfolge

Für Prozesse, Systeme und Risiken gilt:

1. **Manager-Input** – direkt aus dem Formular
2. **per_process / per_system / per_risk** – benannter Override aus der JSON-Datei
3. **_defaults** – kategorienglobaler Fallback

### Anpassungsbeispiel

Um den Default-Stundensatz für alle Prozesse auf 90 EUR anzuheben:

```json
"process": {
  "_defaults": {
    "hourly_rate_eur": { "value": 90, "source": "Internes Update 2025", "comment": "..." }
  }
}
```

---

## Quellenverzeichnis

| Kürzel | Vollständige Referenz |
|---|---|
| Beek (2013) | Beek, J. (2013). MDM cost meta-model and break-even analysis. MDM Summit Europe. |
| English (1999) | English, L. P. (1999). Improving Data Warehouse and Business Information Quality. Wiley. |
| Eppler & Helfert (2004) | Eppler, M. J., & Helfert, M. (2004). A classification and analysis of data quality costs. Proc. IQ Conference. |
| Even et al. (2007) | Even, A., Shankaranarayanan, G., & Berger, P. D. (2007). Utility-driven assessment of data quality. SIGMIS Database, 38(2). |
| Haug et al. (2011) | Haug, A., Arlbjørn, J. S., & Pedersen, A. (2011). The costs of poor data quality. Journal of Industrial Engineering and Management, 4(2). |
| Loshin (2011) | Loshin, D. (2011). The Business Case for Data Quality. Morgan Kaufmann. |
| Moody & Walsh (1999) | Moody, D. L., & Walsh, P. (1999). Measuring the value of information: An asset valuation approach. Proc. ECIS. |
| O'Brien | O'Brien, J. A. Financial & Management Control Framework for IT investments. |
| Otto & Österle (2016) | Otto, B., & Österle, H. (2016). Corporate Data Quality. Springer. |
| Redman (1998) | Redman, T. C. (1998). The impact of poor data quality on the typical enterprise. Communications of the ACM, 41(2). |
| Zoder | Zoder, A. MDM Business Value Assessment. 53 Industrieengagements. |
