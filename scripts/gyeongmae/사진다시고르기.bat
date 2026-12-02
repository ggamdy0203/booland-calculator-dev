@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 부랜드 경매 - 부산 대표사진 다시 고르기
set "PY="
for %%C in (py python) do (
  if not defined PY (
    %%C -c "import sys; print(sys.executable)" > "%TEMP%\booland_py.txt" 2>nul && set /p PY=<"%TEMP%\booland_py.txt"
  )
)
if not defined PY ( echo 파이썬을 찾지 못했습니다. 설치.bat 을 먼저 실행해 주세요. & pause & exit /b 1 )
echo 이미 받은 부산 대표사진을 「건물 전체가 보이는 사진」으로 다시 골라 바꿉니다. ^(최대 2시간 30분, 다른 수집 창과 동시에 돌리지 마세요, 여러 번 나눠 실행해도 이어서 합니다^)
"%PY%" "%~dp0collect_gyeongmae.py" --repick
echo.
pause
