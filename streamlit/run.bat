@echo off
REM One-command local run (Windows). Double-click this file.
REM Opens the guide in your browser at http://localhost:8501
cd /d "%~dp0"
python -m pip install -r requirements.txt
REM To get real AI answers instead of the demo, set your key first:
REM   set OPENAI_API_KEY=sk-...
python -m streamlit run streamlit_app.py
pause
