"""
PDF Export – One-Pager Business Case (A4).

Sections:
  - Header
  - KPI tiles (Gesamtschaden, Investition, Einsparung, ROI, Break-Even, Wirksamkeit)
  - ROI-Kurve (matplotlib chart embedded as image)
  - Kostenkategorie-Aufschlüsselung (A–D)
  - Kommentarfelder
  - Freitextfeld
"""

from __future__ import annotations

import io
import json
from datetime import date
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ── Brand colours ─────────────────────────────────────────────────────────────
NAVY   = colors.HexColor("#003087")
BLUE   = colors.HexColor("#1565C0")
GREEN  = colors.HexColor("#2e7d32")
LIGHT  = colors.HexColor("#e8edf7")
MUTED  = colors.HexColor("#6b7280")
WHITE  = colors.white
BLACK  = colors.HexColor("#1a1d23")
GREY   = colors.HexColor("#f4f6fb")

W, H = A4  # 595.28 × 841.89 pt
CONTENT_W = W - 3.6 * cm  # usable width


# ── Public API ────────────────────────────────────────────────────────────────

def generate_pdf(result_json: str) -> bytes:
    data: dict[str, Any] = json.loads(result_json)
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
        title="Stammdaten ROI – Business Case",
        author="Stammdaten ROI Calculator",
    )

    styles = _build_styles()
    story  = []

    _add_header(story, styles, data)
    _add_kpi_tiles(story, styles, data)
    _add_roi_chart(story, data)
    _add_categories(story, styles, data)
    _add_comments(story, styles, data)
    _add_freetext(story, styles)

    doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return buf.getvalue()


# ── Header ────────────────────────────────────────────────────────────────────

def _add_header(story, styles, data):
    domain = data.get("domain", "–")
    story.append(Paragraph(
        f"BUSINESS CASE · STAMMDATENQUALITÄT · {domain.upper()}",
        styles["eyebrow"]
    ))
    story.append(Spacer(1, .15 * cm))
    story.append(Paragraph("ROI-Analyse: Investition in Stammdatenqualität", styles["title"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=NAVY, spaceAfter=.35 * cm))


# ── KPI tiles ─────────────────────────────────────────────────────────────────

def _add_kpi_tiles(story, styles, data):
    scenarios = data.get("scenarios", [])
    opt = next((s for s in scenarios if s.get("is_optimum")), scenarios[0] if scenarios else {})

    dmg  = data.get("total_damage_eur", 0)
    inv  = opt.get("investment_eur", 0)
    sav  = opt.get("annual_savings_eur", 0)
    roi  = opt.get("roi_2yr_pct")
    bev  = opt.get("break_even_months")
    eff  = opt.get("effectiveness", 0)
    name = opt.get("name", "–")

    def tile(label, value, sub=""):
        return [
            Paragraph(label, styles["tile_label"]),
            Paragraph(value, styles["tile_value"]),
            Paragraph(sub,   styles["tile_sub"]),
        ]

    roi_str = f"{roi:.0f} %" if roi is not None else "–"
    bev_str = f"{bev:.1f} Mo." if bev is not None else "–"

    # 3 tiles per row, 2 rows → 6 tiles total
    row1 = [
        tile("Jährlicher Gesamtschaden", _eur(dmg), "Summe aller Kostenkategorien"),
        tile("Investition (einmalig)",   _eur(inv),  name),
        tile("Einsparung / Jahr",        _eur(sav),  f"Wirksamkeit {eff*100:.0f} %"),
    ]
    row2 = [
        tile("2-Jahres-ROI",  roi_str,  "Optimum-Szenario"),
        tile("Break-Even",    bev_str,  "ab Projektstart"),
        tile("Restschaden",   _eur(opt.get("residual_damage_eur", 0)), "verbleibend / Jahr"),
    ]

    def make_tile_table(row):
        # Each tile is a nested 1-col table for clean background
        cells = []
        for t in row:
            inner = Table([[p] for p in t], colWidths=[CONTENT_W / 3 - .4 * cm])
            inner.setStyle(TableStyle([
                ("BACKGROUND",    (0, 0), (-1, -1), GREY),
                ("TOPPADDING",    (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING",   (0, 0), (-1, -1), 8),
                ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
                ("LINEABOVE",     (0, 0), (-1, 0),  2, BLUE),
            ]))
            cells.append(inner)
        outer = Table([cells], colWidths=[CONTENT_W / 3] * 3, hAlign="LEFT")
        outer.setStyle(TableStyle([
            ("LEFTPADDING",  (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING",   (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
        ]))
        return outer

    story.append(make_tile_table(row1))
    story.append(Spacer(1, .2 * cm))
    story.append(make_tile_table(row2))
    story.append(Spacer(1, .35 * cm))


# ── ROI chart ─────────────────────────────────────────────────────────────────

def _add_roi_chart(story, data):
    scenarios = data.get("scenarios", [])
    total_dmg = data.get("total_damage_eur", 0)

    # Need at least one scenario with investment data
    if not scenarios or not any(s.get("investment_eur", 0) + s.get("annual_opex_eur", 0) > 0 for s in scenarios):
        return

    # Eingegebene Szenarien aufsteigend sortiert – kein künstlicher 0-Ankerpunkt
    # Exakt gleicher Algorithmus wie im Dashboard-Chart (result.html)
    pts = sorted(
        [{"t": float(s.get("quality_target_pct") or 0),
          "inv": float(s.get("investment_eur") or 0),
          "opex": float(s.get("annual_opex_eur") or 0)} for s in scenarios],
        key=lambda x: x["t"]
    )

    t_min = int(pts[0]["t"]) if pts else 1
    t_max = int(pts[-1]["t"]) if pts else 100

    def lerp(x):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if a["t"] <= x <= b["t"]:
                frac = (x - a["t"]) / (b["t"] - a["t"]) if b["t"] != a["t"] else 0
                return a["inv"] + frac * (b["inv"] - a["inv"]), a["opex"] + frac * (b["opex"] - a["opex"])
        # Fallback: letzten Punkt zurückgeben (kein Extrapolieren nötig da t_min..t_max)
        return pts[-1]["inv"], pts[-1]["opex"]

    ts = list(range(t_min, t_max + 1))
    roi_vals, bep_vals = [], []
    for t in ts:
        inv, opex = lerp(float(t))
        sav = total_dmg * t / 100.0
        total2yr = inv + opex * 2
        roi = ((sav * 2) - inv - opex * 2) / total2yr * 100.0 if total2yr > 0 else None
        net = sav - opex
        bep = inv / (net / 12.0) if net > 0 else None
        roi_vals.append(roi)
        bep_vals.append(bep)

    # Optimum: das is_optimum-Szenario markieren (niedrigste 2-Jahreskosten), nicht max ROI
    opt_scen = next((s for s in scenarios if s.get("is_optimum")), scenarios[0] if scenarios else None)
    opt_t = int(float(opt_scen.get("quality_target_pct") or 0)) if opt_scen else t_min
    opt_idx = max(0, opt_t - t_min)
    if opt_idx >= len(roi_vals):
        opt_idx = len(roi_vals) - 1

    # ── Draw chart ────────────────────────────────────────────────────────────
    fig, ax1 = plt.subplots(figsize=(7.2, 2.8), dpi=150)
    fig.patch.set_facecolor("#f4f6fb")
    ax1.set_facecolor("#f4f6fb")

    # ROI line
    roi_plot = [v if v is not None else float("nan") for v in roi_vals]
    ax1.plot(ts, roi_plot, color="#1565C0", linewidth=2, label="2J-ROI (%)")
    ax1.axhline(0, color="#aaaaaa", linewidth=0.6, linestyle="--")
    ax1.set_ylabel("2J-ROI (%)", color="#1565C0", fontsize=8)
    ax1.tick_params(axis="y", labelcolor="#1565C0", labelsize=7)
    ax1.tick_params(axis="x", labelsize=7)
    ax1.set_xlabel("Qualitätsziel (%)", fontsize=8)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f} %"))

    # Break-even on secondary axis
    ax2 = ax1.twinx()
    bep_plot = [v if v is not None else float("nan") for v in bep_vals]
    ax2.plot(ts, bep_plot, color="#E65100", linewidth=1.5, linestyle="--", label="Break-Even (Mo.)", alpha=0.8)
    ax2.set_ylabel("Break-Even (Monate)", color="#E65100", fontsize=8)
    ax2.tick_params(axis="y", labelcolor="#E65100", labelsize=7)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}"))

    # Mark optimum
    if opt_idx is not None:
        opt_t = ts[opt_idx]
        opt_roi = roi_vals[opt_idx]
        ax1.scatter([opt_t], [opt_roi], color="#2e7d32", zorder=5, s=60)
        ax1.annotate(
            f"Optimum\n{opt_t} % | ROI {opt_roi:.0f} %",
            xy=(opt_t, opt_roi),
            xytext=(opt_t + 5 if opt_t < 80 else opt_t - 25, opt_roi - max(20, abs(opt_roi) * 0.3)),
            fontsize=6.5, color="#2e7d32",
            arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=0.8),
        )

    # Mark scenario points
    for s in scenarios:
        t = float(s.get("quality_target_pct") or 0)
        idx = int(t) - t_min
        if 0 <= idx < len(roi_vals) and roi_vals[idx] is not None:
            ax1.scatter([t], [roi_vals[idx]], color="#1565C0", zorder=4, s=25, alpha=0.7)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=6.5, loc="upper left",
               framealpha=0.7, edgecolor="#cccccc")

    ax1.set_xlim(t_min, t_max)
    ax1.set_title("ROI-Kurve – Wirtschaftliches Optimum", fontsize=9, fontweight="bold",
                  color="#003087", pad=6)
    plt.tight_layout(pad=0.5)

    img_buf = io.BytesIO()
    plt.savefig(img_buf, format="png", bbox_inches="tight", facecolor="#f4f6fb")
    plt.close(fig)
    img_buf.seek(0)

    img = Image(img_buf, width=CONTENT_W, height=CONTENT_W * 2.8 / 7.2)
    story.append(img)
    story.append(Spacer(1, .35 * cm))


# ── Category breakdown ────────────────────────────────────────────────────────

def _add_categories(story, styles, data):
    story.append(Paragraph("Schadensaufschlüsselung nach Kostenkategorie", styles["h2"]))

    categories = data.get("categories", [])
    total = data.get("total_damage_eur", 1) or 1

    rows = [["Kategorie", "EUR / Jahr", "Anteil", "Top-Position"]]
    for cat in categories:
        top_item = max(cat.get("items", []), key=lambda x: x.get("amount_eur", 0), default={})
        rows.append([
            cat["name"],
            _eur(cat["total_eur"]),
            f"{cat['share_pct']:.1f} %",
            top_item.get("name", "–") if top_item else "–",
        ])
    rows.append(["Gesamt", _eur(total), "100,0 %", ""])

    tbl = Table(rows, colWidths=[4.5 * cm, 3.5 * cm, 2.5 * cm, 6.5 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  WHITE),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  8),
        ("FONTNAME",      (0, 1), (-1, -2), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 8),
        ("FONTNAME",      (0, -1), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND",    (0, -1), (-1, -1), LIGHT),
        ("TEXTCOLOR",     (1, 1), (1, -1),  NAVY),
        ("FONTNAME",      (1, 1), (1, -1),  "Helvetica-Bold"),
        ("TEXTCOLOR",     (3, 1), (3, -2),  MUTED),
        ("ALIGN",         (1, 0), (2, -1),  "RIGHT"),
        ("ROWBACKGROUNDS",(0, 1), (-1, -2), [WHITE, LIGHT]),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("BOX",           (0, 0), (-1, -1), .8, colors.HexColor("#d0d5df")),
        ("LINEBELOW",     (0, 0), (-1, -2), .4, colors.HexColor("#d0d5df")),
    ]))
    story.append(tbl)
    story.append(Spacer(1, .3 * cm))


# ── Comments ──────────────────────────────────────────────────────────────────

def _add_comments(story, styles, data):
    comments = data.get("comments", {})
    labels = {
        "a": "A – Direkte Kosten",
        "b": "B – Prozesskosten",
        "c": "C – Systemkosten",
        "d": "D – Risikokosten",
    }
    has_comments = any(comments.get(k, "").strip() for k in labels)
    if not has_comments:
        return

    story.append(Paragraph("Kommentare / Datenherkunft", styles["h2"]))
    comment_rows = []
    for key, label in labels.items():
        text = comments.get(key, "").strip()
        if text:
            comment_rows.append([label, text])

    tbl = Table(comment_rows, colWidths=[4.5 * cm, 12.5 * cm])
    tbl.setStyle(TableStyle([
        ("FONTNAME",      (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",      (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 7.5),
        ("TEXTCOLOR",     (0, 0), (0, -1), NAVY),
        ("TEXTCOLOR",     (1, 0), (1, -1), BLACK),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [LIGHT, WHITE]),
        ("BOX",           (0, 0), (-1, -1), .6, colors.HexColor("#d0d5df")),
        ("LINEBELOW",     (0, 0), (-1, -2), .3, colors.HexColor("#d0d5df")),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(tbl)
    story.append(Spacer(1, .3 * cm))


# ── Freetext field ────────────────────────────────────────────────────────────

def _add_freetext(story, styles):
    story.append(Paragraph("Erläuterungen / Kontext", styles["h2"]))
    lines = [[""] for _ in range(8)]
    tbl = Table(lines, colWidths=[CONTENT_W], rowHeights=[.65 * cm] * 8)
    tbl.setStyle(TableStyle([
        ("FONTSIZE",      (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), .4, colors.HexColor("#cccccc")),
        ("LEFTPADDING",   (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(tbl)


# ── Page footer ───────────────────────────────────────────────────────────────

def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.8 * cm, 1.1 * cm, "Stammdaten ROI Calculator")
    canvas.drawRightString(W - 1.8 * cm, 1.1 * cm, date.today().strftime("%d.%m.%Y"))
    canvas.restoreState()


# ── Style sheet ───────────────────────────────────────────────────────────────

def _build_styles() -> dict:
    s: dict[str, ParagraphStyle] = {}

    s["eyebrow"] = ParagraphStyle(
        "eyebrow", fontName="Helvetica-Bold", fontSize=7,
        textColor=MUTED, letterSpacing=1.5, spaceAfter=2,
    )
    s["title"] = ParagraphStyle(
        "title", fontName="Helvetica-Bold", fontSize=15,
        textColor=NAVY, leading=20, spaceAfter=4,
    )
    s["h2"] = ParagraphStyle(
        "h2", fontName="Helvetica-Bold", fontSize=8.5,
        textColor=NAVY, spaceBefore=6, spaceAfter=3,
    )
    s["body"] = ParagraphStyle(
        "body", fontName="Helvetica", fontSize=8,
        textColor=BLACK, leading=12, spaceAfter=3,
    )
    s["tile_label"] = ParagraphStyle(
        "tile_label", fontName="Helvetica", fontSize=7,
        textColor=MUTED, spaceAfter=1,
    )
    s["tile_value"] = ParagraphStyle(
        "tile_value", fontName="Helvetica-Bold", fontSize=13,
        textColor=NAVY, spaceAfter=1, leading=16,
    )
    s["tile_sub"] = ParagraphStyle(
        "tile_sub", fontName="Helvetica", fontSize=6.5,
        textColor=MUTED,
    )
    return s


# ── Helpers ───────────────────────────────────────────────────────────────────

def _eur(value: float) -> str:
    try:
        s = f"{float(value):,.0f}"
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{s} EUR"
    except (TypeError, ValueError):
        return "– EUR"
