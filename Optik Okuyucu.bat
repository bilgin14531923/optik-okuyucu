@echo off
title Optik Okuyucu
cd /d "%~dp0"
echo Optik Okuyucu aciliyor... Tarayici birkac saniyede acilacak.
echo Kapatmak icin bu pencereyi kapatin.
start "" cmd /c "timeout /t 5 >nul & start http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run arayuz.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
