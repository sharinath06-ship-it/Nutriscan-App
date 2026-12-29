@echo off
cd /d "%~dp0"
if not exist "myvenv\Scripts\python.exe" (
    echo NutriScan virtual environment was not found at myvenv\Scripts\python.exe
    echo Create it with: python -m venv myvenv
    echo Then run: myvenv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
"myvenv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
if errorlevel 1 pause
