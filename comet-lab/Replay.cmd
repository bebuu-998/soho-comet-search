@echo off
setlocal
cd /d "%~dp0"
echo Replaying all six blind tests locally. This may take a minute.
python audit.py
if errorlevel 1 goto failed
python -m unittest -v test_lab
if errorlevel 1 goto failed
python build.py Comet-Lab.html
if errorlevel 1 goto failed
start "" "Comet-Lab.html"
echo Replay matched the stored trial. See the browser for the results.
pause
exit /b 0
:failed
echo Replay failed. See the output above and README.md for dependencies.
pause
exit /b 1
