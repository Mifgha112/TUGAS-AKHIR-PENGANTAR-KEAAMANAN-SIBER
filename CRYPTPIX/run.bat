@echo off
cd /d "%~dp0"
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo CRYPTPIX berjalan di http://127.0.0.1:5000
echo Tekan CTRL+C pada jendela ini untuk menghentikan server.
python app.py
pause
