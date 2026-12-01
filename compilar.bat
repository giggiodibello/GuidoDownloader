@echo off
setlocal
cd /d "%~dp0"
if not exist app.py (echo [ERRO] Adicione o app.py final da Parte 3. & exit /b 1)
if not exist gd_icon.ico (echo [ERRO] Adicione gd_icon.ico. & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -c "import struct; assert struct.calcsize('P') == 8"
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip check
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm GuidoDownloader.spec
if errorlevel 1 exit /b 1
echo Build em dist. Nao publique antes da auditoria de licencas.
