@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 부랜드 경매 수집 (지금 실행)
set "PY="
for %%C in (py python) do (
  if not defined PY (
    %%C -c "import sys; print(sys.executable)" > "%TEMP%\booland_py.txt" 2>nul && set /p PY=<"%TEMP%\booland_py.txt"
  )
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY ( echo 파이썬을 찾지 못했습니다. 설치.bat 을 먼저 실행해 주세요. & pause & exit /b 1 )
"%PY%" "%~dp0collect_gyeongmae.py"
echo.
pause
