import os
from flask import Flask, render_template, send_from_directory, request, redirect, url_for, flash
from etl.data_importer import import_data_to_db
from scheduler.monthly_runner import run_monthly_pipeline
from config.db_config import get_connection
import pandas as pd

app = Flask(__name__)
app.secret_key = "secret_key_for_flash" # Needed for flashing messages
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Allowed extensions for any kind of file (CSV, Excel)
ALLOWED_EXTENSIONS = {'.csv', '.xlsx', '.xls', '.xlsm', '.xlsb'}

# Serve charts from the generated reports/output/charts directory
CHART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports", "output", "charts")

@app.route("/")
def dashboard():
    # Fetch latest KPIs for summary cards
    try:
        conn = get_connection()
        # Get the latest period across all transactions
        latest_period = pd.read_sql("SELECT MAX(period) as p FROM sales_transactions", conn).iloc[0]['p']
        
        # Aggregate stats for the latest period
        tx_query = f"SELECT SUM(revenue) as rev, AVG(gross_margin) * 100 as margin FROM sales_transactions WHERE period = '{latest_period}'"
        stats = pd.read_sql(tx_query, conn).iloc[0]
        
        # Get MoM growth (average for our company)
        growth_query = f"SELECT AVG(mom_growth) as growth FROM monthly_kpi_snapshots WHERE period = '{latest_period}'"
        growth = pd.read_sql(growth_query, conn).iloc[0]['growth']
        
        conn.close()
        
        summary = {
            "period": latest_period or "N/A",
            "revenue": f"${stats['rev']:,.0f}" if pd.notna(stats['rev']) else "$0",
            "margin": f"{stats['margin']:.1f}%" if pd.notna(stats['margin']) else "0%",
            "growth": f"{growth:.1f}%" if pd.notna(growth) else "0.0%"
        }
    except Exception as e:
        print(f"Error fetching summary: {e}")
        summary = {"period": "N/A", "revenue": "$0", "margin": "0%", "growth": "0.0%"}

    return render_template("index.html", summary=summary)

@app.route("/upload", methods=["POST"])
def upload_file():
    if 'file' not in request.files:
        flash("No file part")
        return redirect(url_for('dashboard'))
    
    file = request.files['file']
    if file.filename == '':
        flash("No selected file")
        return redirect(url_for('dashboard'))
    
    ext = os.path.splitext(file.filename)[1].lower()
    if file and ext in ALLOWED_EXTENSIONS:
        filename = f"latest_upload{ext}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)
        
        try:
            # 1. Import to DB
            import_data_to_db(file_path)
            
            # 2. Extract latest period from the uploaded file to run the pipeline
            if ext == '.csv':
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path)
            
            # Fuzzy map to find period
            from etl.data_importer import ultra_flexible_mapping
            df = ultra_flexible_mapping(df)
            latest_period = str(df['period'].max())
            
            # 3. Run Pipeline
            run_monthly_pipeline(latest_period)
            
            flash(f"Successfully processed {file.filename} for period {latest_period}!")
        except Exception as e:
            flash(f"Error processing dataset: {str(e)}")
            
        return redirect(url_for('dashboard'))
    else:
        flash("Unsupported file format. Please upload CSV or Excel.")
        return redirect(url_for('dashboard'))

@app.route("/charts/<filename>")
def serve_chart(filename):
    # Ensure fresh charts are loaded (disable browser caching for visualization updates)
    response = send_from_directory(CHART_DIR, filename)
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response

if __name__ == "__main__":
    # Restart background command to use updated app.py logic
    app.run(host="0.0.0.0", port=5000, debug=True)
