@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv || goto error
call .venv\Scripts\activate.bat || goto error
python -m pip install -r requirements.txt pyinstaller || goto error
python -c "import dash, plotly, pandas, pycountry" || goto error
python test\check_analysis.py || goto error
python test\check_notebooks.py || goto error
python -m PyInstaller --noconfirm --clean --onefile --name Global_Education_Explorer --collect-all dash --collect-all plotly --collect-all pycountry --add-data "Dataset;Dataset" --add-data "assets;assets" src\dashboard.py || goto error
echo Built: dist\Global_Education_Explorer.exe
pause
exit /b 0
:error
echo Build failed. Review the error above.
pause
exit /b 1
