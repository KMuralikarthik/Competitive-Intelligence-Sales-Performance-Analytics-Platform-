# Competitive Intelligence & Sales Performance Analytics Platform

An end-to-end Python & SQL driven business intelligence system designed to automate market research, sales performance tracking, and executive reporting.

## 🚀 Key Features
- **Real-Time KPI Dashboard**: Modern Flask-based web interface with live updates for Revenue, Gross Margin, and MoM Growth.
- **Ultra-Flex Data Importer**: Smart engine supporting CSV and Excel with fuzzy column mapping (automatically detects Sales, Dates, Costs, etc.).
- **Advanced Predictive Analytics**: 
  - OLS Revenue Forecasting (extrapolating trends 6 months ahead).
  - BCG-style Product Performance Matrix.
  - Market Share & Competitor Radar Benchmarking.
- **Market Dynamics Scoping**: Automated TAM/SAM/SOM market sizing and addressable growth analysis.
- **Automated Executive Reporting**: One-click generation of 14-page professional PDF reports with embedded visual narratives.

## 🛠️ Technology Stack
- **Core Logic**: Python 3.13
- **Data Engine**: SQLite (with MySQL/PostgreSQL compatibility via SQLAlchemy patterns)
- **Data Science**: Pandas, NumPy, SciPy (Statistics/Regression)
- **Visualizations**: Matplotlib, Seaborn (Custom Dark-Themed Aesthetic)
- **Web UI**: Flask, HTML5, CSS3 (Glassmorphism & Responsive Design)
- **Reporting**: ReportLab (High-fidelity PDF generation)

## 📋 How to Run

### 1. Installation
```bash
pip install -r requirements.txt
```

### 2. Launch the Analytics Dashboard
```bash
python app.py
```
Visit **http://localhost:5000** in your browser.

### 3. Generate Historical Baseline (Optional)
```bash
python main.py --mode all --period 2024-12
```

## 📊 Analytics Modules
- **Financial Module**: Tracks revenue trends, seasonality, and growth forecasts.
- **Regional Module**: Geographic heatmaps and territory-based revenue distributions.
- **Product Module**: Performance matrices categorizing SKUs into growth quadrants.
- **Competitive Module**: Market share tracking and radar views of competitor positioning.
- **Market Sizing**: Intelligent scoping of the available market landscape.

---
*Created as a high-performance solution for automated business intelligence.*
