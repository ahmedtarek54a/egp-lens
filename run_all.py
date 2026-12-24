"""شغّل المشروع كله بأمر واحد:  python run_all.py"""
import subprocess, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
for script in ["01_download_data.py", "02_prepare_data.py", "02b_load_tbills.py", "03_analysis.py", "03b_real_returns.py", "04_report.py"]:
        
        print(f"\n=== {script} ===")
        subprocess.run([sys.executable, str(SRC / script)], check=True)
print("\nDone. الداتا الجاهزة: data/clean/analysis_ready.csv")
