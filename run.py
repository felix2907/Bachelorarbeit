"""
Entry point for the Stammdaten ROI Calculator V3.
Run with: python run.py
"""
from app.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5006)
