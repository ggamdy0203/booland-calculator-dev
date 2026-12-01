@echo off
chcp 65001 >nul
powershell -NoProfile -Command "Unregister-ScheduledTask -TaskName 'Booland Gyeongmae' -Confirm:$false; 'OK'"
echo 매주 자동 수집을 해제했습니다. (이 폴더는 그대로 남아 있으니 필요 없으면 지우셔도 됩니다)
pause
