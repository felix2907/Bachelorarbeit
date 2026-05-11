"""
Flask application factory – Stammdaten ROI Calculator V3.
"""
from flask import Flask
from app.ui_strings import UI as _UI


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.secret_key = "stammdaten-roi-v3"

    # ── Jinja2 filters ───────────────────────────────────────────────────────
    @app.template_filter("eur")
    def eur_filter(value):
        """Format float as German thousands EUR string: 1.234.567 EUR"""
        try:
            s = f"{float(value):,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
            return f"{s} EUR"
        except (TypeError, ValueError):
            return "– EUR"

    @app.template_filter("pct")
    def pct_filter(value, decimals=1):
        try:
            return f"{float(value):.{decimals}f} %"
        except (TypeError, ValueError):
            return "– %"

    # ── Context processor ────────────────────────────────────────────────────
    @app.context_processor
    def inject_ui():
        return {"UI": _UI}

    # ── Routes ───────────────────────────────────────────────────────────────
    from flask import render_template, request

    @app.route("/")
    def index():
        from app.benchmark_engine import BenchmarkEngine
        return render_template("input.html", bm=BenchmarkEngine().get_ui_hints(), form={})

    @app.route("/calculate", methods=["POST"])
    def calculate():
        from app.form_parser import parse
        from app import calculator
        from app.benchmark_engine import BenchmarkEngine

        bm_hints = BenchmarkEngine().get_ui_hints()
        try:
            roi_input = parse(request.form)
            result    = calculator.calculate(roi_input)
        except ValueError as exc:
            return render_template("input.html",
                                   bm=bm_hints,
                                   form=request.form,
                                   errors=str(exc).split("\n"))
        return render_template("result.html", bm=bm_hints, form=request.form,
                               result=result, comments=roi_input.comments)

    @app.route("/export/pdf", methods=["POST"])
    def export_pdf():
        from flask import make_response
        from app.export import generate_pdf
        result_json = request.form.get("result_json", "{}")
        pdf_bytes = generate_pdf(result_json)
        response = make_response(pdf_bytes)
        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = (
            "attachment; filename=stammdaten-roi-business-case.pdf"
        )
        return response

    return app
