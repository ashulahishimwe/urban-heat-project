@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto setup_error
)
if not exist ".venv\kigali-installed-v1" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto setup_error
  echo Installed>".venv\kigali-installed-v1"
)
".venv\Scripts\python.exe" -m streamlit run app.py --server.headless false
if errorlevel 1 goto setup_error
popd
exit /b 0
:setup_error
echo Check that Python 3.11 and the Windows Python launcher are installed.
echo Read the messages above and see README.md for the manual commands.
pause
popd
exit /b 1
