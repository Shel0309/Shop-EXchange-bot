@echo off
chcp 65001 >nul
title ShopBot

:loop
echo [%date% %time%] Запуск бота...
".venv\Scripts\python.exe" bot.py
echo [%date% %time%] Бот завершил работу с кодом %errorlevel%. Перезапуск через 5 сек...
timeout /t 5 /nobreak >nul
goto loop
