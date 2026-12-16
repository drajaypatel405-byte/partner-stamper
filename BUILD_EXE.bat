@echo off
REM Builds PartnerStamper.exe on a Windows PC.
REM Needs Python 3.10+ installed from python.org (tick "Add Python to PATH").
cd /d "%~dp0"
python -m pip install --upgrade pillow pyinstaller || goto :err
python -m PyInstaller --noconfirm --onefile --windowed --name PartnerStamper app.py || goto :err
if not exist "dist\partners" mkdir "dist\partners"
echo.
echo ===============================================
echo  DONE!  Your app is: dist\PartnerStamper.exe
echo  Keep the "partners" folder next to the .exe
echo ===============================================
pause
exit /b 0
:err
echo.
echo Build failed - see the messages above.
pause
exit /b 1
