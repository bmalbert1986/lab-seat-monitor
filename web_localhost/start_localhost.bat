@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [setup] criando ambiente virtual...
  python -m venv .venv || goto :err
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :err
)

if not exist "C:\SalaMonitor\web_config.json" (
  echo [setup] a config sera criada em C:\SalaMonitor\web_config.json na primeira execucao.
  echo         Edite as faixas de IP e as credenciais do OCS depois.
)

echo Painel em http://127.0.0.1:8787
start "" "http://127.0.0.1:8787"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8787
goto :eof

:err
echo Falha na instalacao. Verifique se o Python 3.12+ esta no PATH.
pause
exit /b 1
