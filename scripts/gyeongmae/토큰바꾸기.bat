@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title 부랜드 경매 수집기 - 토큰 바꾸기
set "PY="
for %%C in (py python) do (
  if not defined PY (
    %%C -c "import sys; print(sys.executable)" > "%TEMP%\booland_py.txt" 2>nul && set /p PY=<"%TEMP%\booland_py.txt"
  )
)
if not defined PY ( echo 파이썬을 찾지 못했습니다. 설치.bat 을 먼저 실행해 주세요. & pause & exit /b 1 )
echo 새 GitHub 토큰을 붙여 넣고 Enter 를 누르세요. ^(붙여 넣어도 화면에는 보이지 않습니다^)
set "TOKEN="
for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "$s=Read-Host 'Token' -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"`) do set "TOKEN=%%T"
if not defined TOKEN ( echo 토큰이 비어 있어 바꾸지 않았습니다. & pause & exit /b 1 )
"!PY!" -c "import json,sys; json.dump({'github_token':sys.argv[1].strip(),'repo':'ggamdy0203/booland-calculator-dev'}, open('설정.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)" "!TOKEN!"
echo 새 토큰을 저장했습니다. 이제 지금수집.bat 으로 수집해 보세요.
pause
