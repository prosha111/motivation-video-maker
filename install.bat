@echo off
chcp 65001 >nul
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo.
echo Установка завершена. Теперь запусти run.bat
pause
