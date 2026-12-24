@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
  py -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  start "" "http://127.0.0.1:5000"
  py havadrumu.py
) else (
  python -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  start "" "http://127.0.0.1:5000"
  python havadrumu.py
)
pause
exit /b
:fail
echo Kurulum basarisiz. Python ve internet baglantisini kontrol et.
pause
