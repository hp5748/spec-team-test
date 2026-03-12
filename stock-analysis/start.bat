@echo off
cd /d C:\projects\spec-team-test\stock-analysis
streamlit run src/web/app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false
