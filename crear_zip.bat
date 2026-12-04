@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo.
echo Empaquetando idescali_ws.zip para el repositorio de plugins de QGIS
echo.

set "QGIS_ENV="
for %%P in (
  "C:\Program Files\QGIS 3.44.14\bin\o4w_env.bat"
  "C:\Program Files\QGIS 3.40.14\bin\o4w_env.bat"
  "C:\OSGeo4W\bin\o4w_env.bat"
) do (
  if not defined QGIS_ENV if exist %%~P set "QGIS_ENV=%%~P"
)
if not defined QGIS_ENV (
  for /d %%D in ("C:\Program Files\QGIS*") do (
    if exist "%%~D\bin\o4w_env.bat" set "QGIS_ENV=%%~D\bin\o4w_env.bat"
  )
)
if defined QGIS_ENV (
  call "%QGIS_ENV%"
  cd /d "%~dp0"
)

where pyrcc5 >nul 2>&1
if errorlevel 1 (
  echo pyrcc5 no esta disponible. Se usa el resources.py existente.
) else (
  echo Compilando resources.py
  pyrcc5 -o resources.py resources.qrc
  if errorlevel 1 (
    echo No se pudo compilar resources.qrc.
    exit /b 1
  )
)

python -c "p='resources.py'; t=open(p,encoding='utf-8').read(); t=t.replace('from PyQt5 import QtCore','from qgis.PyQt import QtCore'); open(p,'w',encoding='utf-8',newline='\n').write(t)"
findstr /C:"from PyQt5" resources.py >nul
if not errorlevel 1 (
  echo resources.py todavia importa PyQt5.
  exit /b 1
)

if not exist resources.py (
  echo Falta resources.py. Instale QGIS y vuelva a ejecutar este archivo.
  exit /b 1
)

set "STAGE=%TEMP%\idescali_ws_pkg"
set "ROOT=%STAGE%\idescali_ws"
if exist "%STAGE%" rmdir /s /q "%STAGE%"
mkdir "%ROOT%" || exit /b 1

copy /y __init__.py "%ROOT%\" >nul
copy /y idescali_ws.py "%ROOT%\" >nul
copy /y idescaliws_dialog.py "%ROOT%\" >nul
copy /y idescaliws_dialog_base.ui "%ROOT%\" >nul
copy /y info_dialog.py "%ROOT%\" >nul
copy /y info_dialog_base.ui "%ROOT%\" >nul
copy /y endpoints.py "%ROOT%\" >nul
copy /y endpoints_dialog.py "%ROOT%\" >nul
copy /y endpoints_dialog_base.ui "%ROOT%\" >nul
copy /y servicios_idesc.json "%ROOT%\" >nul
copy /y metadata.txt "%ROOT%\" >nul
copy /y icon.png "%ROOT%\" >nul
copy /y resources.py "%ROOT%\" >nul
copy /y LICENSE "%ROOT%\" >nul

robocopy com "%ROOT%\com" *.py /S /XD __pycache__ /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
  echo No se pudo copiar el paquete com.
  exit /b 1
)
robocopy data "%ROOT%\data" *.json /S /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
  echo No se pudo copiar data.
  exit /b 1
)

if exist idescali_ws.zip del /f /q idescali_ws.zip
tar -a -c -f idescali_ws.zip -C "%STAGE%" idescali_ws
if errorlevel 1 (
  echo No se pudo crear el zip.
  exit /b 1
)

rmdir /s /q "%STAGE%"
echo.
echo Listo: %CD%\idescali_ws.zip
echo Suba ese archivo al repositorio de plugins de QGIS.
echo.
exit /b 0
