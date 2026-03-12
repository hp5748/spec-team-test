import subprocess
import sys
import os

os.chdir(r"C:\projects\spec-team-test\stock-analysis")

subprocess.run([
    sys.executable, "-m", "streamlit", "run",
    "src/web/app.py",
    "--server.port", "8501",
    "--server.headless", "true"
])
