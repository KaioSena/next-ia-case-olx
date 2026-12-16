@echo off
cd /d "%~dp0"
echo Preparando o agente de comprovantes...
python -m pip install -q -r requirements.txt
python -m streamlit run app.py
pause
