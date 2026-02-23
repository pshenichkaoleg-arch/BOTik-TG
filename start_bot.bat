@echo off
chcp 65001 >nul
cd /d "%~dp0"
call venv\Scripts\activate.bat
python -c "import asyncio; from aiogram import Bot; asyncio.run(Bot(token='8095288450:AAGDElaoSyCkzQ9T8gyfg4xLKTrEXfig_P4').delete_webhook())"
python BOT.py
pause