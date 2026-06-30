@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
echo.
echo KlupVT sunucusu baslatiliyor...
echo Tarayicida acin: http://127.0.0.1:5000
echo Kapatmak icin bu pencerede Ctrl+C basin.
echo.
python run.py
pause
