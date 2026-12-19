@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -Command "Unregister-ScheduledTask -TaskName 'Booland Gyeongmae' -Confirm:$false -ErrorAction SilentlyContinue; Unregister-ScheduledTask -TaskName 'Booland Gyeongmae Daily' -Confirm:$false -ErrorAction SilentlyContinue; 'OK'"
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\booland-gyeongmae.vbs" 2>nul
echo off> "%~dp0no_daily.flag"
echo 자동 수집(매주·매일·PC 켤 때)을 모두 해제했습니다. (이 폴더는 그대로 남아 있으니 필요 없으면 지우셔도 됩니다)
pause
