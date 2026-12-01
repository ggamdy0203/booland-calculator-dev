@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 부랜드 경매 - 대표사진 더 받기
set "PY="
for %%C in (py python) do (
  if not defined PY (
    %%C -c "import sys; print(sys.executable)" > "%TEMP%\booland_py.txt" 2>nul && set /p PY=<"%TEMP%\booland_py.txt"
  )
)
if not defined PY ( echo 파이썬을 찾지 못했습니다. 설치.bat 을 먼저 실행해 주세요. & pause & exit /b 1 )
echo 목록은 그대로 두고 아직 없는 대표사진만 더 받습니다. ^(최대 2시간 30분, 다른 수집 창과 동시에 돌리지 마세요, 중간에 창을 닫아도 받은 만큼은 다음에 올라갑니다^)
"%PY%" "%~dp0collect_gyeongmae.py" --photos
echo.
pause
