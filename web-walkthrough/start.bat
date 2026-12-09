@echo off
rem Starts a tiny local web server and opens the walkthrough in the default browser.
cd /d "%~dp0"
start "" http://localhost:8080/
where py >nul 2>nul && (py -m http.server 8080) || (python -m http.server 8080)
