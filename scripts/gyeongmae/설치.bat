@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title 부랜드 경매 수집기 설치
echo ==================================================
echo   부랜드 계산기 - 경매 물건 자동 수집기 설치
echo ==================================================
echo.

rem ── 1) 파이썬 찾기 (없으면 설치) ──
set "PY="
for %%C in (py python) do (
  if not defined PY (
    %%C -c "import sys; assert sys.version_info>=(3,9); print(sys.executable)" > "%TEMP%\booland_py.txt" 2>nul && set /p PY=<"%TEMP%\booland_py.txt"
  )
)
if not defined PY (
  echo [1/4] 파이썬이 없어 설치합니다. 잠시 기다려 주세요... ^(1~3분^)
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY (
  echo.
  echo  파이썬을 설치하지 못했습니다.
  echo  https://www.python.org/downloads/ 에서 설치한 뒤 ^(Add python.exe to PATH 체크^) 이 파일을 다시 실행해 주세요.
  pause
  exit /b 1
)
echo [1/4] 파이썬 확인: !PY!
set "PYW=!PY:python.exe=pythonw.exe!"
if not exist "!PYW!" set "PYW=!PY!"

rem ── 2) GitHub 토큰 저장 ──
if exist "설정.json" (
  echo [2/4] 설정.json 이 이미 있어 그대로 씁니다. ^(토큰을 바꾸려면 토큰바꾸기.bat 실행^)
) else (
  echo.
  echo [2/4] GitHub 토큰을 붙여 넣고 Enter 를 누르세요.
  echo       ^(만드는 방법은 사용법.txt 참고 - 붙여 넣어도 화면에는 보이지 않습니다^)
  set "TOKEN="
  for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "$s=Read-Host 'Token' -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"`) do set "TOKEN=%%T"
  "!PY!" -c "import json,sys; json.dump({'github_token':sys.argv[1].strip(),'repo':'ggamdy0203/booland-calculator-dev'}, open('설정.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)" "!TOKEN!"
  echo       저장했습니다.
)

rem ── 3) 매주 월요일 아침 자동 실행 등록 ──
echo [3/4] 매주 월요일 07:10 자동 실행을 등록합니다. ^(그 시간에 PC가 꺼져 있으면 켜진 뒤 실행^)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$a=New-ScheduledTaskAction -Execute '!PYW!' -Argument '\"%~dp0collect_gyeongmae.py\"' -WorkingDirectory '%~dp0'; $t=New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 7:10am; $s=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2); Register-ScheduledTask -TaskName 'Booland Gyeongmae' -Description '부랜드 계산기 경매 물건 주간 수집' -Action $a -Trigger $t -Settings $s -Force | Out-Null; 'OK'"
if errorlevel 1 echo  자동 실행 등록에 실패했습니다. 지금수집.bat 으로 직접 실행할 수는 있습니다.

rem ── 4) 지금 한 번 수집 ──
echo.
echo [4/4] 지금 첫 수집을 시작합니다. ^(15~25분 걸립니다. 이 창을 닫지 마세요^)
echo.
"!PY!" "%~dp0collect_gyeongmae.py"
echo.
echo 끝났습니다. 결과는 수집기록.txt 에도 남아 있습니다.
pause
